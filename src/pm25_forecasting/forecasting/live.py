"""Phase 7A live/current adapter over a checksum-verified FG0 model pack."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import xgboost as xgb

from pm25_forecasting.config import load_json_config
from pm25_forecasting.data.historical_pm25 import REGIONS
from pm25_forecasting.data.live_pm25 import (
    FetchJson,
    LivePM25Capture,
    fetch_official_pm25_history,
    fetch_official_pm25_latest,
)
from pm25_forecasting.features.pm25_features import build_issue_feature_rows
from pm25_forecasting.forecasting.contracts import (
    ForecastPoint,
    ForecastProvenance,
    ForecastRequest,
    ForecastResult,
    HistoricalObservation,
)
from pm25_forecasting.forecasting.runtime import (
    EXPECTED_HORIZONS,
    _derive_trend,
    _result_id,
    load_verified_deployment_model_pack,
    load_verified_model_pack,
    normalize_issue_time,
    project_root,
)

DEFAULT_LIVE_CONFIG = "configs/live_pm25_runtime_v1.json"


class LivePM25RuntimeError(RuntimeError):
    """Fail-closed live-runtime error with a stable machine-readable code."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class LiveSourceCheck:
    """One lightweight latest-source check for dashboard polling."""

    observation_time: datetime
    updated_time: datetime
    retrieved_at: datetime


@dataclass(frozen=True)
class FreshnessStatus:
    """Age and classification of one official source timestamp."""

    classification: str
    age_seconds: float
    stale_after_minutes: float
    policy_status: str
    policy_note: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "classification": self.classification,
            "age_seconds": self.age_seconds,
            "age_minutes": self.age_seconds / 60.0,
            "stale_after_minutes": self.stale_after_minutes,
            "policy_status": self.policy_status,
            "policy_note": self.policy_note,
        }


@dataclass(frozen=True)
class LiveForecastRun:
    """Source-aware result that preserves the canonical ForecastResult boundary."""

    schema_version: str
    mode: str
    status: str
    source: dict[str, Any]
    freshness: FreshnessStatus
    model_identity: dict[str, Any]
    current_observations: tuple[dict[str, Any], ...]
    forecast_result: ForecastResult

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "mode": self.mode,
            "status": self.status,
            "source": self.source,
            "freshness": self.freshness.to_dict(),
            "model_identity": self.model_identity,
            "current_observations": list(self.current_observations),
            "forecast_result": self.forecast_result.to_dict(),
        }

    def to_json(self, *, indent: int | None = 2) -> str:
        return json.dumps(
            self.to_dict(),
            ensure_ascii=False,
            sort_keys=True,
            indent=indent,
            allow_nan=False,
        )


def classify_freshness(
    observation_time: datetime,
    retrieval_time: datetime,
    config: Mapping[str, Any],
) -> FreshnessStatus:
    """Classify source age using the explicit provisional product threshold."""
    observation = normalize_issue_time(observation_time)
    retrieval = pd.Timestamp(retrieval_time)
    if retrieval.tzinfo is None or retrieval.utcoffset() is None:
        raise LivePM25RuntimeError(
            "TIMESTAMP_ERROR", "retrieval timestamp must include a timezone offset"
        )
    retrieval = retrieval.tz_convert("Asia/Singapore").to_pydatetime()
    age_seconds = (retrieval - observation).total_seconds()
    allowed_future = float(config["future_clock_skew_tolerance_seconds"])
    if age_seconds < -allowed_future:
        raise LivePM25RuntimeError(
            "FUTURE_OBSERVATION", "source observation timestamp is later than retrieval time"
        )
    age_seconds = max(age_seconds, 0.0)
    threshold = float(config["stale_after_minutes"])
    if threshold <= 0:
        raise LivePM25RuntimeError(
            "CONFIGURATION_ERROR", "stale_after_minutes must be positive"
        )
    return FreshnessStatus(
        classification="STALE" if age_seconds > threshold * 60.0 else "FRESH",
        age_seconds=age_seconds,
        stale_after_minutes=threshold,
        policy_status=str(config["policy_status"]),
        policy_note=str(config["policy_note"]),
    )


def _resolve_path(root: Path, configured_path: str) -> Path:
    candidate = (root / configured_path).resolve()
    try:
        candidate.relative_to(root)
    except ValueError as error:
        raise LivePM25RuntimeError(
            "CONFIGURATION_ERROR", f"Configured path escapes the project root: {configured_path}"
        ) from error
    return candidate


def load_live_config(path: Path, *, root: Path | None = None) -> dict[str, Any]:
    """Resolve the shared source registry into the operational live config."""
    repository = (root or project_root()).resolve()
    config = load_json_config(path)
    source_runtime = config.get("source")
    if not isinstance(source_runtime, Mapping):
        raise LivePM25RuntimeError("CONFIGURATION_ERROR", "Live source config is missing")
    registry_path = _resolve_path(repository, str(source_runtime.get("registry_path", "")))
    registry = load_json_config(registry_path)
    registry_key = str(source_runtime.get("registry_key", ""))
    source_identity = registry.get(registry_key)
    if not isinstance(source_identity, Mapping):
        raise LivePM25RuntimeError(
            "CONFIGURATION_ERROR", f"Source registry entry is missing: {registry_key}"
        )
    resolved_source = dict(source_identity)
    resolved_source.update(
        {
            key: value
            for key, value in source_runtime.items()
            if key not in {"registry_path", "registry_key"}
        }
    )
    resolved = dict(config)
    resolved["source"] = resolved_source
    return resolved


def check_live_source_latest(
    *,
    config_path: Path | None = None,
    root: Path | None = None,
    fetch_json: FetchJson | None = None,
) -> LiveSourceCheck:
    """Check the latest official observation with one lightweight API request."""
    repository = (root or project_root()).resolve()
    path = config_path or repository / DEFAULT_LIVE_CONFIG
    config = load_live_config(path, root=repository)
    if config.get("mode") != "LIVE":
        raise LivePM25RuntimeError("CONFIGURATION_ERROR", "Live config mode must be LIVE")
    latest = fetch_official_pm25_latest(config, fetch_json=fetch_json)
    return LiveSourceCheck(
        observation_time=latest.latest.observation_time,
        updated_time=latest.latest.updated_time,
        retrieved_at=latest.retrieved_at,
    )


def forecast_live_capture(
    capture: LivePM25Capture,
    *,
    live_config: Mapping[str, Any],
    root: Path | None = None,
) -> LiveForecastRun:
    """Run current observations through the configured verified FG0 model pack."""
    repository = (root or project_root()).resolve()
    runtime_config = live_config.get("runtime")
    if not isinstance(runtime_config, Mapping):
        raise LivePM25RuntimeError("CONFIGURATION_ERROR", "runtime configuration is missing")
    replay_config_path = _resolve_path(
        repository, str(runtime_config["strict_replay_config_path"])
    )
    replay_config = load_json_config(replay_config_path)
    model_pack_mode = str(runtime_config.get("model_pack_mode", ""))
    try:
        if model_pack_mode == "DEPLOYMENT_REFIT":
            deployment_pack_config = runtime_config.get("deployment_model_pack")
            if not isinstance(deployment_pack_config, Mapping):
                raise ValueError("Deployment model-pack configuration is missing")
            pack = load_verified_deployment_model_pack(
                repository,
                replay_config,
                dict(deployment_pack_config),
            )
        elif model_pack_mode == "STRICT_REPLAY_COMPATIBILITY_TEST":
            pack = load_verified_model_pack(repository, replay_config)
        else:
            raise ValueError(f"Unsupported live model_pack_mode: {model_pack_mode}")
    except (FileNotFoundError, ValueError, xgb.core.XGBoostError) as error:
        message = str(error)
        lowered = message.lower()
        code = (
            "FEATURE_CONTRACT_MISMATCH"
            if "feature" in lowered or "fg0 reference" in lowered
            else "MODEL_LOAD_FAILURE"
        )
        raise LivePM25RuntimeError(code, message) from error

    if str(runtime_config["operational_model_identity"]) != str(
        pack.manifest["manifest_version"]
    ):
        raise LivePM25RuntimeError(
            "MODEL_LOAD_FAILURE", "Configured operational model identity does not match the pack"
        )
    expected_refit_status = model_pack_mode == "DEPLOYMENT_REFIT"
    if runtime_config.get("deployment_refit_performed") is not expected_refit_status:
        raise LivePM25RuntimeError("CONFIGURATION_ERROR", "Deployment-refit status mismatch")
    if runtime_config.get("same_model_artifacts") is not False:
        raise LivePM25RuntimeError(
            "CONFIGURATION_ERROR",
            "Scientific and operational model artefacts must remain explicitly distinct",
        )

    issue_time = normalize_issue_time(capture.latest.observation_time + timedelta(hours=1))
    information_cutoff = capture.latest.observation_time
    if len(capture.history) != 168:
        raise LivePM25RuntimeError(
            "INSUFFICIENT_HISTORY", "Live history must contain exactly 168 hourly observations"
        )
    if capture.history[-1].observation_time != information_cutoff:
        raise LivePM25RuntimeError(
            "INSUFFICIENT_HISTORY", "Live history does not end at the latest source observation"
        )
    feature_config_path = _resolve_path(
        repository, str(replay_config["feature_contract"]["phase3_feature_config_path"])
    )
    feature_config = load_json_config(feature_config_path)
    try:
        feature_rows = build_issue_feature_rows(
            capture.history_frame(),
            pd.Timestamp(issue_time),
            feature_config,
            list(pack.ordered_feature_names),
        )
    except ValueError as error:
        message = str(error).lower()
        code = (
            "INSUFFICIENT_HISTORY"
            if "history" in message or "historical" in message
            else "FEATURE_CONTRACT_MISMATCH"
        )
        raise LivePM25RuntimeError(code, str(error)) from error
    if tuple(feature_rows["region"]) != tuple(REGIONS):
        raise LivePM25RuntimeError(
            "FEATURE_CONTRACT_MISMATCH", "Live feature rows are not in canonical region order"
        )
    feature_matrix = feature_rows[list(pack.ordered_feature_names)]
    if feature_matrix.shape != (5, 96):
        raise LivePM25RuntimeError(
            "FEATURE_CONTRACT_MISMATCH", "Live FG0 matrix is not five rows by 96 features"
        )
    if any(str(dtype) != "float32" for dtype in feature_matrix.dtypes):
        raise LivePM25RuntimeError(
            "FEATURE_CONTRACT_MISMATCH", "Live FG0 features are not float32"
        )

    freshness = classify_freshness(
        capture.latest.observation_time,
        capture.retrieved_at,
        live_config["freshness"],
    )
    point_status = "AVAILABLE" if freshness.classification == "FRESH" else "AVAILABLE_STALE_INPUT"
    points: list[ForecastPoint] = []
    try:
        matrix = xgb.DMatrix(
            feature_matrix.to_numpy(dtype=np.float32, copy=True),
            feature_names=list(pack.ordered_feature_names),
        )
        for horizon in EXPECTED_HORIZONS:
            prediction = pack.boosters[horizon].predict(matrix)
            if prediction.shape != (5,) or not np.isfinite(prediction).all():
                raise ValueError(f"h{horizon} inference did not return five finite predictions")
            for region, value in zip(REGIONS, prediction, strict=True):
                points.append(
                    ForecastPoint(
                        region=region,
                        horizon_hours=horizon,
                        target_time=issue_time + timedelta(hours=horizon),
                        predicted_pm25_ugm3=float(value),
                        status=point_status,
                    )
                )
    except (ValueError, xgb.core.XGBoostError) as error:
        raise LivePM25RuntimeError("MODEL_INFERENCE_FAILURE", str(error)) from error

    ordered_points = tuple(
        point
        for region in REGIONS
        for horizon in EXPECTED_HORIZONS
        for point in points
        if point.region == region and point.horizon_hours == horizon
    )
    latest_values = capture.latest.value_by_region()
    observations = tuple(
        HistoricalObservation(
            region=region,
            observation_time=information_cutoff,
            pm25_ugm3=latest_values[region],
            unit=capture.unit,
            status=point_status,
        )
        for region in REGIONS
    )
    trends = tuple(
        _derive_trend(
            observation,
            tuple(point for point in ordered_points if point.region == observation.region),
            replay_config["trend_rule"],
        )
        for observation in observations
    )

    cutoff_values = {
        horizon: normalize_issue_time(
            row.get("issue_time_end_sgt", row.get("training_cutoff"))
        )
        for horizon, row in pack.horizon_metadata.items()
    }
    training_cutoff = max(cutoff_values.values())
    maximum_target_times = {
        str(horizon): str(
            pack.horizon_metadata[horizon].get(
                "target_time_end_sgt",
                pack.horizon_metadata[horizon].get("maximum_training_target_time"),
            )
        )
        for horizon in EXPECTED_HORIZONS
    }
    if any(normalize_issue_time(value) >= issue_time for value in maximum_target_times.values()):
        raise LivePM25RuntimeError(
            "MODEL_LOAD_FAILURE", "Operational model training target overlaps live issue time"
        )
    model_pack_label = str(pack.pack_path.relative_to(repository)).replace("\\", "/")
    request = ForecastRequest(issue_time=issue_time, mode="LIVE")
    provenance = ForecastProvenance(
        purpose=(
            "OPERATIONAL LIVE FORECAST USING THE POST-EVALUATION DEPLOYMENT REFIT"
            if expected_refit_status
            else "OPERATIONAL LIVE COMPATIBILITY TEST USING THE DEVELOPMENT-FOLD MODEL"
        ),
        source_dataset_id=capture.source_id,
        source_snapshot_id=(
            f"{capture.latest.observation_time.isoformat()}@{capture.retrieved_at.isoformat()}"
        ),
        split_version=str(replay_config["historical_input"]["split_version"]),
        feature_group=str(pack.manifest["feature_group"]),
        feature_count=int(pack.manifest["feature_count"]),
        ordered_feature_hash=str(pack.manifest["feature_hash"]),
        information_scenario=str(pack.manifest["information_scenario"]),
        artifact_sha256_by_horizon={
            str(horizon): pack.artifact_hashes[horizon] for horizon in EXPECTED_HORIZONS
        },
        historical_checkpoint_id_by_horizon={
            str(horizon): str(
                pack.horizon_metadata[horizon].get(
                    "model_identifier",
                    pack.horizon_metadata[horizon].get("historical_checkpoint_identifier"),
                )
            )
            for horizon in EXPECTED_HORIZONS
        },
        model_training_max_target_time_by_horizon=maximum_target_times,
        development_period=False,
        out_of_sample_for_loaded_fold_model=False,
        final_holdout_accessed_by_runtime=False,
        eligible_for_final_holdout_claim=False,
    )
    warnings = [
        "LIVE DEMONSTRATION — PROJECT FORECAST — NOT AN OFFICIAL NEA FORECAST.",
        (
            "The operational runtime uses fg0_pm25_deployment_refit_v1; it is a deployment refit and not the final scientific evaluation model artefact set."
            if expected_refit_status
            else "Compatibility test only: the operational runtime uses the verified validation_fold_06 strict-replay FG0 model pack."
        ),
        (
            "The deployment refit was created only after scientific evaluation completed and does not alter the released scientific result."
            if expected_refit_status
            else "No deployment refit is used by this compatibility test."
        ),
        "Trend is deterministic presentation logic, not a classifier, warning, or scientific threshold.",
    ]
    if freshness.classification == "STALE":
        warnings.insert(
            0,
            "STALE INPUT — forecast is anchored to the last valid observation and is not current.",
        )
    forecast_result = ForecastResult(
        schema_version=str(replay_config["schema_version"]),
        result_id=_result_id(request, issue_time, pack),
        mode="LIVE",
        issue_time=issue_time,
        timezone=str(live_config["timezone"]),
        replay_fold=str(pack.manifest.get("fold", "deployment_refit_all_history")),
        model_family=str(replay_config["model_family"]),
        model_version=str(pack.manifest["manifest_version"]),
        model_pack=model_pack_label,
        model_training_cutoff=training_cutoff,
        information_cutoff=information_cutoff,
        regions=tuple(REGIONS),
        forecast_horizons_hours=EXPECTED_HORIZONS,
        current_historical_pm25=observations,
        forecasts=ordered_points,
        derived_trend=trends,
        status="SUCCESS" if freshness.classification == "FRESH" else "STALE",
        provenance=provenance,
        warnings=tuple(warnings),
    )
    source_dict = {
        "source_id": capture.source_id,
        "source_name": capture.source_name,
        "source_url": capture.source_url,
        "endpoint_identity": capture.endpoint_identity,
        "retrieval_timestamp": capture.retrieved_at.isoformat(),
        "source_observation_timestamp": capture.latest.observation_time.isoformat(),
        "source_updated_timestamp": capture.latest.updated_time.isoformat(),
        "source_status": capture.source_status,
        "fallback_status": capture.fallback_status,
        "unit": capture.unit,
    }
    current_observations = tuple(
        {
            "region": region.title(),
            "pm25_ugm3": latest_values[region],
            "source_observation_timestamp": capture.latest.observation_time.isoformat(),
            "freshness": freshness.classification,
            "source_status": capture.source_status,
        }
        for region in REGIONS
    )
    model_identity = {
        "scientific_final_evaluation_model": str(
            runtime_config["scientific_model_identity"]
        ),
        "scientific_model_configuration": str(
            runtime_config["scientific_model_configuration"]
        ),
        "operational_runtime_model": str(runtime_config["operational_model_identity"]),
        "operational_model_role": str(runtime_config["operational_model_role"]),
        "same_model_artifacts": False,
        "deployment_refit_performed": expected_refit_status,
    }
    return LiveForecastRun(
        schema_version=str(live_config["schema_version"]),
        mode="LIVE",
        status=forecast_result.status,
        source=source_dict,
        freshness=freshness,
        model_identity=model_identity,
        current_observations=current_observations,
        forecast_result=forecast_result,
    )


def run_live_forecast(
    *,
    config_path: Path | None = None,
    root: Path | None = None,
    fetch_json: FetchJson | None = None,
) -> LiveForecastRun:
    """Fetch official current inputs and run one fail-closed live forecast."""
    repository = (root or project_root()).resolve()
    path = config_path or repository / DEFAULT_LIVE_CONFIG
    config = load_live_config(path, root=repository)
    if config.get("mode") != "LIVE":
        raise LivePM25RuntimeError("CONFIGURATION_ERROR", "Live config mode must be LIVE")
    capture = fetch_official_pm25_history(config, fetch_json=fetch_json)
    return forecast_live_capture(capture, live_config=config, root=repository)

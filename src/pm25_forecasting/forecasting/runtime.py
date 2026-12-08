"""Fail-closed strict historical replay using the verified fold-06 FG0 pack."""

from __future__ import annotations

import csv
import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import xgboost as xgb

from pm25_forecasting.config import load_json_config
from pm25_forecasting.data.historical_pm25 import REGIONS, sha256_file
from pm25_forecasting.features.pm25_features import (
    MAXIMUM_FG0_LOOKBACK_HOURS,
    build_issue_feature_rows,
    load_issue_history_wide,
)
from pm25_forecasting.forecasting.contracts import (
    ForecastPoint,
    ForecastProvenance,
    ForecastRequest,
    ForecastResult,
    HistoricalObservation,
    TrendResult,
)

SGT = ZoneInfo("Asia/Singapore")
EXPECTED_HORIZONS = (1, 3, 6)
DEFAULT_CONFIG = "configs/forecast_vertical_slice_v0.json"


@dataclass(frozen=True)
class LoadedModelPack:
    """Validated model-pack contents ready for inference only."""

    pack_path: Path
    manifest: dict[str, Any]
    ordered_feature_names: tuple[str, ...]
    boosters: dict[int, xgb.Booster]
    artifact_hashes: dict[int, str]
    horizon_metadata: dict[int, dict[str, Any]]


def project_root() -> Path:
    """Return the repository root from the installed source layout."""
    return Path(__file__).resolve().parents[3]


def normalize_issue_time(value: datetime | str | pd.Timestamp) -> datetime:
    """Require an exact, timezone-unambiguous Singapore hour."""
    try:
        parsed = pd.Timestamp(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"Invalid issue_time: {value!r}") from error
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("issue_time must include an explicit timezone offset")
    if parsed.utcoffset() != timedelta(hours=8):
        raise ValueError("issue_time must explicitly represent Asia/Singapore (+08:00)")
    parsed = parsed.tz_convert(SGT)
    if parsed != parsed.floor("h"):
        raise ValueError("issue_time must be aligned to an exact hour")
    return parsed.to_pydatetime()


def canonical_feature_hash(feature_names: list[str] | tuple[str, ...]) -> str:
    """Hash an ordered feature list using the frozen compact-JSON convention."""
    payload = json.dumps(list(feature_names), ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _resolve_repository_path(root: Path, configured_path: str) -> Path:
    candidate = (root / configured_path).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError as error:
        raise ValueError(f"Configured path escapes the project root: {configured_path}") from error
    return candidate


def _load_feature_contract(root: Path, config: dict[str, Any]) -> tuple[str, ...]:
    contract = config["feature_contract"]
    spec_path = _resolve_repository_path(root, str(contract["reference_spec_path"]))
    if not spec_path.is_file():
        raise FileNotFoundError(f"FG0 reference specification is missing: {spec_path}")
    actual_spec_hash = sha256_file(spec_path)
    if actual_spec_hash != contract["reference_spec_sha256"]:
        raise ValueError("FG0 reference-spec checksum does not match the runtime registry")
    with spec_path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    rows.sort(key=lambda row: int(row["feature_order"]))
    orders = [int(row["feature_order"]) for row in rows]
    names = tuple(str(row["feature_name"]) for row in rows)
    expected_count = int(contract["feature_count"])
    if orders != list(range(1, expected_count + 1)) or len(names) != expected_count:
        raise ValueError("FG0 reference specification is not an exact 1..96 ordered contract")
    feature_hash = canonical_feature_hash(names)
    if feature_hash != contract["ordered_feature_hash"]:
        raise ValueError("FG0 ordered feature-list hash does not match the runtime registry")
    recorded_hashes = {row["pm25_reference_feature_manifest_hash"] for row in rows}
    if recorded_hashes != {contract["ordered_feature_hash"]}:
        raise ValueError("FG0 reference rows do not all bind to the frozen feature hash")

    phase3_config_path = _resolve_repository_path(
        root, str(contract["phase3_feature_config_path"])
    )
    if sha256_file(phase3_config_path) != contract["phase3_feature_config_sha256"]:
        raise ValueError("Phase 3 feature configuration checksum is invalid")
    return names


def validate_replay_request(
    request: ForecastRequest,
    config: dict[str, Any],
    split_manifest: dict[str, Any],
) -> datetime:
    """Validate request eligibility before any historical data file is opened."""
    issue_time = normalize_issue_time(request.issue_time)
    if request.mode != config["mode"]:
        raise ValueError(f"Only {config['mode']} mode is supported")
    if request.model_family != config["model_family"]:
        raise ValueError(f"Only {config['model_family']} / FG0 is supported")
    expected_regions = tuple(str(region) for region in config["regions"])
    if not request.requested_regions:
        raise ValueError("requested_regions cannot be empty")
    if len(set(request.requested_regions)) != len(request.requested_regions):
        raise ValueError("requested_regions cannot contain duplicates")
    unknown_regions = set(request.requested_regions).difference(expected_regions)
    if unknown_regions:
        raise ValueError(f"Unknown requested regions: {sorted(unknown_regions)}")

    split_version = str(config["historical_input"]["split_version"])
    if split_manifest.get("split_version") != split_version:
        raise ValueError("Historical split manifest version is not the frozen corrected split")
    holdout_start = normalize_issue_time(split_manifest["final_holdout"]["start"])
    if issue_time >= holdout_start:
        raise ValueError("issue_time is inside the sealed final holdout")
    if any(issue_time + timedelta(hours=horizon) >= holdout_start for horizon in EXPECTED_HORIZONS):
        raise ValueError("A requested target time enters the sealed final holdout")

    replay_start = normalize_issue_time(config["replay_interval"]["start"])
    replay_end = normalize_issue_time(config["replay_interval"]["end"])
    if issue_time < replay_start:
        raise ValueError("issue_time precedes the strict fold-06 replay interval")
    if issue_time > replay_end:
        raise ValueError("issue_time follows the strict fold-06 replay interval")
    return issue_time


def load_verified_model_pack(
    root: Path,
    config: dict[str, Any],
    *,
    model_pack_override: str | None = None,
) -> LoadedModelPack:
    """Load exactly three checksum-verified fold-06 FG0 boosters."""
    pack_config = config["model_pack"]
    if model_pack_override is None:
        pack_path = _resolve_repository_path(root, str(pack_config["path"]))
    else:
        candidate = Path(model_pack_override)
        pack_path = (candidate if candidate.is_absolute() else root / candidate).resolve()
    manifest_path = pack_path / str(pack_config["manifest"])
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Strict replay model-pack manifest is missing: {manifest_path}")
    manifest = load_json_config(manifest_path)
    required_top_level = {
        "manifest_version": pack_config["manifest_version"],
        "purpose": pack_config["purpose"],
        "fold": config["replay_fold"],
        "feature_group": config["feature_contract"]["feature_group"],
        "feature_count": config["feature_contract"]["feature_count"],
        "feature_hash": config["feature_contract"]["ordered_feature_hash"],
        "information_scenario": config["feature_contract"]["information_scenario"],
        "split_version": config["historical_input"]["split_version"],
        "final_holdout_used": False,
        "recreated_model": True,
        "original_booster_bytes_recovered": False,
        "hyperparameter_tuning_performed": False,
        "scientific_model_selection_performed": False,
        "all_prediction_equivalence_pass": True,
        "all_metric_equivalence_pass": True,
        "strict_replay_technically_unblocked": True,
    }
    for key, expected in required_top_level.items():
        if manifest.get(key) != expected:
            raise ValueError(f"Model-pack provenance mismatch for {key}")

    ordered_names = _load_feature_contract(root, config)
    if tuple(manifest.get("ordered_feature_names", [])) != ordered_names:
        raise ValueError("Model-pack ordered features do not match the frozen FG0 contract")
    if canonical_feature_hash(ordered_names) != manifest["feature_hash"]:
        raise ValueError("Model-pack ordered feature hash is invalid")

    expected_rows = {int(row["horizon_hours"]): row for row in manifest.get("horizons", [])}
    if set(expected_rows) != set(EXPECTED_HORIZONS) or len(manifest.get("horizons", [])) != 3:
        raise ValueError("Model pack must contain exactly the 1h, 3h, and 6h horizons")

    boosters: dict[int, xgb.Booster] = {}
    artifact_hashes: dict[int, str] = {}
    for horizon in EXPECTED_HORIZONS:
        row = expected_rows[horizon]
        if int(row.get("feature_count", -1)) != len(ordered_names):
            raise ValueError(f"h{horizon} model feature count is invalid")
        if row.get("feature_hash") != manifest["feature_hash"]:
            raise ValueError(f"h{horizon} model feature hash is invalid")
        if row.get("split_version") != manifest["split_version"]:
            raise ValueError(f"h{horizon} model split version is invalid")
        if row.get("final_holdout_used") is not False:
            raise ValueError(f"h{horizon} model provenance reports final-holdout use")
        if row.get("validation_interval") != config["replay_interval"]:
            raise ValueError(f"h{horizon} validation interval is not fold 06")
        training_cutoff = normalize_issue_time(row["training_cutoff"])
        if training_cutoff >= normalize_issue_time(config["replay_interval"]["start"]):
            raise ValueError(f"h{horizon} training cutoff does not precede replay")

        expected_filename = str(pack_config["expected_filename_by_horizon"][str(horizon)])
        if Path(str(row.get("model_path", ""))).name != expected_filename:
            raise ValueError(f"h{horizon} manifest model path is invalid")
        model_path = pack_path / expected_filename
        if not model_path.is_file():
            raise FileNotFoundError(f"h{horizon} strict replay model is missing: {model_path}")
        actual_hash = sha256_file(model_path)
        expected_hash = str(pack_config["expected_sha256_by_horizon"][str(horizon)])
        if row.get("new_model_sha256") != expected_hash or actual_hash != expected_hash:
            raise ValueError(f"h{horizon} model checksum does not match verified provenance")
        if row.get("historical_booster_sha256") != expected_hash:
            raise ValueError(f"h{horizon} model does not match the historical booster hash")

        booster = xgb.Booster()
        booster.load_model(model_path)
        if booster.num_features() != len(ordered_names):
            raise ValueError(f"h{horizon} booster does not expose 96 FG0 inputs")
        if booster.feature_names is not None and tuple(booster.feature_names) != ordered_names:
            raise ValueError(f"h{horizon} embedded feature names differ from FG0")
        boosters[horizon] = booster
        artifact_hashes[horizon] = actual_hash

    return LoadedModelPack(
        pack_path=pack_path,
        manifest=manifest,
        ordered_feature_names=ordered_names,
        boosters=boosters,
        artifact_hashes=artifact_hashes,
        horizon_metadata=expected_rows,
    )


def load_verified_deployment_model_pack(
    root: Path,
    replay_config: dict[str, Any],
    pack_config: dict[str, Any],
) -> LoadedModelPack:
    """Load the separately versioned Phase 7C deployment-refit pack.

    Historical replay continues to use :func:`load_verified_model_pack`; this
    loader accepts the post-evaluation training provenance that strict replay
    intentionally forbids while enforcing the same FG0 feature contract.
    """
    pack_path = _resolve_repository_path(root, str(pack_config["path"]))
    manifest_path = pack_path / str(pack_config["manifest"])
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Deployment model-pack manifest is missing: {manifest_path}")
    if sha256_file(manifest_path) != str(pack_config["manifest_sha256"]):
        raise ValueError("Deployment model-pack manifest checksum mismatch")
    manifest = load_json_config(manifest_path)
    required = {
        "schema_version": "phase7c_fg0_deployment_model_pack_v1",
        "manifest_version": pack_config["manifest_version"],
        "purpose": "DEPLOYMENT REFIT - NOT THE SCIENTIFIC EVALUATION MODEL",
        "operational_role": "DEPLOYMENT_REFIT_NOT_SCIENTIFIC_EVALUATION_MODEL",
        "scientific_model_identity": "phase6a_fg0_pm25_final_evaluation_v1",
        "scientific_evaluation_completed_before_refit": True,
        "same_model_artifacts_as_scientific_release": False,
        "deployment_refit_performed": True,
        "former_final_holdout_observations_in_training": True,
        "final_scientific_release_modified": False,
        "feature_group": replay_config["feature_contract"]["feature_group"],
        "feature_count": replay_config["feature_contract"]["feature_count"],
        "feature_hash": replay_config["feature_contract"]["ordered_feature_hash"],
        "information_scenario": replay_config["feature_contract"]["information_scenario"],
        "parameter_set_id": "xgb_p03_deeper_regularized",
        "random_seed": 20260713,
        "fit_count": 3,
        "hyperparameter_search_count": 0,
        "early_stopping_used": False,
        "weather_models_fit": 0,
        "neural_models_fit": 0,
        "regions": list(REGIONS),
        "horizons_hours": list(EXPECTED_HORIZONS),
        "immutable_no_overwrite": True,
    }
    for key, expected in required.items():
        if manifest.get(key) != expected:
            raise ValueError(f"Deployment model-pack provenance mismatch for {key}")

    ordered_names = _load_feature_contract(root, replay_config)
    if tuple(manifest.get("ordered_feature_names", [])) != ordered_names:
        raise ValueError("Deployment pack ordered features do not match FG0")
    if canonical_feature_hash(ordered_names) != manifest["feature_hash"]:
        raise ValueError("Deployment pack ordered feature hash is invalid")

    expected_rows = {int(row["horizon_hours"]): row for row in manifest.get("horizons", [])}
    if set(expected_rows) != set(EXPECTED_HORIZONS) or len(manifest.get("horizons", [])) != 3:
        raise ValueError("Deployment pack must contain exactly the 1h, 3h and 6h models")

    boosters: dict[int, xgb.Booster] = {}
    artifact_hashes: dict[int, str] = {}
    for horizon in EXPECTED_HORIZONS:
        row = expected_rows[horizon]
        if row.get("feature_hash") != manifest["feature_hash"]:
            raise ValueError(f"h{horizon} deployment feature hash mismatch")
        if int(row.get("feature_count", -1)) != len(ordered_names):
            raise ValueError(f"h{horizon} deployment feature count mismatch")
        if row.get("deterministic_persisted_inference") is not True:
            raise ValueError(f"h{horizon} deployment persistence check did not pass")
        filename = str(pack_config["expected_filename_by_horizon"][str(horizon)])
        if Path(str(row.get("model_path", ""))).name != filename:
            raise ValueError(f"h{horizon} deployment model filename mismatch")
        model_path = pack_path / filename
        if not model_path.is_file():
            raise FileNotFoundError(f"h{horizon} deployment model is missing: {model_path}")
        actual_hash = sha256_file(model_path)
        expected_hash = str(pack_config["expected_sha256_by_horizon"][str(horizon)])
        if row.get("model_sha256") != expected_hash or actual_hash != expected_hash:
            raise ValueError(f"h{horizon} deployment model checksum mismatch")
        booster = xgb.Booster()
        booster.load_model(model_path)
        if booster.num_features() != len(ordered_names):
            raise ValueError(f"h{horizon} deployment booster does not expose 96 inputs")
        if booster.feature_names is not None and tuple(booster.feature_names) != ordered_names:
            raise ValueError(f"h{horizon} deployment booster feature order differs from FG0")
        boosters[horizon] = booster
        artifact_hashes[horizon] = actual_hash

    return LoadedModelPack(
        pack_path=pack_path,
        manifest=manifest,
        ordered_feature_names=ordered_names,
        boosters=boosters,
        artifact_hashes=artifact_hashes,
        horizon_metadata=expected_rows,
    )


def _derive_trend(
    observation: HistoricalObservation,
    points: tuple[ForecastPoint, ...],
    rule: dict[str, Any],
) -> TrendResult:
    horizon = int(rule["comparison_horizon_hours"])
    comparison = next((point for point in points if point.horizon_hours == horizon), None)
    method = str(rule["rule_id"])
    if observation.pm25_ugm3 is None or comparison is None:
        return TrendResult(
            region=observation.region,
            direction=None,
            status="NOT_DERIVED",
            method=method,
            reference_time=observation.observation_time,
            reference_pm25_ugm3=observation.pm25_ugm3,
            comparison_horizon_hours=horizon,
            comparison_pm25_ugm3=None if comparison is None else comparison.predicted_pm25_ugm3,
            interpretation="Unavailable because the reference observation or comparison forecast is absent.",
        )
    delta = comparison.predicted_pm25_ugm3 - observation.pm25_ugm3
    tolerance = float(rule["zero_tolerance_ugm3"])
    if delta > tolerance:
        direction = "RISING"
    elif delta < -tolerance:
        direction = "FALLING"
    else:
        direction = "STABLE"
    return TrendResult(
        region=observation.region,
        direction=direction,
        status=str(rule["status"]),
        method=method,
        reference_time=observation.observation_time,
        reference_pm25_ugm3=observation.pm25_ugm3,
        comparison_horizon_hours=horizon,
        comparison_pm25_ugm3=comparison.predicted_pm25_ugm3,
        interpretation=(
            "Presentation-only direction of the +6h continuous forecast relative to the "
            "latest available t-1 observation; zero tolerance, no classifier or alert threshold."
        ),
    )


def _result_id(
    request: ForecastRequest,
    issue_time: datetime,
    pack: LoadedModelPack,
) -> str:
    payload = {
        "issue_time": issue_time.isoformat(),
        "mode": request.mode,
        "model_family": request.model_family,
        "model_version": pack.manifest["manifest_version"],
        "regions": list(request.requested_regions),
        "artifact_hashes": {str(key): pack.artifact_hashes[key] for key in EXPECTED_HORIZONS},
        "feature_hash": pack.manifest["feature_hash"],
    }
    canonical = json.dumps(payload, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def forecast_strict_replay(
    request: ForecastRequest,
    *,
    config_path: Path | None = None,
    root: Path | None = None,
) -> ForecastResult:
    """Execute one strict fold-06 FG0 replay without loading any target truth."""
    repository = (root or project_root()).resolve()
    runtime_config_path = config_path or repository / DEFAULT_CONFIG
    config = load_json_config(runtime_config_path)
    split_path = _resolve_repository_path(
        repository, str(config["historical_input"]["split_manifest_path"])
    )
    split_manifest = load_json_config(split_path)
    issue_time = validate_replay_request(request, config, split_manifest)
    pack = load_verified_model_pack(
        repository,
        config,
        model_pack_override=request.model_pack,
    )

    feature_config_path = _resolve_repository_path(
        repository, str(config["feature_contract"]["phase3_feature_config_path"])
    )
    feature_config = load_json_config(feature_config_path)
    wide_path = _resolve_repository_path(
        repository, str(config["historical_input"]["wide_path"])
    )
    history = load_issue_history_wide(
        wide_path,
        split_manifest,
        pd.Timestamp(issue_time),
        lookback_hours=MAXIMUM_FG0_LOOKBACK_HOURS,
    )
    information_cutoff = issue_time - timedelta(hours=1)
    if history["timestamp_sgt"].max().to_pydatetime() != information_cutoff:
        raise ValueError("Historical input does not end at the Scenario B information cutoff")
    feature_rows = build_issue_feature_rows(
        history,
        pd.Timestamp(issue_time),
        feature_config,
        list(pack.ordered_feature_names),
    )
    if tuple(feature_rows["region"]) != tuple(REGIONS):
        raise ValueError("Runtime feature rows are not in canonical five-region order")
    if feature_rows.shape != (len(REGIONS), len(pack.ordered_feature_names) + 2):
        raise ValueError("Runtime feature matrix is not five rows by 96 FG0 features")
    feature_matrix = feature_rows[list(pack.ordered_feature_names)]
    if any(str(dtype) != "float32" for dtype in feature_matrix.dtypes):
        raise ValueError("Runtime FG0 feature matrix is not float32")

    all_points: list[ForecastPoint] = []
    for horizon in EXPECTED_HORIZONS:
        matrix = xgb.DMatrix(
            feature_matrix.to_numpy(dtype=np.float32, copy=True),
            feature_names=list(pack.ordered_feature_names),
        )
        predicted = pack.boosters[horizon].predict(matrix)
        if predicted.shape != (len(REGIONS),) or not np.isfinite(predicted).all():
            raise ValueError(f"h{horizon} inference did not return five finite predictions")
        for region, value in zip(REGIONS, predicted, strict=True):
            if region in request.requested_regions:
                all_points.append(
                    ForecastPoint(
                        region=region,
                        horizon_hours=horizon,
                        target_time=issue_time + timedelta(hours=horizon),
                        predicted_pm25_ugm3=float(value),
                        status="AVAILABLE",
                    )
                )

    observations: list[HistoricalObservation] = []
    latest = history.iloc[-1]
    for region in request.requested_regions:
        raw_value = float(latest[region])
        available = bool(np.isfinite(raw_value))
        observations.append(
            HistoricalObservation(
                region=region,
                observation_time=information_cutoff,
                pm25_ugm3=raw_value if available else None,
                unit=str(config["historical_input"]["unit"]),
                status="AVAILABLE" if available else "UNAVAILABLE",
            )
        )

    points = tuple(
        point
        for region in request.requested_regions
        for horizon in EXPECTED_HORIZONS
        for point in all_points
        if point.region == region and point.horizon_hours == horizon
    )
    expected_keys = {
        (region, horizon) for region in request.requested_regions for horizon in EXPECTED_HORIZONS
    }
    if {(point.region, point.horizon_hours) for point in points} != expected_keys:
        raise ValueError("Forecast output does not contain every requested region/horizon key")
    trends = tuple(
        _derive_trend(
            observation,
            tuple(point for point in points if point.region == observation.region),
            config["trend_rule"],
        )
        for observation in observations
    )

    cutoff_values = {
        normalize_issue_time(row["training_cutoff"])
        for row in pack.horizon_metadata.values()
    }
    if len(cutoff_values) != 1:
        raise ValueError("Model pack does not expose one shared issue-time training cutoff")
    training_cutoff = cutoff_values.pop()
    maximum_target_times = {
        str(horizon): str(pack.horizon_metadata[horizon]["maximum_training_target_time"])
        for horizon in EXPECTED_HORIZONS
    }
    if any(normalize_issue_time(value) >= issue_time for value in maximum_target_times.values()):
        raise ValueError("Model training target time does not precede replay issue time")

    model_pack_label = (
        str(pack.pack_path.relative_to(repository)).replace("\\", "/")
        if pack.pack_path.is_relative_to(repository)
        else str(pack.pack_path)
    )
    provenance = ForecastProvenance(
        purpose=str(pack.manifest["purpose"]),
        source_dataset_id=str(config["historical_input"]["source_dataset_id"]),
        source_snapshot_id=str(config["historical_input"]["source_snapshot_id"]),
        split_version=str(config["historical_input"]["split_version"]),
        feature_group=str(pack.manifest["feature_group"]),
        feature_count=int(pack.manifest["feature_count"]),
        ordered_feature_hash=str(pack.manifest["feature_hash"]),
        information_scenario=str(pack.manifest["information_scenario"]),
        artifact_sha256_by_horizon={
            str(horizon): pack.artifact_hashes[horizon] for horizon in EXPECTED_HORIZONS
        },
        historical_checkpoint_id_by_horizon={
            str(horizon): str(
                pack.horizon_metadata[horizon]["historical_checkpoint_identifier"]
            )
            for horizon in EXPECTED_HORIZONS
        },
        model_training_max_target_time_by_horizon=maximum_target_times,
        development_period=True,
        out_of_sample_for_loaded_fold_model=True,
        final_holdout_accessed_by_runtime=False,
        eligible_for_final_holdout_claim=False,
    )
    warnings = (
        "HISTORICAL REPLAY — DEVELOPMENT PERIOD — NOT LIVE.",
        "OUT-OF-SAMPLE FOR THE LOADED FOLD MODEL.",
        "NOT AN OFFICIAL NEA FORECAST.",
        "NOT FINAL-HOLDOUT EVIDENCE.",
        "Trend is deterministic presentation logic, not a classifier, warning, or scientific threshold.",
        "No empirical uncertainty interval is attached to this v0 replay route.",
    )
    return ForecastResult(
        schema_version=str(config["schema_version"]),
        result_id=_result_id(request, issue_time, pack),
        mode=str(config["mode"]),
        issue_time=issue_time,
        timezone=str(config["timezone"]),
        replay_fold=str(config["replay_fold"]),
        model_family=str(config["model_family"]),
        model_version=str(pack.manifest["manifest_version"]),
        model_pack=model_pack_label,
        model_training_cutoff=training_cutoff,
        information_cutoff=information_cutoff,
        regions=request.requested_regions,
        forecast_horizons_hours=EXPECTED_HORIZONS,
        current_historical_pm25=tuple(observations),
        forecasts=points,
        derived_trend=trends,
        status="SUCCESS",
        provenance=provenance,
        warnings=warnings,
    )

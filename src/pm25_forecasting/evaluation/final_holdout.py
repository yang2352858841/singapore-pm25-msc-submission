"""Fail-closed Phase 6 final-holdout preflight and one-time executor.

The dry-run path reads governance, code/configuration metadata and path
existence only.  It never opens the PM2.5 input container.  The execution path
is deliberately separate and requires the exact frozen acknowledgement.
"""

from __future__ import annotations

import csv
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from importlib import metadata
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

from pm25_forecasting.config import load_json_config
from pm25_forecasting.data.historical_pm25 import REGIONS, SGT
from pm25_forecasting.evaluation.metrics import forecast_skill, mae, rmse
from pm25_forecasting.features.pm25_features import (
    build_direct_target,
    build_feature_table,
    load_pre_holdout_wide,
)
from pm25_forecasting.forecasting.runtime import canonical_feature_hash
from pm25_forecasting.models.xgboost_validation import build_xgboost_model

DEFAULT_CONFIG = "configs/phase6b_final_evaluation_v2.json"
PREFLIGHT_OUTPUT = "reports/tables/phase6b2_final_holdout_preflight.json"
RETIRED_EXECUTION_ACKNOWLEDGEMENTS = frozenset(
    {
        "AUTHORISE_PHASE6A_FG0_PM25_FINAL_EVALUATION_V1_"
        "SUPERVISOR_FG0_FALLBACK_CONFIRMED_STRATEGY_"
        "311e1ce54068c8c9b3aaf9149ab9bf9d727d2568459aafaf16b3c89a27da7a0c"
    }
)
MINIMUM_FREE_DISK_BYTES = 10 * 1024**3
MINIMUM_AVAILABLE_RAM_BYTES = 4 * 1024**3


class FinalEvaluationGuardError(RuntimeError):
    """Raised when a frozen identity or one-time execution guard fails."""


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _resolve(root: Path, value: str) -> Path:
    path = (root / value).resolve()
    try:
        path.relative_to(root.resolve())
    except ValueError as error:
        raise FinalEvaluationGuardError(f"Configured path escapes repository: {value}") from error
    return path


def _atomic_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.name}.", suffix=".tmp", dir=path.parent
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(
                payload, handle, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False
            )
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def _timestamp_sgt() -> str:
    return datetime.now(ZoneInfo("Asia/Singapore")).isoformat(timespec="seconds")


def _git_commit(root: Path) -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=root, text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unavailable"


def _package_versions() -> dict[str, str]:
    packages = ("joblib", "numpy", "pandas", "scikit-learn", "xgboost")
    versions: dict[str, str] = {}
    for package in packages:
        try:
            versions[package] = metadata.version(package)
        except metadata.PackageNotFoundError:
            versions[package] = "NOT_INSTALLED"
    return versions


def _memory_status() -> dict[str, Any]:
    try:
        import psutil  # type: ignore[import-not-found]

        memory = psutil.virtual_memory()
        return {
            "available_bytes": int(memory.available),
            "total_bytes": int(memory.total),
            "check_method": "psutil.virtual_memory",
        }
    except (ImportError, AttributeError):
        if os.name == "nt":
            import ctypes

            class MemoryStatus(ctypes.Structure):
                _fields_ = [
                    ("length", ctypes.c_ulong),
                    ("memory_load", ctypes.c_ulong),
                    ("total_physical", ctypes.c_ulonglong),
                    ("available_physical", ctypes.c_ulonglong),
                    ("total_page_file", ctypes.c_ulonglong),
                    ("available_page_file", ctypes.c_ulonglong),
                    ("total_virtual", ctypes.c_ulonglong),
                    ("available_virtual", ctypes.c_ulonglong),
                    ("available_extended_virtual", ctypes.c_ulonglong),
                ]

            status = MemoryStatus()
            status.length = ctypes.sizeof(MemoryStatus)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return {
                    "available_bytes": int(status.available_physical),
                    "total_bytes": int(status.total_physical),
                    "check_method": "Windows GlobalMemoryStatusEx",
                }
        return {"available_bytes": None, "total_bytes": None, "check_method": "unavailable"}


def _environment(root: Path, output_parent: Path) -> dict[str, Any]:
    disk = shutil.disk_usage(output_parent if output_parent.exists() else root)
    return {
        "captured_at_sgt": _timestamp_sgt(),
        "python": sys.version,
        "executable": sys.executable,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "packages": _package_versions(),
        "git_commit": _git_commit(root),
        "disk": {
            "check_path": str(output_parent if output_parent.exists() else root),
            "free_bytes": int(disk.free),
            "total_bytes": int(disk.total),
        },
        "memory": _memory_status(),
    }


def _feature_names_from_reference(path: Path) -> tuple[str, ...]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    rows.sort(key=lambda row: int(row["feature_order"]))
    orders = [int(row["feature_order"]) for row in rows]
    if orders != list(range(1, 97)):
        raise FinalEvaluationGuardError("FG0 reference is not an exact ordered 1..96 contract")
    return tuple(str(row["feature_name"]) for row in rows)


def _expected_authoritative_projection(strategy: dict[str, Any]) -> dict[str, Any]:
    selected = strategy["selected_pm25_only_model_family"]
    protocol = strategy["final_holdout_protocol"]
    return {
        "protocol_id": protocol["protocol_id"],
        "model": {
            "family": selected["family"],
            "feature_group": selected["feature_group"],
            "parameter_set_id": selected["parameter_set_id"],
            "seed": selected["parameters"]["seed"],
            "fit_count": 3,
            "parameters": selected["parameters"],
        },
        "feature_contract": {
            "feature_count": selected["feature_count"],
            "ordered_feature_sha256": selected["ordered_feature_sha256"],
            "scenario": selected["scenario"],
            "latest_input": selected["latest_input_at_issue_time"],
            "information_cutoff_hours": 1,
        },
        "population": {
            "split_version": protocol["split_version"],
            "shared_embargo_hours": protocol["shared_embargo_hours"],
            "training_issue_time_start_sgt": protocol["scientific_training_issue_time_start_sgt"],
            "training_issue_time_end_sgt": protocol["scientific_training_issue_time_end_sgt"],
            "training_target_time_latest_sgt": protocol[
                "scientific_training_target_time_latest_sgt"
            ],
            "holdout_issue_time_start_sgt": protocol["holdout_issue_time_start_sgt"],
            "holdout_issue_time_end_sgt": protocol["holdout_issue_time_end_sgt"],
            "horizons_hours": protocol["horizons_hours"],
            "regions": protocol["regions"],
        },
        "metrics": {
            "primary": protocol["primary_metrics"],
            "secondary": protocol["secondary_descriptive_metrics"],
            "macro_definition": protocol["macro_definition"],
            "persistence_definition": protocol["persistence_definition"],
        },
    }


def validate_frozen_contract(root: Path, config_path: Path) -> dict[str, Any]:
    """Validate every frozen identity without opening the holdout-bearing input."""
    config = load_json_config(config_path)
    freeze_path = _resolve(root, config["strategy_freeze"]["path"])
    freeze_hash = _sha256_file(freeze_path)
    if freeze_hash != config["strategy_freeze"]["sha256"]:
        raise FinalEvaluationGuardError("Strategy Freeze hash mismatch")
    strategy = load_json_config(freeze_path)
    if strategy.get("freeze_id") != config["strategy_freeze"]["freeze_id"]:
        raise FinalEvaluationGuardError("Strategy Freeze identity mismatch")
    if strategy.get("status") != "COMPLETE":
        raise FinalEvaluationGuardError("Strategy Freeze is not complete")

    projection = _expected_authoritative_projection(strategy)
    for key in ("protocol_id",):
        if config[key] != projection[key]:
            raise FinalEvaluationGuardError(f"Frozen protocol conflict: {key}")
    for section in ("model", "feature_contract", "population", "metrics"):
        for key, value in projection[section].items():
            if config[section].get(key) != value:
                raise FinalEvaluationGuardError(f"Frozen protocol conflict: {section}.{key}")

    if config["model"]["fit_count"] != len(config["population"]["horizons_hours"]):
        raise FinalEvaluationGuardError("Fit count must equal the three frozen horizons")
    if tuple(config["population"]["regions"]) != tuple(REGIONS):
        raise FinalEvaluationGuardError("Frozen region order mismatch")
    if config["prohibited_routes"] != {
        "weather": True,
        "tcn": True,
        "gru": True,
        "routing_change": True,
        "deployment_refit": True,
        "hyperparameter_search": True,
        "early_stopping": True,
        "silent_fallback": True,
    }:
        raise FinalEvaluationGuardError("Prohibited-route guard is incomplete")

    feature_spec = _resolve(root, config["feature_contract"]["reference_spec_path"])
    if _sha256_file(feature_spec) != config["feature_contract"]["reference_spec_sha256"]:
        raise FinalEvaluationGuardError("FG0 reference-spec hash mismatch")
    feature_names = _feature_names_from_reference(feature_spec)
    if (
        canonical_feature_hash(feature_names)
        != config["feature_contract"]["ordered_feature_sha256"]
    ):
        raise FinalEvaluationGuardError("FG0 ordered feature hash mismatch")

    phase3_path = _resolve(root, config["feature_contract"]["phase3_config_path"])
    if _sha256_file(phase3_path) != config["feature_contract"]["phase3_config_sha256"]:
        raise FinalEvaluationGuardError("Phase 3 feature/config hash mismatch")
    phase3 = load_json_config(phase3_path)
    matches = [
        item
        for item in phase3["parameter_sets"]
        if item["parameter_set_id"] == config["model"]["parameter_set_id"]
    ]
    if len(matches) != 1:
        raise FinalEvaluationGuardError("Frozen p03 parameter set is not unique")
    expected_core = {
        key: value
        for key, value in config["model"]["parameters"].items()
        if key
        in {
            "n_estimators",
            "learning_rate",
            "max_depth",
            "min_child_weight",
            "subsample",
            "colsample_bytree",
            "reg_alpha",
            "reg_lambda",
        }
    }
    actual_core = {key: matches[0][key] for key in expected_core}
    if actual_core != expected_core:
        raise FinalEvaluationGuardError("Frozen p03 parameters conflict with Phase 3 source")
    if (
        phase3["random_seed"] != config["model"]["seed"]
        or phase3["tree_method"] != config["model"]["parameters"]["tree_method"]
        or phase3["n_jobs"] != config["model"]["parameters"]["n_jobs"]
    ):
        raise FinalEvaluationGuardError("Frozen deterministic model controls conflict")

    split_path = _resolve(root, config["population"]["split_manifest_path"])
    split = load_json_config(split_path)
    population = config["population"]
    if split["split_version"] != population["split_version"]:
        raise FinalEvaluationGuardError("Split-version mismatch")
    if split["purge_policy"]["training_to_validation_embargo_issue_rows"] != 6:
        raise FinalEvaluationGuardError("Six-hour purge mismatch")
    if split["final_holdout"]["start"] != population["holdout_issue_time_start_sgt"]:
        raise FinalEvaluationGuardError("Holdout start metadata mismatch")
    if split["final_holdout"]["end"] != population["holdout_issue_time_end_sgt"]:
        raise FinalEvaluationGuardError("Holdout end metadata mismatch")
    if split["final_holdout"].get("evaluated_in_phase2") is not False:
        raise FinalEvaluationGuardError("Split manifest does not retain sealed status")

    return {
        "config": config,
        "strategy": strategy,
        "strategy_path": freeze_path,
        "strategy_sha256": freeze_hash,
        "feature_names": feature_names,
        "phase3_config": phase3,
        "phase3_config_path": phase3_path,
        "split_manifest": split,
        "split_manifest_path": split_path,
    }


def validate_amendment_aware_contract(root: Path, config_path: Path) -> dict[str, Any]:
    """Validate the frozen science plus the Phase 6B1 governance amendment."""
    validated = validate_frozen_contract(root, config_path)
    config = validated["config"]
    amendment = config.get("governance_amendment")
    if not isinstance(amendment, dict):
        raise FinalEvaluationGuardError(
            "Phase 6B1 amendment binding is required; the historical v1 gate is retired"
        )
    amendment_path = _resolve(root, amendment["path"])
    amendment_hash = _sha256_file(amendment_path)
    if amendment_hash != amendment["sha256"]:
        raise FinalEvaluationGuardError("Phase 6B1 amendment hash mismatch")
    amendment_text = amendment_path.read_text(encoding="utf-8")
    expected_identity = f"`{amendment['amendment_id']}`"
    if expected_identity not in amendment_text:
        raise FinalEvaluationGuardError("Phase 6B1 amendment identity mismatch")
    if "**Status:** `FROZEN BEFORE FINAL SCORE RELEASE`" not in amendment_text:
        raise FinalEvaluationGuardError("Phase 6B1 amendment is not frozen")
    if amendment["supervisor_acknowledgement"] != "PREFERRED / DOCUMENTED IF AVAILABLE":
        raise FinalEvaluationGuardError("Phase 6B1 supervisor classification mismatch")
    if amendment["explicit_controlling_university_rule_would_block"] is not True:
        raise FinalEvaluationGuardError("Phase 6B1 university-rule fail-closed guard is missing")
    validated["amendment_path"] = amendment_path
    validated["amendment_sha256"] = amendment_hash
    validated["amendment_id"] = amendment["amendment_id"]
    return validated


def build_preflight(root: Path, config_path: Path) -> dict[str, Any]:
    """Build a metadata-only readiness record; never open the PM2.5 container."""
    validated = validate_amendment_aware_contract(root, config_path)
    config = validated["config"]
    publication = config["publication"]
    release = _resolve(root, publication["release_directory"])
    staging = _resolve(root, publication["staging_directory"])
    lock = _resolve(root, publication["execution_lock"])
    input_path = _resolve(root, config["input"]["processed_wide_path"])
    runner_path = root / "scripts" / "run_phase6b_final_evaluation.py"
    engine_path = root / "src" / "pm25_forecasting" / "evaluation" / "final_holdout.py"
    output_state = {
        "release_directory_absent": not release.exists(),
        "staging_directory_absent": not staging.exists(),
        "execution_lock_absent": not lock.exists(),
    }
    environment = _environment(root, release.parent)
    disk_ready = environment["disk"]["free_bytes"] >= MINIMUM_FREE_DISK_BYTES
    memory_available = environment["memory"]["available_bytes"]
    memory_ready = (
        isinstance(memory_available, int) and memory_available >= MINIMUM_AVAILABLE_RAM_BYTES
    )
    technical_ready = (
        input_path.exists() and all(output_state.values()) and disk_ready and memory_ready
    )
    return {
        "schema_version": "phase6b2_final_holdout_preflight_v2",
        "generated_at_sgt": _timestamp_sgt(),
        "mode": "NO_HOLDOUT_ACCESS_DRY_RUN",
        "scientific_final_evaluation_count": 0,
        "holdout_access": {
            "input_path_existence_checked": True,
            "input_path_exists": input_path.exists(),
            "input_opened": False,
            "final_holdout_rows_loaded": 0,
            "final_holdout_targets_inspected": 0,
            "final_holdout_rows_scored": 0,
            "input_container_hashed": False,
            "recorded_incident_acknowledged": True,
            "status": "sealed for scientific evaluation with a recorded byte-level access incident",
        },
        "frozen_protocol": {
            "protocol_id": config["protocol_id"],
            "strategy_freeze_id": config["strategy_freeze"]["freeze_id"],
            "strategy_freeze_sha256": validated["strategy_sha256"],
            "model_family": config["model"]["family"],
            "parameter_set_id": config["model"]["parameter_set_id"],
            "seed": config["model"]["seed"],
            "fit_count": config["model"]["fit_count"],
            "feature_group": config["model"]["feature_group"],
            "feature_count": len(validated["feature_names"]),
            "ordered_feature_sha256": canonical_feature_hash(validated["feature_names"]),
            "scenario": config["feature_contract"]["scenario"],
            "latest_input": config["feature_contract"]["latest_input"],
            "split_version": config["population"]["split_version"],
            "shared_embargo_hours": config["population"]["shared_embargo_hours"],
            "training_issue_time_start_sgt": config["population"]["training_issue_time_start_sgt"],
            "training_issue_time_end_sgt": config["population"]["training_issue_time_end_sgt"],
            "training_target_time_latest_sgt": config["population"][
                "training_target_time_latest_sgt"
            ],
            "holdout_issue_time_start_sgt": config["population"]["holdout_issue_time_start_sgt"],
            "holdout_issue_time_end_sgt": config["population"]["holdout_issue_time_end_sgt"],
            "horizons_hours": config["population"]["horizons_hours"],
            "regions": config["population"]["regions"],
        },
        "governance_amendment": {
            "amendment_id": validated["amendment_id"],
            "amendment_path": str(validated["amendment_path"].relative_to(root)).replace("\\", "/"),
            "amendment_sha256": validated["amendment_sha256"],
            "supervisor_acknowledgement": config["governance_amendment"][
                "supervisor_acknowledgement"
            ],
            "supervisor_approval_claimed": False,
            "explicit_controlling_university_rule_would_block": config["governance_amendment"][
                "explicit_controlling_university_rule_would_block"
            ],
        },
        "runner_identity": {
            "config_path": str(config_path.relative_to(root)).replace("\\", "/"),
            "config_sha256": _sha256_file(config_path),
            "runner_path": str(runner_path.relative_to(root)).replace("\\", "/"),
            "runner_sha256": _sha256_file(runner_path),
            "engine_path": str(engine_path.relative_to(root)).replace("\\", "/"),
            "engine_sha256": _sha256_file(engine_path),
        },
        "metric_schema": config["metrics"],
        "persistence_baseline_contract": config["metrics"]["persistence_definition"],
        "prohibited_routes": config["prohibited_routes"],
        "post_score_rules": config["post_score_rules"],
        "predeclared_outputs": [
            f"{publication['release_directory']}/{item}" for item in publication["outputs"]
        ],
        "output_state": output_state,
        "execution_guard": {
            "acknowledgement_required": True,
            "required_acknowledgement": config["required_execution_acknowledgement"],
            "strategy_hash_bound": True,
            "amendment_hash_bound": True,
            "old_supervisor_confirmation_acknowledgement_accepted": False,
            "exclusive_execution_lock": True,
            "atomic_directory_publication": True,
            "immutable_no_overwrite_manifest": True,
            "recovery_publication_only_supported": True,
            "required_recovery_acknowledgement": config["required_recovery_acknowledgement"],
        },
        "governance_classification": {
            "supervisor_acknowledgement": "PREFERRED / DOCUMENTED IF AVAILABLE",
            "supervisor_approval_claimed": False,
            "scientific_execution_blocked_by_unavailable_acknowledgement": False,
            "controlling_university_rule_exception": True,
            "live_demo_only_non_blocking": [
                "stale-live-input policy",
                "lightweight caution/risk-cue depth",
            ],
            "optional_non_blocking": [
                "edge/hardware continuation after final evaluation",
                "Vision",
            ],
        },
        "environment": environment,
        "resource_readiness": {
            "disk_observation_available": True,
            "minimum_free_disk_bytes": MINIMUM_FREE_DISK_BYTES,
            "disk_ready": disk_ready,
            "memory_observation_available": memory_available is not None,
            "minimum_available_memory_bytes": MINIMUM_AVAILABLE_RAM_BYTES,
            "memory_ready": memory_ready,
        },
        "readiness": {
            "technical_runner_ready": technical_ready,
            "amendment_aware_gate_ready": technical_ready,
            "ready_for_separate_one_time_authorisation": technical_ready,
            "one_time_authorisation_already_granted": False,
            "classification": "READY" if technical_ready else "BLOCKED",
            "remaining_blockers": [] if technical_ready else ["technical preflight failed"],
            "required_at_execution": (
                "deliberate explicit one-time scientific authorisation using the exact token"
            ),
        },
    }


def write_preflight(root: Path, payload: dict[str, Any], output: Path | None = None) -> Path:
    path = output or _resolve(root, PREFLIGHT_OUTPUT)
    _atomic_json(path, payload)
    return path


def _create_execution_lock(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())


def _load_complete_wide_for_authorised_execution(path: Path) -> pd.DataFrame:
    """Open the holdout-bearing input only on the explicitly authorised path."""
    usecols = ["timestamp_sgt", "quality_flag", *REGIONS]
    wide = pd.read_csv(path, usecols=usecols, low_memory=False)
    wide["timestamp_sgt"] = pd.to_datetime(wide["timestamp_sgt"], utc=True).dt.tz_convert(SGT)
    for region in REGIONS:
        wide[region] = pd.to_numeric(wide[region], errors="coerce")
    wide = wide.sort_values("timestamp_sgt").reset_index(drop=True)
    if not (wide["timestamp_sgt"].diff().dropna() == pd.Timedelta(hours=1)).all():
        raise FinalEvaluationGuardError("Authorised input is not a complete hourly grid")
    return wide


def _metric_row(frame: pd.DataFrame, prediction_column: str) -> dict[str, Any]:
    truth = frame["target_pm25_ugm3"]
    prediction = frame[prediction_column]
    absolute_error = (truth - prediction).abs()
    residual = truth - prediction
    return {
        "n": int(len(frame)),
        "mae": mae(truth, prediction),
        "rmse": rmse(truth, prediction),
        "mean_residual_bias": float(residual.mean()),
        "median_absolute_error": float(absolute_error.median()),
        "p90_absolute_error": float(absolute_error.quantile(0.90)),
        "p95_absolute_error": float(absolute_error.quantile(0.95)),
    }


def _event_metrics(frame: pd.DataFrame, threshold: float) -> dict[str, Any]:
    observed = (frame["target_pm25_ugm3"] > threshold).astype(int)
    predicted = (frame["fg0_prediction"] > threshold).astype(int)
    tp = int(((observed == 1) & (predicted == 1)).sum())
    fp = int(((observed == 0) & (predicted == 1)).sum())
    tn = int(((observed == 0) & (predicted == 0)).sum())
    fn = int(((observed == 1) & (predicted == 0)).sum())
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / (tp + fn) if tp + fn else None
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision is not None and recall is not None and precision + recall
        else None
    )
    average_precision = (
        float(average_precision_score(observed, frame["fg0_prediction"]))
        if observed.nunique() == 2
        else None
    )
    return {
        "threshold_rule": f"target_pm25_ugm3 > {threshold:g}",
        "n": int(len(frame)),
        "event_support": int(observed.sum()),
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "average_precision": average_precision,
    }


def _failure_summaries(
    predictions: pd.DataFrame,
    thresholds: dict[int, dict[str, Any]],
    config: dict[str, Any],
) -> dict[str, Any]:
    threshold = float(config["metrics"]["fixed_event_threshold_ugm3"])
    tolerance = float(config["metrics"]["direction_tolerance_ugm3"])
    top_n = int(config["metrics"]["largest_error_rows_per_horizon"])
    event_rows: list[dict[str, Any]] = []
    strata_rows: list[dict[str, Any]] = []
    ramp_rows: list[dict[str, Any]] = []
    largest_rows: list[dict[str, Any]] = []
    for horizon, horizon_frame in predictions.groupby("horizon_hours", sort=True):
        horizon = int(horizon)
        groups = [("all_regions_pooled", horizon_frame), *horizon_frame.groupby("region")]
        for region, group in groups:
            event_rows.append(
                {
                    "horizon_hours": horizon,
                    "region": str(region),
                    **_event_metrics(group, threshold),
                }
            )
        target_thresholds = thresholds[horizon]["target_quantiles"]
        bounds = [float("-inf"), *target_thresholds.values(), float("inf")]
        labels = ["below_q50", "q50_to_q75", "q75_to_q90", "q90_to_q95", "above_q95"]
        for label, lower, upper in zip(labels, bounds[:-1], bounds[1:], strict=True):
            group = horizon_frame[
                (horizon_frame["target_pm25_ugm3"] > lower)
                & (horizon_frame["target_pm25_ugm3"] <= upper)
            ]
            if not group.empty:
                strata_rows.append(
                    {
                        "horizon_hours": horizon,
                        "stratum": label,
                        "lower_exclusive": None if np.isneginf(lower) else lower,
                        "upper_inclusive": None if np.isposinf(upper) else upper,
                        **_metric_row(group, "fg0_prediction"),
                    }
                )
        signed_change = horizon_frame["target_pm25_ugm3"] - horizon_frame["persistence_prediction"]
        ramp_q90 = float(thresholds[horizon]["absolute_change_quantiles"]["q90"])
        enriched = horizon_frame.assign(signed_change=signed_change)
        categories = {
            "rapid_rise": enriched[
                (enriched["signed_change"].abs() > ramp_q90)
                & (enriched["signed_change"] > tolerance)
            ],
            "rapid_fall": enriched[
                (enriched["signed_change"].abs() > ramp_q90)
                & (enriched["signed_change"] < -tolerance)
            ],
        }
        for category, group in categories.items():
            if group.empty:
                ramp_rows.append({"horizon_hours": horizon, "category": category, "n": 0})
            else:
                ramp_rows.append(
                    {
                        "horizon_hours": horizon,
                        "category": category,
                        **_metric_row(group, "fg0_prediction"),
                    }
                )
        largest = horizon_frame.nlargest(top_n, "absolute_error")
        for row in largest.itertuples(index=False):
            largest_rows.append(
                {
                    "horizon_hours": horizon,
                    "issue_time_sgt": row.issue_time_sgt.isoformat(),
                    "target_time_sgt": row.target_time_sgt.isoformat(),
                    "region": row.region,
                    "target_pm25_ugm3": float(row.target_pm25_ugm3),
                    "fg0_prediction": float(row.fg0_prediction),
                    "persistence_prediction": float(row.persistence_prediction),
                    "absolute_error": float(row.absolute_error),
                }
            )
    return {
        "fixed_event_metrics": event_rows,
        "pre_holdout_thresholds": thresholds,
        "target_concentration_strata": strata_rows,
        "rapid_change_summaries": ramp_rows,
        "largest_absolute_error_examples": largest_rows,
        "weather_conditioned_summaries_produced": False,
    }


def _training_thresholds(training: pd.DataFrame, horizons: list[int]) -> dict[int, dict[str, Any]]:
    result: dict[int, dict[str, Any]] = {}
    for horizon in horizons:
        frame = training[training["horizon_hours"] == horizon]
        target = frame["target_pm25_ugm3"].dropna()
        change = (frame["target_pm25_ugm3"] - frame["own_pm25_lag_1h"]).dropna().abs()
        result[horizon] = {
            "target_quantiles": {
                "q50": float(target.quantile(0.50)),
                "q75": float(target.quantile(0.75)),
                "q90": float(target.quantile(0.90)),
                "q95": float(target.quantile(0.95)),
            },
            "absolute_change_quantiles": {
                "q50": float(change.quantile(0.50)),
                "q90": float(change.quantile(0.90)),
            },
        }
    return result


def _write_csv(path: Path, frame: pd.DataFrame) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False, lineterminator="\n")


def _reject_retired_execution_acknowledgement(acknowledgement: str | None) -> None:
    if acknowledgement in RETIRED_EXECUTION_ACKNOWLEDGEMENTS:
        raise PermissionError("Retired supervisor-confirmation acknowledgement is not accepted")


def execute_once(root: Path, config_path: Path, acknowledgement: str | None) -> Path:
    """Run exactly one authorised fit/score/publication cycle."""
    _reject_retired_execution_acknowledgement(acknowledgement)
    validated = validate_amendment_aware_contract(root, config_path)
    config = validated["config"]
    if acknowledgement != config["required_execution_acknowledgement"]:
        raise PermissionError("Exact Phase 6 final-evaluation acknowledgement is required")
    input_path = _resolve(root, config["input"]["processed_wide_path"])
    if not input_path.is_file():
        raise FinalEvaluationGuardError("Recorded PM2.5 input path is unavailable")
    publication = config["publication"]
    release = _resolve(root, publication["release_directory"])
    staging = _resolve(root, publication["staging_directory"])
    lock = _resolve(root, publication["execution_lock"])
    if release.exists() or staging.exists() or lock.exists():
        raise FinalEvaluationGuardError(
            "One-time execution blocked: release, staging directory, or execution lock already exists"
        )
    started_at = _timestamp_sgt()
    _create_execution_lock(
        lock,
        {
            "protocol_id": config["protocol_id"],
            "strategy_freeze_sha256": validated["strategy_sha256"],
            "governance_amendment_id": validated["amendment_id"],
            "governance_amendment_sha256": validated["amendment_sha256"],
            "started_at_sgt": started_at,
            "state": "ONE_TIME_EXECUTION_STARTED_DO_NOT_RERUN",
        },
    )
    staging.mkdir(parents=True, exist_ok=False)
    environment = _environment(root, release.parent)
    _atomic_json(staging / "environment.json", environment)
    _atomic_json(
        staging / "pre_score_contract.json",
        {
            "protocol_id": config["protocol_id"],
            "strategy_freeze_sha256": validated["strategy_sha256"],
            "governance_amendment_id": validated["amendment_id"],
            "governance_amendment_sha256": validated["amendment_sha256"],
            "feature_sha256": config["feature_contract"]["ordered_feature_sha256"],
            "parameter_set_id": config["model"]["parameter_set_id"],
            "population": config["population"],
            "metrics": config["metrics"],
            "post_score_rules": config["post_score_rules"],
            "runner_identity": {
                "config_sha256": _sha256_file(config_path),
                "runner_sha256": _sha256_file(root / "scripts" / "run_phase6b_final_evaluation.py"),
                "engine_sha256": _sha256_file(Path(__file__).resolve()),
            },
            "frozen_at_sgt": started_at,
        },
    )

    development_wide = load_pre_holdout_wide(input_path, validated["split_manifest"])
    phase3 = validated["phase3_config"]
    feature_names = list(validated["feature_names"])
    features = build_feature_table(development_wide, phase3, include_current_own=False)
    train_end = pd.Timestamp(config["population"]["training_issue_time_end_sgt"])
    train_start = pd.Timestamp(config["population"]["training_issue_time_start_sgt"])
    horizons = [int(value) for value in config["population"]["horizons_hours"]]
    models: dict[int, Any] = {}
    training_frames: list[pd.DataFrame] = []
    parameter_set = {
        "parameter_set_id": config["model"]["parameter_set_id"],
        **{
            key: config["model"]["parameters"][key]
            for key in (
                "n_estimators",
                "learning_rate",
                "max_depth",
                "min_child_weight",
                "subsample",
                "colsample_bytree",
                "reg_alpha",
                "reg_lambda",
            )
        },
    }
    model_directory = staging / "scientific_models"
    model_directory.mkdir(parents=True, exist_ok=True)
    for horizon in horizons:
        dataset = build_direct_target(features, development_wide, horizon)
        train = dataset[
            (dataset["issue_time_sgt"] >= train_start)
            & (dataset["issue_time_sgt"] <= train_end)
            & dataset["target_pm25_ugm3"].notna()
        ].copy()
        if train.empty:
            raise FinalEvaluationGuardError(f"Empty frozen training population for h={horizon}")
        latest_allowed = pd.Timestamp(config["population"]["training_target_time_latest_sgt"])
        holdout_start = pd.Timestamp(config["population"]["holdout_issue_time_start_sgt"])
        if (
            train["target_time_sgt"].max() > latest_allowed
            or not (train["target_time_sgt"] < holdout_start).all()
        ):
            raise FinalEvaluationGuardError("Pre-holdout training boundary failed")
        model = build_xgboost_model(
            parameter_set,
            config["model"]["seed"],
            config["model"]["parameters"]["n_jobs"],
            config["model"]["parameters"]["tree_method"],
        )
        model.fit(train[feature_names], train["target_pm25_ugm3"])
        model.save_model(model_directory / f"fg0_h{horizon}.ubj")
        models[horizon] = model
        training_frames.append(train[["horizon_hours", "target_pm25_ugm3", "own_pm25_lag_1h"]])
    training = pd.concat(training_frames, ignore_index=True)
    thresholds = _training_thresholds(training, horizons)

    # The first holdout-bearing open occurs only here, after the exact models,
    # thresholds, row rules, metric schema and output template are frozen.
    complete_wide = _load_complete_wide_for_authorised_execution(input_path)
    complete_features = build_feature_table(complete_wide, phase3, include_current_own=False)
    holdout_start = pd.Timestamp(config["population"]["holdout_issue_time_start_sgt"])
    holdout_end = pd.Timestamp(config["population"]["holdout_issue_time_end_sgt"])
    prediction_frames: list[pd.DataFrame] = []
    for horizon in horizons:
        dataset = build_direct_target(complete_features, complete_wide, horizon)
        holdout = dataset[
            (dataset["issue_time_sgt"] >= holdout_start)
            & (dataset["issue_time_sgt"] <= holdout_end)
            & dataset["target_pm25_ugm3"].notna()
            & dataset["own_pm25_lag_1h"].notna()
        ].copy()
        if holdout.empty or set(holdout["region"]) != set(REGIONS):
            raise FinalEvaluationGuardError(f"Invalid final population for h={horizon}")
        holdout["fg0_prediction"] = models[horizon].predict(holdout[feature_names]).astype(float)
        holdout["persistence_prediction"] = holdout["own_pm25_lag_1h"].astype(float)
        holdout["residual"] = holdout["target_pm25_ugm3"] - holdout["fg0_prediction"]
        holdout["absolute_error"] = holdout["residual"].abs()
        prediction_frames.append(
            holdout[
                [
                    "issue_time_sgt",
                    "target_time_sgt",
                    "horizon_hours",
                    "region",
                    "target_pm25_ugm3",
                    "fg0_prediction",
                    "persistence_prediction",
                    "residual",
                    "absolute_error",
                    "issue_quality_flag",
                    "target_quality_flag",
                ]
            ]
        )
    predictions = pd.concat(prediction_frames, ignore_index=True)

    regional_rows: list[dict[str, Any]] = []
    persistence_rows: list[dict[str, Any]] = []
    macro_rows: list[dict[str, Any]] = []
    for horizon, horizon_frame in predictions.groupby("horizon_hours", sort=True):
        per_region: list[dict[str, Any]] = []
        persistence_per_region: list[dict[str, Any]] = []
        for region, frame in horizon_frame.groupby("region", sort=True):
            fg0 = _metric_row(frame, "fg0_prediction")
            persistence = _metric_row(frame, "persistence_prediction")
            fg0_row = {
                "horizon_hours": int(horizon),
                "region": str(region),
                **fg0,
                "mae_skill_vs_persistence": forecast_skill(fg0["mae"], persistence["mae"]),
            }
            persistence_row = {
                "horizon_hours": int(horizon),
                "region": str(region),
                **persistence,
            }
            regional_rows.append(fg0_row)
            persistence_rows.append(persistence_row)
            per_region.append(fg0_row)
            persistence_per_region.append(persistence_row)
        macro = {
            "horizon_hours": int(horizon),
            "region": "equal_region_macro",
            "n": int(sum(row["n"] for row in per_region)),
        }
        for key in (
            "mae",
            "rmse",
            "mean_residual_bias",
            "median_absolute_error",
            "p90_absolute_error",
            "p95_absolute_error",
        ):
            macro[key] = float(np.mean([row[key] for row in per_region]))
        persistence_macro_mae = float(np.mean([row["mae"] for row in persistence_per_region]))
        macro["mae_skill_vs_persistence"] = forecast_skill(macro["mae"], persistence_macro_mae)
        macro_rows.append(macro)
        persistence_macro = {
            "horizon_hours": int(horizon),
            "region": "equal_region_macro",
            "n": int(sum(row["n"] for row in persistence_per_region)),
        }
        for key in (
            "mae",
            "rmse",
            "mean_residual_bias",
            "median_absolute_error",
            "p90_absolute_error",
            "p95_absolute_error",
        ):
            persistence_macro[key] = float(np.mean([row[key] for row in persistence_per_region]))
        persistence_rows.append(persistence_macro)

    month_rows: list[dict[str, Any]] = []
    predictions["target_month"] = predictions["target_time_sgt"].dt.strftime("%Y-%m")
    for keys, frame in predictions.groupby(["horizon_hours", "region", "target_month"], sort=True):
        month_rows.append(
            {
                "horizon_hours": int(keys[0]),
                "region": str(keys[1]),
                "target_month": str(keys[2]),
                **_metric_row(frame, "fg0_prediction"),
            }
        )

    _write_csv(staging / "final_regional_metrics_by_horizon.csv", pd.DataFrame(regional_rows))
    _write_csv(staging / "final_macro_metrics_by_horizon.csv", pd.DataFrame(macro_rows))
    _write_csv(staging / "final_matched_persistence_metrics.csv", pd.DataFrame(persistence_rows))
    _write_csv(staging / "final_month_metrics.csv", pd.DataFrame(month_rows))
    _write_csv(staging / "protected_final_predictions.csv", predictions)
    _atomic_json(
        staging / "final_failure_event_summaries.json",
        _failure_summaries(predictions, thresholds, config),
    )
    integrity = {
        "protocol_id": config["protocol_id"],
        "strategy_freeze_sha256": validated["strategy_sha256"],
        "feature_sha256": canonical_feature_hash(validated["feature_names"]),
        "parameter_set_id": config["model"]["parameter_set_id"],
        "seed": config["model"]["seed"],
        "fit_count": len(models),
        "hyperparameter_search_count": 0,
        "weather_models_fit": 0,
        "neural_models_fit": 0,
        "deployment_refits": 0,
        "prediction_rows": int(len(predictions)),
        "row_counts_by_horizon": {
            str(key): int(value)
            for key, value in predictions.groupby("horizon_hours").size().items()
        },
        "input_container_hashed": False,
    }
    _atomic_json(staging / "integrity_reproducibility_summary.json", integrity)
    completed_at = _timestamp_sgt()
    _atomic_json(
        staging / publication["score_complete_marker"],
        {
            "protocol_id": config["protocol_id"],
            "started_at_sgt": started_at,
            "completed_at_sgt": completed_at,
            "state": "SCORED_COMPLETE_PENDING_ATOMIC_PUBLICATION",
        },
    )

    hashed_files = sorted(
        path
        for path in staging.rglob("*")
        if path.is_file() and path.name != "execution_manifest.json"
    )
    manifest = {
        "schema_version": "phase6a_final_execution_manifest_v1",
        "protocol_id": config["protocol_id"],
        "strategy_freeze_id": config["strategy_freeze"]["freeze_id"],
        "strategy_freeze_sha256": validated["strategy_sha256"],
        "governance_amendment_id": validated["amendment_id"],
        "governance_amendment_sha256": validated["amendment_sha256"],
        "execution_started_at_sgt": started_at,
        "execution_completed_at_sgt": completed_at,
        "environment": environment,
        "integrity": integrity,
        "post_score_rules": config["post_score_rules"],
        "files_sha256": {
            str(path.relative_to(staging)).replace("\\", "/"): _sha256_file(path)
            for path in hashed_files
        },
        "immutable_no_overwrite": True,
    }
    _atomic_json(staging / "execution_manifest.json", manifest)
    manifest_hash = _sha256_file(staging / "execution_manifest.json")
    _atomic_json(
        staging / publication["release_marker"],
        {
            "protocol_id": config["protocol_id"],
            "execution_manifest_sha256": manifest_hash,
            "published_at_sgt": _timestamp_sgt(),
            "state": "FINAL_SCORE_RELEASED_IMMUTABLE_DO_NOT_RERUN_OR_RETUNE",
        },
    )
    os.replace(staging, release)
    return release


def recover_publication(root: Path, config_path: Path, acknowledgement: str | None) -> Path:
    """Publish a fully completed staging directory without refitting or rescoring."""
    validated = validate_amendment_aware_contract(root, config_path)
    config = validated["config"]
    if acknowledgement != config["required_recovery_acknowledgement"]:
        raise PermissionError("Exact recovery-only publication acknowledgement is required")
    publication = config["publication"]
    release = _resolve(root, publication["release_directory"])
    staging = _resolve(root, publication["staging_directory"])
    lock = _resolve(root, publication["execution_lock"])
    if release.exists():
        raise FinalEvaluationGuardError(
            "Final score is already released; recovery refuses overwrite"
        )
    if not lock.is_file() or not staging.is_dir():
        raise FinalEvaluationGuardError("Recovery requires the original lock and staging directory")
    score_marker = staging / publication["score_complete_marker"]
    manifest_path = staging / "execution_manifest.json"
    release_marker = staging / publication["release_marker"]
    if not score_marker.is_file() or not manifest_path.is_file() or not release_marker.is_file():
        raise FinalEvaluationGuardError(
            "Recovery is publication-only; complete scored artefacts are absent"
        )
    manifest = load_json_config(manifest_path)
    if manifest.get("protocol_id") != config["protocol_id"]:
        raise FinalEvaluationGuardError("Recovery manifest protocol mismatch")
    if (
        manifest.get("governance_amendment_id") != validated["amendment_id"]
        or manifest.get("governance_amendment_sha256") != validated["amendment_sha256"]
    ):
        raise FinalEvaluationGuardError("Recovery manifest amendment mismatch")
    for relative, expected_hash in manifest["files_sha256"].items():
        path = _resolve(staging, relative)
        if not path.is_file() or _sha256_file(path) != expected_hash:
            raise FinalEvaluationGuardError(f"Recovery integrity failure: {relative}")
    release_record = load_json_config(release_marker)
    if release_record["execution_manifest_sha256"] != _sha256_file(manifest_path):
        raise FinalEvaluationGuardError("Recovery execution-manifest hash mismatch")
    os.replace(staging, release)
    return release

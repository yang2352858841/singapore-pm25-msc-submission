"""Phase 7C deployment-only FG0 refit and compact model-pack publication."""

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
import time
from datetime import datetime
from importlib import metadata
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pandas as pd
import xgboost as xgb

from pm25_forecasting.config import load_json_config
from pm25_forecasting.data.historical_pm25 import REGIONS, SGT
from pm25_forecasting.features.pm25_features import build_direct_target, build_feature_table
from pm25_forecasting.forecasting.runtime import canonical_feature_hash, sha256_file
from pm25_forecasting.models.xgboost_validation import build_xgboost_model

DEPLOYMENT_IDENTITY = "fg0_pm25_deployment_refit_v1"
SCIENTIFIC_IDENTITY = "phase6a_fg0_pm25_final_evaluation_v1"
FEATURE_HASH = "9fba69ac579fd1d88ccff18783376444a723b0ccf34991a148958bcda47f74b4"
EXPECTED_HORIZONS = (1, 3, 6)


class DeploymentRefitError(RuntimeError):
    """Raised when the deployment-only training or publication contract fails."""


def _resolve(root: Path, value: str) -> Path:
    candidate = (root / value).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError as error:
        raise DeploymentRefitError(f"Configured path escapes repository: {value}") from error
    return candidate


def _timestamp_sgt() -> str:
    return datetime.now(ZoneInfo("Asia/Singapore")).isoformat(timespec="seconds")


def _git_commit(root: Path) -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=root,
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unavailable"


def _package_versions() -> dict[str, str]:
    packages = ("numpy", "pandas", "scikit-learn", "xgboost")
    return {package: metadata.version(package) for package in packages}


def _atomic_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.name}.", suffix=".tmp", dir=path.parent
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def _ordered_feature_names(path: Path) -> tuple[str, ...]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    rows.sort(key=lambda row: int(row["feature_order"]))
    orders = [int(row["feature_order"]) for row in rows]
    names = tuple(str(row["feature_name"]) for row in rows)
    if orders != list(range(1, 97)) or len(names) != 96:
        raise DeploymentRefitError("FG0 reference is not an exact ordered 96-feature contract")
    if canonical_feature_hash(names) != FEATURE_HASH:
        raise DeploymentRefitError("FG0 ordered feature hash does not match the frozen contract")
    return names


def _release_snapshot(root: Path, config: dict[str, Any]) -> dict[str, Any]:
    protected = config["protected_scientific_release"]
    release = _resolve(root, protected["directory"])
    execution_path = _resolve(root, protected["execution_manifest"])
    validation_path = _resolve(root, protected["release_validation_manifest"])
    execution = load_json_config(execution_path)
    validation = load_json_config(validation_path)
    if execution.get("protocol_id") != SCIENTIFIC_IDENTITY:
        raise DeploymentRefitError("Protected release protocol identity mismatch")
    if validation.get("release_integrity_status") != "PASS":
        raise DeploymentRefitError("Protected scientific release is not integrity-valid")
    if validation.get("scientific_final_evaluation_count") != 1:
        raise DeploymentRefitError("Scientific evaluation count is not exactly one")
    expected_execution_hash = str(validation["execution_manifest_sha256"])
    if sha256_file(execution_path) != expected_execution_hash:
        raise DeploymentRefitError("Protected execution manifest hash mismatch")
    member_hashes: dict[str, str] = {}
    for relative, expected_hash in execution["files_sha256"].items():
        path = release / relative
        if not path.is_file() or sha256_file(path) != expected_hash:
            raise DeploymentRefitError(f"Protected release member mismatch: {relative}")
        member_hashes[str(relative)] = str(expected_hash)
    return {
        "protocol_id": SCIENTIFIC_IDENTITY,
        "directory": str(release.relative_to(root)).replace("\\", "/"),
        "execution_manifest_sha256": expected_execution_hash,
        "release_validation_manifest_sha256": sha256_file(validation_path),
        "member_sha256": member_hashes,
    }


def validate_deployment_config(root: Path, config_path: Path) -> dict[str, Any]:
    """Validate that Phase 7C reuses the frozen FG0 contract without selection."""
    config = load_json_config(config_path)
    if config.get("deployment_model_identity") != DEPLOYMENT_IDENTITY:
        raise DeploymentRefitError("Deployment identity mismatch")
    if config.get("scientific_model_identity") != SCIENTIFIC_IDENTITY:
        raise DeploymentRefitError("Scientific identity mismatch")
    if DEPLOYMENT_IDENTITY == SCIENTIFIC_IDENTITY:
        raise DeploymentRefitError("Deployment and scientific identities must differ")
    if config.get("scientific_evaluation_completed_before_refit") is not True:
        raise DeploymentRefitError("Scientific evaluation must predate deployment refit")

    model = config["model"]
    if model["feature_group"] != "FG0_PM25":
        raise DeploymentRefitError("Only FG0_PM25 is authorised")
    if model["parameter_set_id"] != "xgb_p03_deeper_regularized":
        raise DeploymentRefitError("Only the frozen p03 configuration is authorised")
    if model["seed"] != 20260713 or model["fit_count"] != 3:
        raise DeploymentRefitError("Deployment fit count/seed mismatch")
    if tuple(model["horizons_hours"]) != EXPECTED_HORIZONS:
        raise DeploymentRefitError("Deployment horizons must be exactly 1, 3 and 6 hours")
    if tuple(model["regions"]) != tuple(REGIONS):
        raise DeploymentRefitError("Deployment region order mismatch")
    if any(
        (
            model["hyperparameter_search_count"] != 0,
            model["early_stopping"] is not False,
            model["model_family_selection"] is not False,
        )
    ):
        raise DeploymentRefitError("Search, early stopping and model-family selection are forbidden")

    feature = config["feature_contract"]
    spec_path = _resolve(root, feature["reference_spec_path"])
    phase3_path = _resolve(root, feature["phase3_config_path"])
    if sha256_file(spec_path) != feature["reference_spec_sha256"]:
        raise DeploymentRefitError("FG0 reference-spec hash mismatch")
    if sha256_file(phase3_path) != feature["phase3_config_sha256"]:
        raise DeploymentRefitError("Phase 3 configuration hash mismatch")
    feature_names = _ordered_feature_names(spec_path)
    phase3 = load_json_config(phase3_path)
    matches = [
        row
        for row in phase3["parameter_sets"]
        if row["parameter_set_id"] == model["parameter_set_id"]
    ]
    if len(matches) != 1:
        raise DeploymentRefitError("Frozen p03 configuration is not unique")
    core_keys = (
        "n_estimators",
        "learning_rate",
        "max_depth",
        "min_child_weight",
        "subsample",
        "colsample_bytree",
        "reg_alpha",
        "reg_lambda",
    )
    if {key: matches[0][key] for key in core_keys} != {
        key: model["parameters"][key] for key in core_keys
    }:
        raise DeploymentRefitError("Deployment parameters differ from frozen Phase 3 p03")
    if (
        phase3["random_seed"] != model["seed"]
        or phase3["n_jobs"] != model["parameters"]["n_jobs"]
        or phase3["tree_method"] != model["parameters"]["tree_method"]
    ):
        raise DeploymentRefitError("Deterministic XGBoost controls differ from Phase 3")

    population = config["training_population"]
    last_target = pd.Timestamp(population["last_observed_target_time_sgt"])
    for horizon in EXPECTED_HORIZONS:
        issue_end = pd.Timestamp(
            population["horizon_specific_issue_time_end_sgt"][str(horizon)]
        )
        if issue_end + pd.Timedelta(hours=horizon) != last_target:
            raise DeploymentRefitError(f"h{horizon} final target boundary is not purged exactly")
    if population["former_final_holdout_observations_allowed"] is not True:
        raise DeploymentRefitError("Post-evaluation historical use is not enabled")
    if population["future_or_unobserved_data_allowed"] is not False:
        raise DeploymentRefitError("Future/unobserved data must be prohibited")

    release_snapshot = _release_snapshot(root, config)
    return {
        "config": config,
        "feature_names": feature_names,
        "phase3": phase3,
        "release_snapshot": release_snapshot,
    }


def _load_complete_wide(path: Path) -> pd.DataFrame:
    usecols = ["timestamp_sgt", "quality_flag", *REGIONS]
    wide = pd.read_csv(path, usecols=usecols, low_memory=False)
    wide["timestamp_sgt"] = pd.to_datetime(wide["timestamp_sgt"], utc=True).dt.tz_convert(SGT)
    for region in REGIONS:
        wide[region] = pd.to_numeric(wide[region], errors="coerce")
    wide = wide.sort_values("timestamp_sgt").reset_index(drop=True)
    if wide.empty or not (
        wide["timestamp_sgt"].diff().dropna() == pd.Timedelta(hours=1)
    ).all():
        raise DeploymentRefitError("Historical PM2.5 input is not a complete hourly grid")
    return wide


def _row_target_hash(frame: pd.DataFrame) -> str:
    columns = (
        "issue_time_sgt",
        "target_time_sgt",
        "horizon_hours",
        "region",
        "target_pm25_ugm3",
    )
    digest = hashlib.sha256()
    for column in columns:
        series = frame[column]
        if isinstance(series.dtype, pd.DatetimeTZDtype):
            series = series.astype("string")
        digest.update(column.encode("utf-8"))
        digest.update(pd.util.hash_pandas_object(series, index=False).to_numpy("uint64").tobytes())
    return digest.hexdigest()


def train_deployment_refit(root: Path, config_path: Path) -> Path:
    """Fit exactly three deployment models and publish a no-overwrite compact pack."""
    validated = validate_deployment_config(root, config_path)
    config = validated["config"]
    output = config["output"]
    pack_directory = _resolve(root, output["model_pack_directory"])
    machine_manifest_path = _resolve(root, output["machine_readable_manifest"])
    if pack_directory.exists() or machine_manifest_path.exists():
        raise DeploymentRefitError("Deployment pack or manifest already exists; overwrite refused")

    source_path = _resolve(root, config["training_population"]["source_path"])
    if not source_path.is_file():
        raise DeploymentRefitError("Historical PM2.5 input is unavailable")
    started_at = _timestamp_sgt()
    started_clock = time.perf_counter()
    wide = _load_complete_wide(source_path)
    population = config["training_population"]
    last_observed = pd.Timestamp(population["last_observed_target_time_sgt"])
    if wide["timestamp_sgt"].max() != last_observed:
        raise DeploymentRefitError("Configured final observed timestamp does not match the input")

    feature_names = list(validated["feature_names"])
    features = build_feature_table(wide, validated["phase3"], include_current_own=False)
    issue_start = pd.Timestamp(population["issue_time_start_sgt"])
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

    staging = pack_directory.parent / f".{pack_directory.name}.staging"
    if staging.exists():
        raise DeploymentRefitError("Deployment staging directory already exists")
    staging.mkdir(parents=True, exist_ok=False)
    horizon_rows: list[dict[str, Any]] = []
    try:
        for horizon in EXPECTED_HORIZONS:
            dataset = build_direct_target(features, wide, horizon)
            issue_end = pd.Timestamp(
                population["horizon_specific_issue_time_end_sgt"][str(horizon)]
            )
            train = dataset[
                (dataset["issue_time_sgt"] >= issue_start)
                & (dataset["issue_time_sgt"] <= issue_end)
                & dataset["target_pm25_ugm3"].notna()
            ].copy()
            if train.empty:
                raise DeploymentRefitError(f"Empty deployment training population for h{horizon}")
            if train["target_time_sgt"].max() > last_observed:
                raise DeploymentRefitError(f"h{horizon} contains an unobserved target")
            if train["issue_time_sgt"].max() != issue_end:
                raise DeploymentRefitError(f"h{horizon} did not use its maximum legitimate issue time")

            model = build_xgboost_model(
                parameter_set,
                config["model"]["seed"],
                config["model"]["parameters"]["n_jobs"],
                config["model"]["parameters"]["tree_method"],
            )
            fit_started = time.perf_counter()
            model.fit(train[feature_names], train["target_pm25_ugm3"])
            fit_seconds = time.perf_counter() - fit_started
            filename = output["model_filename_by_horizon"][str(horizon)]
            model_path = staging / filename
            model.save_model(model_path)
            booster = xgb.Booster()
            booster.load_model(model_path)
            if booster.num_features() != 96:
                raise DeploymentRefitError(f"h{horizon} persisted booster feature count mismatch")
            if booster.feature_names is not None and tuple(booster.feature_names) != tuple(
                feature_names
            ):
                raise DeploymentRefitError(f"h{horizon} persisted booster feature order mismatch")
            probe = train.tail(25)[feature_names]
            first = model.predict(probe)
            second = booster.predict(xgb.DMatrix(probe, feature_names=feature_names))
            maximum_difference = float(abs(first - second).max())
            if maximum_difference > 1e-12:
                raise DeploymentRefitError(f"h{horizon} persisted inference is not deterministic")
            horizon_rows.append(
                {
                    "horizon_hours": horizon,
                    "model_identifier": f"{DEPLOYMENT_IDENTITY}|h{horizon}",
                    "model_path": filename,
                    "model_sha256": sha256_file(model_path),
                    "feature_count": 96,
                    "feature_hash": FEATURE_HASH,
                    "training_rows": int(len(train)),
                    "training_rows_by_region": {
                        region: int((train["region"] == region).sum()) for region in REGIONS
                    },
                    "issue_time_start_sgt": train["issue_time_sgt"].min().isoformat(),
                    "issue_time_end_sgt": train["issue_time_sgt"].max().isoformat(),
                    "target_time_start_sgt": train["target_time_sgt"].min().isoformat(),
                    "target_time_end_sgt": train["target_time_sgt"].max().isoformat(),
                    "row_key_target_sha256": _row_target_hash(train),
                    "fit_seconds": float(fit_seconds),
                    "persisted_prediction_max_abs_difference": maximum_difference,
                    "deterministic_persisted_inference": True,
                }
            )

        feature_contract = {
            "schema_version": "fg0_feature_contract_v1",
            "feature_group": "FG0_PM25",
            "feature_count": 96,
            "ordered_feature_sha256": FEATURE_HASH,
            "ordered_feature_names": feature_names,
            "information_scenario": "B",
            "latest_input_at_issue_time": "y(t-1)",
            "reference_spec_path": config["feature_contract"]["reference_spec_path"],
            "reference_spec_sha256": config["feature_contract"]["reference_spec_sha256"],
            "phase3_config_path": config["feature_contract"]["phase3_config_path"],
            "phase3_config_sha256": config["feature_contract"]["phase3_config_sha256"],
        }
        population_metadata = {
            "schema_version": "phase7c_training_population_v1",
            "deployment_model_identity": DEPLOYMENT_IDENTITY,
            "source_path": population["source_path"],
            "source_grid_rows": int(len(wide)),
            "source_time_start_sgt": wide["timestamp_sgt"].min().isoformat(),
            "source_time_end_sgt": wide["timestamp_sgt"].max().isoformat(),
            "issue_time_start_sgt": population["issue_time_start_sgt"],
            "last_observed_target_time_sgt": population["last_observed_target_time_sgt"],
            "former_final_holdout_observations_included": True,
            "scientific_evaluation_completed_before_refit": True,
            "future_or_unobserved_data_included": False,
            "missing_target_rule": population["missing_target_rule"],
            "horizons": horizon_rows,
        }
        _atomic_json(staging / output["feature_contract_filename"], feature_contract)
        _atomic_json(staging / output["training_population_filename"], population_metadata)

        release_after = _release_snapshot(root, config)
        if release_after != validated["release_snapshot"]:
            raise DeploymentRefitError("Protected scientific release changed during refit")
        completed_at = _timestamp_sgt()
        manifest = {
            "schema_version": "phase7c_fg0_deployment_model_pack_v1",
            "manifest_version": DEPLOYMENT_IDENTITY,
            "purpose": config["purpose"],
            "operational_role": "DEPLOYMENT_REFIT_NOT_SCIENTIFIC_EVALUATION_MODEL",
            "scientific_model_identity": SCIENTIFIC_IDENTITY,
            "scientific_evaluation_completed_before_refit": True,
            "same_model_artifacts_as_scientific_release": False,
            "deployment_refit_performed": True,
            "former_final_holdout_observations_in_training": True,
            "final_scientific_release_modified": False,
            "feature_group": "FG0_PM25",
            "feature_count": 96,
            "feature_hash": FEATURE_HASH,
            "ordered_feature_names": feature_names,
            "information_scenario": "B",
            "parameter_set_id": "xgb_p03_deeper_regularized",
            "random_seed": 20260713,
            "fit_count": 3,
            "hyperparameter_search_count": 0,
            "early_stopping_used": False,
            "weather_models_fit": 0,
            "neural_models_fit": 0,
            "regions": list(REGIONS),
            "horizons_hours": list(EXPECTED_HORIZONS),
            "horizons": horizon_rows,
            "feature_contract_path": output["feature_contract_filename"],
            "feature_contract_sha256": sha256_file(
                staging / output["feature_contract_filename"]
            ),
            "training_population_path": output["training_population_filename"],
            "training_population_sha256": sha256_file(
                staging / output["training_population_filename"]
            ),
            "configuration_path": str(config_path.relative_to(root)).replace("\\", "/"),
            "configuration_sha256": sha256_file(config_path),
            "protected_scientific_release": release_after,
            "environment": {
                "python": sys.version,
                "platform": platform.platform(),
                "machine": platform.machine(),
                "packages": _package_versions(),
                "git_commit": _git_commit(root),
            },
            "training_started_at_sgt": started_at,
            "training_completed_at_sgt": completed_at,
            "training_elapsed_seconds": float(time.perf_counter() - started_clock),
            "immutable_no_overwrite": True,
        }
        _atomic_json(staging / output["manifest_filename"], manifest)
        pack_directory.parent.mkdir(parents=True, exist_ok=True)
        os.replace(staging, pack_directory)
        published_manifest = load_json_config(pack_directory / output["manifest_filename"])
        machine_manifest = {
            **published_manifest,
            "model_pack_path": str(pack_directory.relative_to(root)).replace("\\", "/"),
            "model_pack_manifest_sha256": sha256_file(
                pack_directory / output["manifest_filename"]
            ),
            "runtime_identity": DEPLOYMENT_IDENTITY,
            "scientific_boundary_status": "PASS",
        }
        _atomic_json(machine_manifest_path, machine_manifest)
        return pack_directory
    except Exception:
        if staging.exists():
            shutil.rmtree(staging)
        raise

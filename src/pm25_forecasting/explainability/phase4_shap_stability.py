"""Fold-wise TreeSHAP computation and stability helpers for Phase 4."""

from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import shap
from scipy.stats import spearmanr

from pm25_forecasting.evaluation.metrics import mae, rmse
from pm25_forecasting.evaluation.phase3b2_weather_comparison import (
    CheckpointKey,
    CheckpointStore,
    canonical_json_hash,
    combination_input_hash,
    feature_groups_from_frozen_spec,
    sha256_file,
    stable_frame_hash,
    validate_frozen_controls,
)
from pm25_forecasting.features.weather_features import canonical_feature_list_hash
from pm25_forecasting.models.xgboost_validation import build_xgboost_model

FG0 = "FG0_PM25"
FG_WIND = "FG_WIND"
PRIMARY_FAMILIES = (
    "region_identity",
    "own_region_pm25_lags",
    "cross_region_pm25_lags",
    "shifted_rolling_pm25",
    "cyclical_calendar",
    "wind_speed_measurement",
    "wind_direction_measurement",
    "wind_availability_controls",
)
WIND_SPEED_VALUE = "weather_wind_speed_latest_completed_hour_knots"
WIND_DIRECTION_VALUES = (
    "weather_wind_direction_latest_completed_hour_sin",
    "weather_wind_direction_latest_completed_hour_cos",
    "weather_wind_direction_latest_completed_hour_resultant_magnitude",
)
KEY_COLUMNS = ("issue_time_sgt", "target_time_sgt", "region", "horizon_hours")


def validate_phase4_preflight(root: Path, config: dict[str, Any]) -> dict[str, Any]:
    """Fail closed if any frozen Phase 3.3B invariant has changed."""
    inputs = config["inputs"]
    checks: dict[str, Any] = {}
    hash_pairs = (
        ("phase3b2_config", "phase3b2_config_sha256"),
        ("phase3b2_input_manifest", "phase3b2_input_manifest_sha256"),
        ("phase3b2_model_manifest", "phase3b2_model_manifest_sha256"),
        ("phase3b2_fold_metrics", "phase3b2_fold_metrics_sha256"),
        ("phase3b2_mapping_sensitivity", "phase3b2_mapping_sensitivity_sha256"),
        ("phase3b2a_model_manifest", "phase3b2a_model_manifest_sha256"),
        ("phase3b2a_feature_inventory", "phase3b2a_feature_inventory_sha256"),
        ("raw_pm25_path", "raw_pm25_sha256"),
    )
    for path_key, hash_key in hash_pairs:
        actual = sha256_file(root / inputs[path_key])
        checks[f"{path_key}_sha256"] = actual
        checks[f"{path_key}_sha256_pass"] = actual == inputs[hash_key]

    phase3b2_config = json.loads((root / inputs["phase3b2_config"]).read_text(encoding="utf-8"))
    frozen = validate_frozen_controls(root, phase3b2_config)
    groups = feature_groups_from_frozen_spec(root, phase3b2_config, frozen["fg0_feature_names"])
    checks["fg0_count_pass"] = len(groups[FG0]) == config["frozen_model"]["fg0_feature_count"]
    checks["fg0_hash"] = canonical_feature_list_hash(groups[FG0])
    checks["fg0_hash_pass"] = (
        checks["fg0_hash"] == config["frozen_model"]["fg0_ordered_feature_hash"]
    )
    checks["fg_wind_count_pass"] = len(groups[FG_WIND]) == config["frozen_model"]["feature_count"]
    checks["fg_wind_hash"] = canonical_feature_list_hash(groups[FG_WIND])
    checks["fg_wind_hash_pass"] = (
        checks["fg_wind_hash"] == config["frozen_model"]["ordered_feature_hash"]
    )

    model_manifest = json.loads(
        (root / inputs["phase3b2_model_manifest"]).read_text(encoding="utf-8")
    )
    selected = [
        row for row in model_manifest["selected_parameters"] if row["feature_group"] == FG_WIND
    ]
    checks["exactly_18_primary_models_pass"] = len(selected) == 18
    checks["fixed_p03_all_models_pass"] = all(
        row["selected_parameter_set_id"] == config["frozen_model"]["parameter_set_id"]
        for row in selected
    )
    expected_pairs = {
        (int(horizon), fold)
        for horizon in config["scope"]["horizons_hours"]
        for fold in config["scope"]["outer_folds"]
    }
    checks["model_pairs_complete_pass"] = {
        (int(row["horizon_hours"]), str(row["outer_fold"])) for row in selected
    } == expected_pairs
    checks["scenario_b_pass"] = config["scope"]["scenario"] == "B" and frozen["scenario_b_pass"]
    checks["latency_t_minus_2_pass"] = (
        config["scope"]["weather_timing_rule"] == "LATENCY_T_MINUS_2"
        and frozen["weather_timing_pass"]
    )
    checks["six_fold_scope_pass"] = config["scope"]["outer_folds"] == [
        f"validation_fold_{index:02d}" for index in range(1, 7)
    ]
    checks["development_period_pass"] = (
        config["scope"]["common_period_start"] == phase3b2_config["scope"]["common_period_start"]
        and config["scope"]["common_period_end"] == phase3b2_config["scope"]["common_period_end"]
    )
    checks["holdout_sealed_pass"] = (
        not config["scope"]["final_holdout_access_allowed"]
        and not model_manifest["final_holdout_loaded"]
        and not model_manifest["final_holdout_evaluated"]
    )
    checks["phase3b2_reproducible_pass"] = model_manifest["reproducibility"]["all_within_tolerance"]
    checks["checkpoint_database_present_pass"] = (
        root / inputs["phase3b2_checkpoint_database"]
    ).is_file()
    checks["shap_version_pass"] = shap.__version__ == config["shap"]["package_version"]

    phase3b2a = json.loads((root / inputs["phase3b2a_model_manifest"]).read_text(encoding="utf-8"))
    relationship = phase3b2a["feature_relationship_audit"]
    checks["phase3b2a_relationship_pass"] = relationship["status"] == "PASS"
    checks["phase3b2a_wind_hash_pass"] = (
        relationship["wind_ordered_feature_hash"] == config["frozen_model"]["ordered_feature_hash"]
    )
    checks["wind_measurement_count_pass"] = len(relationship["wind_measurement_columns"]) == 4
    checks["wind_control_count_pass"] = len(relationship["approved_control_columns"]) == 14
    checks["rainfall_absent_pass"] = not any(
        "rain" in feature.lower() for feature in groups[FG_WIND]
    )

    failed = sorted(
        name for name, value in checks.items() if name.endswith("_pass") and not bool(value)
    )
    checks["status"] = "PASS" if not failed else "FAIL"
    checks["failed_checks"] = failed
    checks["fg0_feature_names"] = groups[FG0]
    checks["fg_wind_feature_names"] = groups[FG_WIND]
    checks["wind_measurement_columns"] = relationship["wind_measurement_columns"]
    checks["wind_control_columns"] = relationship["approved_control_columns"]
    if failed:
        raise ValueError(f"Phase 4 frozen preflight failed: {failed}")
    return checks


def classify_feature_families(
    feature_names: list[str],
    wind_measurements: list[str],
    wind_controls: list[str],
) -> pd.DataFrame:
    """Partition all FG_WIND predictors into eight exclusive families."""
    wind_measurement_set = set(wind_measurements)
    wind_control_set = set(wind_controls)
    rows = []
    for position, feature in enumerate(feature_names, start=1):
        if feature.startswith("region_"):
            family = "region_identity"
        elif feature.startswith("own_pm25_lag_"):
            family = "own_region_pm25_lags"
        elif feature.startswith("cross_"):
            family = "cross_region_pm25_lags"
        elif feature.startswith("own_pm25_roll_"):
            family = "shifted_rolling_pm25"
        elif feature.startswith("calendar_"):
            family = "cyclical_calendar"
        elif feature == WIND_SPEED_VALUE:
            family = "wind_speed_measurement"
        elif feature in set(WIND_DIRECTION_VALUES):
            family = "wind_direction_measurement"
        elif feature in wind_control_set:
            family = "wind_availability_controls"
        else:
            raise ValueError(f"Unclassified FG_WIND feature: {feature}")
        rows.append(
            {
                "feature_position": position,
                "feature_name": feature,
                "feature_family": family,
                "is_wind_measurement": feature in wind_measurement_set,
                "is_wind_control": feature in wind_control_set,
            }
        )
    inventory = pd.DataFrame(rows)
    if len(inventory) != 114 or inventory["feature_name"].nunique() != 114:
        raise ValueError("Feature-family inventory is not exactly 114 unique features")
    if set(inventory["feature_family"]) != set(PRIMARY_FAMILIES):
        raise ValueError("Feature-family inventory does not contain exactly eight families")
    if set(inventory.loc[inventory["is_wind_measurement"], "feature_name"]) != set(
        wind_measurements
    ):
        raise ValueError("Wind measurement family differs from Phase 3.3B-2A")
    if set(inventory.loc[inventory["is_wind_control"], "feature_name"]) != set(wind_controls):
        raise ValueError("Wind control family differs from Phase 3.3B-2A")
    return inventory


def availability_strata(frame: pd.DataFrame) -> pd.Series:
    """Classify each row into one exhaustive wind-availability stratum."""
    speed = frame[WIND_SPEED_VALUE].notna()
    direction = frame[WIND_DIRECTION_VALUES[0]].notna()
    result = np.select(
        [speed & direction, speed & ~direction, ~speed & direction],
        ["A", "B", "C"],
        default="D",
    )
    series = pd.Series(result, index=frame.index, dtype="string")
    if series.isna().any() or len(series) != len(frame):
        raise ValueError("Wind availability strata are not exhaustive")
    return series


def _distribution(prefix: str, values: pd.Series) -> dict[str, Any]:
    numeric = pd.to_numeric(values, errors="coerce")
    return {
        f"{prefix}_mean": float(numeric.mean()),
        f"{prefix}_minimum": float(numeric.min()),
        f"{prefix}_q25": float(numeric.quantile(0.25)),
        f"{prefix}_median": float(numeric.median()),
        f"{prefix}_q75": float(numeric.quantile(0.75)),
        f"{prefix}_maximum": float(numeric.max()),
    }


def coverage_audit_rows(
    validation: pd.DataFrame, horizon: int, fold: str, regions: list[str]
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return complete variable coverage and four-stratum count rows."""
    coverage_rows: list[dict[str, Any]] = []
    stratum_rows: list[dict[str, Any]] = []
    classified = validation.copy()
    classified["wind_availability_stratum"] = availability_strata(classified)
    variables = {
        "wind_speed": WIND_SPEED_VALUE,
        "wind_direction": WIND_DIRECTION_VALUES[0],
    }
    for region in regions:
        region_frame = classified[classified["region"] == region]
        if region_frame.empty:
            raise ValueError(f"No validation coverage rows for {region}")
        for variable, value_column in variables.items():
            prefix = f"weather_{variable}"
            usable = region_frame[value_column].notna()
            coverage_rows.append(
                {
                    "horizon_hours": horizon,
                    "fold": fold,
                    "region": region,
                    "variable": variable,
                    "total_validation_rows": len(region_frame),
                    "usable_measurement_rows": int(usable.sum()),
                    "missing_measurement_rows": int((~usable).sum()),
                    "usable_percentage": 100.0 * float(usable.mean()),
                    **_distribution(
                        "native_reading_count",
                        region_frame[f"{prefix}_native_valid_reading_count"],
                    ),
                    **_distribution(
                        "valid_station_count",
                        region_frame[f"{prefix}_valid_station_count"],
                    ),
                    "insufficient_station_rows": int(
                        region_frame[f"{prefix}_insufficient_station_count_flag"].astype(bool).sum()
                    ),
                    "invalid_value_rows": int(
                        region_frame[f"{prefix}_invalid_value_flag"].astype(bool).sum()
                    ),
                    "update_time_failure_rows": int(
                        region_frame[f"{prefix}_update_time_failure_flag"].astype(bool).sum()
                    ),
                    "duplicate_conflict_rows": int(
                        region_frame[f"{prefix}_duplicate_conflict_flag"].astype(bool).sum()
                    ),
                }
            )
        for stratum in ("A", "B", "C", "D"):
            count = int((region_frame["wind_availability_stratum"] == stratum).sum())
            stratum_rows.append(
                {
                    "horizon_hours": horizon,
                    "fold": fold,
                    "region": region,
                    "wind_availability_stratum": stratum,
                    "row_count": count,
                    "percentage": 100.0 * count / len(region_frame),
                    "all_rows_covered": True,
                    "strata_mutually_exclusive": True,
                    "weather_missingness_dropped_rows": False,
                }
            )
        if sum(row["row_count"] for row in stratum_rows[-4:]) != len(region_frame):
            raise ValueError("Wind availability strata do not cover every validation row")
    return coverage_rows, stratum_rows


def recorded_checkpoint(
    store: CheckpointStore,
    group: str,
    horizon: int,
    fold: str,
    stage: str,
    parameters: dict[str, Any],
    split: dict[str, Any],
    matrix_checksum: str,
    mapping_scenario: str = "primary",
) -> dict[str, Any]:
    """Load a validated Phase 3.3B-2 prediction checkpoint without fitting."""
    key = CheckpointKey(
        "primary",
        stage,
        group,
        horizon,
        fold,
        str(parameters["parameter_set_id"]),
        mapping_scenario,
    )
    input_hash = combination_input_hash(matrix_checksum, split, stage, parameters, mapping_scenario)
    result = store.load(key, input_hash)
    if result is None:
        raise ValueError(f"Validated Phase 3.3B-2 checkpoint unavailable: {key}")
    return result


def model_input_signature(
    validation: pd.DataFrame,
    features: list[str],
    split: dict[str, Any],
    parameters: dict[str, Any],
    shap_config: dict[str, Any],
    mapping_scenario: str,
) -> str:
    """Bind an explanation checkpoint to rows, features, split, and settings."""
    return canonical_json_hash(
        {
            "validation_matrix_hash": stable_frame_hash(validation, [*KEY_COLUMNS, *features]),
            "target_hash": stable_frame_hash(validation, [*KEY_COLUMNS, "target_pm25_ugm3"]),
            "ordered_feature_hash": canonical_feature_list_hash(features),
            "split": split,
            "parameters": parameters,
            "shap": shap_config,
            "mapping_scenario": mapping_scenario,
        }
    )


def _checkpoint_metadata(path: Path) -> dict[str, Any]:
    with np.load(path, allow_pickle=False) as archive:
        return json.loads(str(archive["metadata_json"].item()))


def load_shap_checkpoint(path: Path, input_signature: str) -> dict[str, Any] | None:
    """Load and validate one compressed Phase 4 explanation checkpoint."""
    if not path.exists():
        return None
    with np.load(path, allow_pickle=False) as archive:
        metadata = json.loads(str(archive["metadata_json"].item()))
        if metadata["input_signature"] != input_signature:
            raise ValueError(f"SHAP checkpoint input changed: {path}")
        values = archive["shap_values"]
        base_values = archive["base_values"]
        predictions = archive["predictions"]
        booster = archive["booster_bytes"]
    if hashlib.sha256(values.tobytes()).hexdigest() != metadata["shap_matrix_sha256"]:
        raise ValueError(f"SHAP matrix hash failed: {path}")
    if hashlib.sha256(predictions.tobytes()).hexdigest() != metadata["prediction_array_sha256"]:
        raise ValueError(f"Prediction array hash failed: {path}")
    return {
        "shap_values": values,
        "base_values": base_values,
        "predictions": predictions,
        "booster_bytes": booster,
        "metadata": metadata,
        "checkpoint_reused": True,
    }


def save_shap_checkpoint(
    path: Path,
    shap_values: np.ndarray,
    base_values: np.ndarray,
    predictions: np.ndarray,
    booster_bytes: bytes,
    metadata: dict[str, Any],
) -> dict[str, Any]:
    """Atomically save one compressed model/SHAP checkpoint."""
    path.parent.mkdir(parents=True, exist_ok=True)
    shap_values = np.asarray(shap_values, dtype=np.float32)
    base_values = np.asarray(base_values, dtype=np.float32)
    predictions = np.asarray(predictions, dtype=np.float64)
    metadata = {
        **metadata,
        "shap_matrix_sha256": hashlib.sha256(shap_values.tobytes()).hexdigest(),
        "prediction_array_sha256": hashlib.sha256(predictions.tobytes()).hexdigest(),
        "completion_status": "complete",
    }
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("wb") as handle:
        np.savez_compressed(
            handle,
            shap_values=shap_values,
            base_values=base_values,
            predictions=predictions,
            booster_bytes=np.frombuffer(booster_bytes, dtype=np.uint8),
            metadata_json=np.array(json.dumps(metadata, sort_keys=True)),
        )
    os.replace(temporary, path)
    return {
        "shap_values": shap_values,
        "base_values": base_values,
        "predictions": predictions,
        "booster_bytes": np.frombuffer(booster_bytes, dtype=np.uint8),
        "metadata": metadata,
        "checkpoint_reused": False,
    }


def fit_and_explain(
    checkpoint_path: Path,
    training: pd.DataFrame,
    validation: pd.DataFrame,
    features: list[str],
    split: dict[str, Any],
    parameters: dict[str, Any],
    model_config: dict[str, Any],
    shap_config: dict[str, Any],
    recorded_predictions: pd.DataFrame,
    mapping_scenario: str,
) -> dict[str, Any]:
    """Refit a frozen model, reproduce predictions, and explain every validation row."""
    signature = model_input_signature(
        validation, features, split, parameters, shap_config, mapping_scenario
    )
    cached = load_shap_checkpoint(checkpoint_path, signature)
    if cached is not None:
        return cached

    x_train = training[features].to_numpy(dtype=np.float32, copy=True)
    x_validation = validation[features].to_numpy(dtype=np.float32, copy=True)
    model = build_xgboost_model(
        parameters,
        int(model_config["random_seed"]),
        int(model_config["n_jobs"]),
        str(model_config["tree_method"]),
    )
    fit_started = time.perf_counter()
    model.fit(x_train, training["target_pm25_ugm3"].to_numpy(dtype=np.float32))
    fit_seconds = time.perf_counter() - fit_started
    predictions = model.predict(x_validation).astype(np.float64)

    keys = ["issue_time_sgt", "target_time_sgt", "region", "target_pm25_ugm3"]
    if (
        not validation[keys]
        .reset_index(drop=True)
        .equals(recorded_predictions[keys].reset_index(drop=True))
    ):
        raise ValueError("Refitted model validation rows or targets differ from Phase 3.3B-2")
    recorded = recorded_predictions["prediction"].to_numpy(dtype=np.float64)
    prediction_difference = np.abs(predictions - recorded)
    prediction_tolerance = float(model_config["prediction_tolerance"])
    if float(prediction_difference.max()) > prediction_tolerance:
        raise ValueError("Refitted model predictions do not reproduce Phase 3.3B-2")

    explainer = shap.TreeExplainer(
        model,
        feature_perturbation=str(shap_config["feature_perturbation"]),
        model_output=str(shap_config["model_output"]),
        feature_names=features,
    )
    shap_started = time.perf_counter()
    explanation = explainer(x_validation, check_additivity=False)
    shap_seconds = time.perf_counter() - shap_started
    shap_values = np.asarray(explanation.values, dtype=np.float32)
    base_values = np.asarray(explanation.base_values, dtype=np.float32)
    if shap_values.shape != (len(validation), len(features)):
        raise ValueError("Unexpected TreeSHAP output shape")
    additivity_error = np.abs(
        base_values.astype(np.float64) + shap_values.astype(np.float64).sum(axis=1) - predictions
    )
    tolerance = float(shap_config["additivity_absolute_tolerance"])
    failures = int((additivity_error > tolerance).sum())
    if failures:
        raise ValueError(
            f"TreeSHAP additivity failed for {failures} rows; max={additivity_error.max()}"
        )
    booster_bytes = bytes(model.get_booster().save_raw(raw_format="ubj"))
    metadata = {
        "schema_version": "phase4_shap_checkpoint_v1",
        "input_signature": signature,
        "mapping_scenario": mapping_scenario,
        "feature_count": len(features),
        "ordered_feature_hash": canonical_feature_list_hash(features),
        "training_rows": len(training),
        "validation_rows": len(validation),
        "validation_row_hash": stable_frame_hash(validation, list(KEY_COLUMNS)),
        "target_hash": stable_frame_hash(validation, [*KEY_COLUMNS, "target_pm25_ugm3"]),
        "maximum_prediction_difference": float(prediction_difference.max()),
        "mean_prediction_difference": float(prediction_difference.mean()),
        "prediction_tolerance": prediction_tolerance,
        "maximum_additivity_error": float(additivity_error.max()),
        "mean_additivity_error": float(additivity_error.mean()),
        "additivity_failure_count": failures,
        "additivity_tolerance": tolerance,
        "fit_seconds": fit_seconds,
        "shap_seconds": shap_seconds,
        "explainer_type": "shap.TreeExplainer",
        "feature_perturbation": shap_config["feature_perturbation"],
        "model_output": shap_config["model_output"],
        "input_dtype": str(x_validation.dtype),
        "shap_output_dtype": str(shap_values.dtype),
        "booster_sha256": hashlib.sha256(booster_bytes).hexdigest(),
    }
    return save_shap_checkpoint(
        checkpoint_path,
        shap_values,
        base_values,
        predictions,
        booster_bytes,
        metadata,
    )


def feature_importance_rows(
    shap_values: np.ndarray,
    features: list[str],
    family_by_feature: dict[str, str],
    horizon: int,
    fold: str,
) -> list[dict[str, Any]]:
    """Calculate fold-level feature importance and signed distributions."""
    mean_abs = np.mean(np.abs(shap_values), axis=0, dtype=np.float64)
    total = float(mean_abs.sum())
    ranks = pd.Series(-mean_abs).rank(method="min").astype(int).to_numpy()
    rows = []
    for index, feature in enumerate(features):
        values = shap_values[:, index].astype(np.float64)
        rows.append(
            {
                "row_type": "fold",
                "horizon_hours": horizon,
                "fold": fold,
                "feature_name": feature,
                "feature_family": family_by_feature[feature],
                "mean_absolute_shap": float(mean_abs[index]),
                "normalized_mean_absolute_shap": float(mean_abs[index] / total),
                "feature_rank": int(ranks[index]),
                "signed_mean": float(values.mean()),
                "signed_median": float(np.median(values)),
                "signed_std": float(values.std()),
                "signed_q25": float(np.quantile(values, 0.25)),
                "signed_q75": float(np.quantile(values, 0.75)),
                "signed_minimum": float(values.min()),
                "signed_maximum": float(values.max()),
            }
        )
    return rows


def family_arrays(
    shap_values: np.ndarray,
    features: list[str],
    family_by_feature: dict[str, str],
) -> dict[str, dict[str, np.ndarray]]:
    """Return per-row attribution mass and signed net contribution by family."""
    result: dict[str, dict[str, np.ndarray]] = {}
    for family in PRIMARY_FAMILIES:
        indices = [
            index for index, feature in enumerate(features) if family_by_feature[feature] == family
        ]
        family_values = shap_values[:, indices].astype(np.float64)
        result[family] = {
            "mass": np.abs(family_values).sum(axis=1),
            "net": family_values.sum(axis=1),
        }
    return result


def family_importance_rows(
    arrays: dict[str, dict[str, np.ndarray]], horizon: int, fold: str
) -> list[dict[str, Any]]:
    """Calculate fold-level family attribution summaries."""
    means = {family: float(values["mass"].mean()) for family, values in arrays.items()}
    total = sum(means.values())
    ranks = {
        family: rank
        for rank, family in enumerate(sorted(means, key=lambda name: (-means[name], name)), start=1)
    }
    rows = []
    for family, values in arrays.items():
        mass = values["mass"]
        net = values["net"]
        rows.append(
            {
                "row_type": "fold",
                "horizon_hours": horizon,
                "fold": fold,
                "feature_family": family,
                "mean_attribution_mass": float(mass.mean()),
                "mean_absolute_net_contribution": float(np.abs(net).mean()),
                "normalized_family_share": float(means[family] / total),
                "family_rank": ranks[family],
                "signed_mean": float(net.mean()),
                "signed_median": float(np.median(net)),
                "signed_std": float(net.std()),
                "signed_q25": float(np.quantile(net, 0.25)),
                "signed_q75": float(np.quantile(net, 0.75)),
                "signed_minimum": float(net.min()),
                "signed_maximum": float(net.max()),
            }
        )
    return rows


def aggregate_fold_importance(
    fold_rows: pd.DataFrame, identity_column: str, value_columns: list[str]
) -> pd.DataFrame:
    """Append per-horizon six-fold distribution summaries."""
    summaries = []
    for (horizon, identity), frame in fold_rows.groupby(
        ["horizon_hours", identity_column], sort=True
    ):
        row: dict[str, Any] = {
            "row_type": "horizon_summary",
            "horizon_hours": horizon,
            "fold": "ALL",
            identity_column: identity,
            "fold_count": frame["fold"].nunique(),
        }
        if "feature_family" in frame.columns and identity_column == "feature_name":
            row["feature_family"] = frame["feature_family"].iloc[0]
        for column in value_columns:
            values = frame[column].astype(float)
            row[f"{column}_mean"] = float(values.mean())
            row[f"{column}_median"] = float(values.median())
            row[f"{column}_std"] = float(values.std(ddof=0))
            row[f"{column}_iqr"] = float(values.quantile(0.75) - values.quantile(0.25))
            row[f"{column}_minimum"] = float(values.min())
            row[f"{column}_maximum"] = float(values.max())
        summaries.append(row)
    return pd.concat([fold_rows, pd.DataFrame(summaries)], ignore_index=True, sort=False)


def rank_stability_rows(
    fold_importance: pd.DataFrame,
    identity_column: str,
    rank_column: str,
    normalized_column: str,
    top_values: tuple[int, ...],
) -> list[dict[str, Any]]:
    """Calculate pairwise within-horizon and cross-horizon rank stability."""
    rows: list[dict[str, Any]] = []
    fold_only = fold_importance[fold_importance["row_type"] == "fold"]
    for horizon, horizon_frame in fold_only.groupby("horizon_hours", sort=True):
        folds = sorted(horizon_frame["fold"].unique())
        for first_index, first in enumerate(folds):
            for second in folds[first_index + 1 :]:
                left = horizon_frame[horizon_frame["fold"] == first].set_index(identity_column)
                right = horizon_frame[horizon_frame["fold"] == second].set_index(identity_column)
                identities = sorted(set(left.index) & set(right.index))
                correlation = float(
                    spearmanr(
                        left.loc[identities, rank_column], right.loc[identities, rank_column]
                    ).statistic
                )
                row: dict[str, Any] = {
                    "row_type": "pairwise_fold",
                    "horizon_hours": horizon,
                    "first": first,
                    "second": second,
                    "spearman_rank_correlation": correlation,
                }
                for top_k in top_values:
                    first_top = set(left.nsmallest(top_k, rank_column).index)
                    second_top = set(right.nsmallest(top_k, rank_column).index)
                    intersection = len(first_top & second_top)
                    union = len(first_top | second_top)
                    row[f"top_{top_k}_overlap"] = intersection
                    row[f"top_{top_k}_jaccard"] = intersection / union
                rows.append(row)
        for identity, frame in horizon_frame.groupby(identity_column, sort=True):
            normalized = frame[normalized_column].astype(float)
            normalized_sum = float(normalized.sum())
            rows.append(
                {
                    "row_type": "identity_summary",
                    "horizon_hours": horizon,
                    "first": identity,
                    "second": "ALL_FOLDS",
                    "rank_minimum": int(frame[rank_column].min()),
                    "rank_maximum": int(frame[rank_column].max()),
                    "rank_range": int(frame[rank_column].max() - frame[rank_column].min()),
                    "normalized_importance_mean": float(normalized.mean()),
                    "normalized_importance_std": float(normalized.std(ddof=0)),
                    "normalized_importance_range": float(normalized.max() - normalized.min()),
                    "single_fold_dominance_fraction": (
                        float(normalized.max() / normalized_sum) if normalized_sum > 0.0 else 0.0
                    ),
                }
            )

    horizon_means = (
        fold_only.groupby(["horizon_hours", identity_column], sort=True)[normalized_column]
        .mean()
        .reset_index()
    )
    horizons = sorted(horizon_means["horizon_hours"].unique())
    for first_index, first in enumerate(horizons):
        for second in horizons[first_index + 1 :]:
            left = horizon_means[horizon_means["horizon_hours"] == first].set_index(identity_column)
            right = horizon_means[horizon_means["horizon_hours"] == second].set_index(
                identity_column
            )
            identities = sorted(set(left.index) & set(right.index))
            first_ranks = left.loc[identities, normalized_column].rank(
                ascending=False, method="min"
            )
            second_ranks = right.loc[identities, normalized_column].rank(
                ascending=False, method="min"
            )
            rows.append(
                {
                    "row_type": "pairwise_horizon",
                    "horizon_hours": "ALL",
                    "first": f"{first}h",
                    "second": f"{second}h",
                    "spearman_rank_correlation": float(
                        spearmanr(first_ranks, second_ranks).statistic
                    ),
                }
            )
    return rows


def regression_metrics(target: pd.Series, prediction: np.ndarray) -> tuple[float, float]:
    """Calculate MAE and RMSE for a non-empty paired subset."""
    if len(target) == 0:
        return float("nan"), float("nan")
    return mae(target, prediction), rmse(target, prediction)


def wind_speed_bin_labels(edges: list[float]) -> list[str]:
    """Return deterministic half-open labels for configured wind-speed bins."""
    return [f"[{edges[index]:g},{edges[index + 1]:g})" for index in range(len(edges) - 1)]


def direction_sector(angle_degrees: np.ndarray) -> np.ndarray:
    """Assign standard eight-point circular direction sectors."""
    labels = np.array(["N", "NE", "E", "SE", "S", "SW", "W", "NW"])
    indices = np.floor(((angle_degrees + 22.5) % 360.0) / 45.0).astype(int)
    return labels[indices]


def phase4_verdict(
    additivity: pd.DataFrame,
    reproduction: pd.DataFrame,
    family_stability: pd.DataFrame,
    family_importance: pd.DataFrame,
    wind_attribution: pd.DataFrame,
    central_sensitivity: pd.DataFrame,
    reproducibility_pass: bool,
    config: dict[str, Any],
) -> dict[str, Any]:
    """Apply the frozen technical and scientific Phase 4 verdict rules."""
    technical = bool(
        (additivity["failure_count"] == 0).all()
        and additivity["pass"].all()
        and reproduction["prediction_reproduction_pass"].all()
        and reproducibility_pass
    )
    pairwise = family_stability[family_stability["row_type"] == "pairwise_fold"]
    median_by_horizon = pairwise.groupby("horizon_hours")["spearman_rank_correlation"].median()
    family_stable = bool(
        (
            median_by_horizon >= float(config["stability"]["family_stable_median_spearman_minimum"])
        ).all()
    )
    family_summaries = family_stability[family_stability["row_type"] == "identity_summary"]
    material_family_summaries = family_summaries[
        family_summaries["normalized_importance_mean"]
        >= float(config["stability"]["material_family_share_minimum"])
    ]
    no_single_fold_driver = bool(
        (
            material_family_summaries["single_fold_dominance_fraction"]
            <= float(config["stability"]["single_fold_dominance_fraction"])
        ).all()
    )
    observed = wind_attribution[wind_attribution["availability_condition"] == "observed_both"]
    observed_wind_mass = float(
        (
            observed["wind_speed_attribution_mass"] + observed["wind_direction_attribution_mass"]
        ).mean()
    )
    global_fold = family_importance[family_importance["row_type"] == "fold"]
    explained_model_count = len(global_fold[["horizon_hours", "fold"]].drop_duplicates())
    total_mass = float(global_fold["mean_attribution_mass"].sum() / explained_model_count)
    observed_share = observed_wind_mass / total_mass if total_mass else 0.0
    nontrivial_observed = observed_share >= float(
        config["stability"]["nontrivial_observed_wind_share_minimum"]
    )
    central_mapping_material = False
    if not central_sensitivity.empty:
        comparison = central_sensitivity.pivot_table(
            index=["horizon_hours", "fold"],
            columns="mapping_scenario",
            values="fg_wind_mae",
        )
        if {"primary", "exclude_high_uncertainty_stations"}.issubset(comparison.columns):
            central_mapping_material = bool(
                np.abs(
                    comparison["exclude_high_uncertainty_stations"] - comparison["primary"]
                ).mean()
                > float(config["stability"]["central_mapping_material_mae_threshold"])
            )
    if not technical:
        verdict = "REQUIRES PHASE 4 CORRECTION"
    elif (
        family_stable
        and no_single_fold_driver
        and nontrivial_observed
        and not central_mapping_material
    ):
        verdict = "SHAP EXPLANATIONS ARE STABLE WITH COVERAGE QUALIFICATIONS"
    elif nontrivial_observed:
        verdict = "SHAP EXPLANATIONS ARE PARTIALLY STABLE AND REGION-DEPENDENT"
    else:
        verdict = "SHAP EXPLANATIONS ARE UNSTABLE OR MISSINGNESS-DRIVEN"
    return {
        "verdict": verdict,
        "technical_validity_pass": technical,
        "all_18_additivity_pass": bool((additivity["failure_count"] == 0).all()),
        "all_18_prediction_reproduction_pass": bool(
            reproduction["prediction_reproduction_pass"].all()
        ),
        "family_stability_pass": family_stable,
        "median_family_spearman_by_horizon": {
            str(key): float(value) for key, value in median_by_horizon.items()
        },
        "no_single_fold_driver": no_single_fold_driver,
        "single_fold_driver_exclusions": family_summaries.loc[
            family_summaries["normalized_importance_mean"]
            < float(config["stability"]["material_family_share_minimum"]),
            ["horizon_hours", "first", "normalized_importance_mean"],
        ].to_dict(orient="records"),
        "observed_wind_attribution_share": observed_share,
        "nontrivial_observed_wind_attribution": nontrivial_observed,
        "central_mapping_material": central_mapping_material,
        "reproducibility_pass": reproducibility_pass,
    }


def checkpoint_file_metadata(path: Path) -> dict[str, Any]:
    """Return checkpoint metadata plus file integrity properties."""
    metadata = _checkpoint_metadata(path)
    return {
        **metadata,
        "path": path.as_posix(),
        "file_size_bytes": path.stat().st_size,
        "file_sha256": sha256_file(path),
    }

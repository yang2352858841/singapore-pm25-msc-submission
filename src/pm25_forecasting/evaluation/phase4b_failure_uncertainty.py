"""Leakage-safe failure and empirical residual-band analysis for Phase 4B."""

from __future__ import annotations

import hashlib
import json
import math
import os
import tempfile
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import kurtosis, skew

from pm25_forecasting.evaluation.phase3b2_weather_comparison import (
    CheckpointKey,
    CheckpointStore,
    combination_input_hash,
    sha256_file,
    split_training_validation,
    stable_frame_hash,
)
from pm25_forecasting.explainability.phase4_shap_stability import (
    FG0,
    FG_WIND,
    WIND_DIRECTION_VALUES,
    WIND_SPEED_VALUE,
    availability_strata,
    validate_phase4_preflight,
)
from pm25_forecasting.features.weather_features import canonical_feature_list_hash
from pm25_forecasting.models.xgboost_validation import build_xgboost_model

HORIZONS = (1, 3, 6)
FOLDS = tuple(f"validation_fold_{index:02d}" for index in range(1, 7))
REGIONS = ("north", "south", "east", "west", "central")
MODELS = ("persistence", "FG0_PM25", "FG_WIND")
NOMINAL_LEVELS = (0.8, 0.9, 0.95)
AUTOCORRELATION_LAGS = (1, 3, 6, 12, 24, 48, 168)
KEY_COLUMNS = ("issue_time_sgt", "target_time_sgt", "region", "horizon_hours", "fold")


def canonical_payload_hash(payload: Any) -> str:
    """Hash JSON-compatible content with stable separators."""
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def finite_sample_absolute_quantile(scores: np.ndarray, coverage: float) -> tuple[float, int]:
    """Return the prescribed finite-sample conformal-style order statistic."""
    values = np.asarray(scores, dtype=float)
    values = values[np.isfinite(values)]
    if not len(values):
        raise ValueError("Cannot calculate an empirical quantile from no finite scores")
    if not 0.0 < coverage < 1.0:
        raise ValueError("Coverage must lie strictly between zero and one")
    ordered = np.sort(values)
    k = min(len(ordered), math.ceil((len(ordered) + 1) * coverage))
    return float(ordered[k - 1]), int(k)


def nearest_rank_quantile(values: np.ndarray, probability: float) -> tuple[float, int]:
    """Return a deterministic nearest-rank empirical quantile."""
    array = np.asarray(values, dtype=float)
    array = array[np.isfinite(array)]
    if not len(array):
        raise ValueError("Cannot calculate an empirical quantile from no finite values")
    if not 0.0 <= probability <= 1.0:
        raise ValueError("Probability must be in [0, 1]")
    ordered = np.sort(array)
    k = max(1, min(len(ordered), math.ceil(len(ordered) * probability)))
    return float(ordered[k - 1]), int(k)


def interval_score(
    target: np.ndarray, lower: np.ndarray, upper: np.ndarray, coverage: float
) -> np.ndarray:
    """Calculate the central prediction-interval score row by row."""
    y = np.asarray(target, dtype=float)
    lo = np.asarray(lower, dtype=float)
    hi = np.asarray(upper, dtype=float)
    alpha = 1.0 - coverage
    score = hi - lo
    score = score + np.where(y < lo, (2.0 / alpha) * (lo - y), 0.0)
    score = score + np.where(y > hi, (2.0 / alpha) * (y - hi), 0.0)
    return score


def calibration_windows(
    split: dict[str, Any], tail_days: int, embargo_hours: int
) -> dict[str, pd.Timestamp]:
    """Create a 90-day tail and a six-issue-hour purged calibration fit window."""
    outer_start = pd.Timestamp(split["outer_training_start"])
    outer_end = pd.Timestamp(split["outer_training_end"])
    calibration_start = outer_end - pd.Timedelta(days=tail_days) + pd.Timedelta(hours=1)
    fit_end = calibration_start - pd.Timedelta(hours=embargo_hours + 1)
    validation_start = pd.Timestamp(split["outer_validation_start"])
    if not outer_start <= fit_end < calibration_start <= outer_end < validation_start:
        raise ValueError("Invalid calibration-tail chronology")
    return {
        "fit_start": outer_start,
        "fit_end": fit_end,
        "calibration_start": calibration_start,
        "calibration_end": outer_end,
        "outer_validation_start": validation_start,
    }


def assign_target_strata(target: pd.Series, thresholds: dict[str, float]) -> pd.Series:
    """Apply frozen outer-training concentration thresholds."""
    values = pd.to_numeric(target, errors="raise")
    labels = np.select(
        [
            values <= thresholds["q50"],
            values <= thresholds["q75"],
            values <= thresholds["q90"],
            values <= thresholds["q95"],
        ],
        ["LOW", "MODERATE", "ELEVATED", "HIGH"],
        default="EXTREME",
    )
    return pd.Series(labels, index=target.index, dtype="string")


def assign_ramp_strata(
    signed_change: pd.Series, thresholds: dict[str, float], stable_tolerance: float
) -> tuple[pd.Series, pd.Series]:
    """Apply frozen outer-training absolute-change thresholds and direction labels."""
    change = pd.to_numeric(signed_change, errors="raise")
    absolute = change.abs()
    magnitude = np.select(
        [absolute <= thresholds["q50"], absolute <= thresholds["q90"]],
        ["STABLE", "MODERATE_CHANGE"],
        default="RAPID_CHANGE",
    )
    direction = np.select(
        [change > stable_tolerance, change < -stable_tolerance],
        ["RISING", "FALLING"],
        default="APPROXIMATELY_STABLE",
    )
    return (
        pd.Series(magnitude, index=signed_change.index, dtype="string"),
        pd.Series(direction, index=signed_change.index, dtype="string"),
    )


def regression_error_summary(target: pd.Series, prediction: pd.Series) -> dict[str, Any]:
    """Return the fixed Phase 4B regression-error definitions."""
    residual = target.to_numpy(dtype=float) - prediction.to_numpy(dtype=float)
    absolute = np.abs(residual)
    return {
        "n": int(len(residual)),
        "mae": float(absolute.mean()),
        "rmse": float(np.sqrt(np.mean(np.square(residual)))),
        "mean_residual_bias": float(residual.mean()),
        "median_residual": float(np.median(residual)),
        "underprediction_rate": float(np.mean(residual > 0)),
        "overprediction_rate": float(np.mean(residual < 0)),
        "p90_absolute_error": float(np.quantile(absolute, 0.90)),
        "p95_absolute_error": float(np.quantile(absolute, 0.95)),
        "p99_absolute_error": float(np.quantile(absolute, 0.99)),
        "maximum_absolute_error": float(absolute.max()),
    }


def validate_phase4b_preflight(root: Path, config: dict[str, Any]) -> dict[str, Any]:
    """Fail closed unless every frozen Phase 3/4 invariant still holds."""
    phase4_config = json.loads((root / config["inputs"]["phase4_config"]).read_text("utf-8"))
    phase4_checks = validate_phase4_preflight(root, phase4_config)
    checks: dict[str, Any] = {
        "phase4_preflight_pass": phase4_checks["status"] == "PASS",
        "fg0_count_pass": len(phase4_checks["fg0_feature_names"]) == 96,
        "fg0_hash": canonical_feature_list_hash(phase4_checks["fg0_feature_names"]),
        "fg_wind_count_pass": len(phase4_checks["fg_wind_feature_names"]) == 114,
        "fg_wind_hash": canonical_feature_list_hash(phase4_checks["fg_wind_feature_names"]),
        "horizons_pass": tuple(config["scope"]["horizons_hours"]) == HORIZONS,
        "folds_pass": tuple(config["scope"]["outer_folds"]) == FOLDS,
        "regions_pass": tuple(config["scope"]["regions"]) == REGIONS,
        "scenario_b_pass": config["scope"]["scenario"] == "B",
        "latency_pass": config["scope"]["weather_timing_rule"] == "LATENCY_T_MINUS_2",
        "period_pass": config["scope"]["common_period_start"].startswith("2017-01-01")
        and config["scope"]["common_period_end"].startswith("2024-12-31"),
        "holdout_sealed_pass": not config["scope"]["final_holdout_access_allowed"],
        "no_2025_2026_weather_pass": not config["scope"][
            "weather_2025_2026_acquisition_allowed"
        ],
        "rainfall_absent_pass": not config["scope"]["rainfall_allowed"],
        "no_retuning_pass": not config["scope"]["parameter_selection_allowed"],
        "no_shap_rerun_pass": not config["scope"]["shap_recalculation_allowed"],
        "pm25_hash": sha256_file(root / config["inputs"]["raw_pm25_path"]),
    }
    checks["fg0_hash_pass"] = checks["fg0_hash"] == config["frozen_model"][
        "fg0_ordered_feature_hash"
    ]
    checks["fg_wind_hash_pass"] = checks["fg_wind_hash"] == config["frozen_model"][
        "ordered_feature_hash"
    ]
    checks["pm25_hash_pass"] = checks["pm25_hash"] == config["inputs"]["raw_pm25_sha256"]

    selected = pd.read_csv(root / config["inputs"]["phase3b2_selected_parameters"])
    selected = selected[selected["feature_group"] == FG_WIND]
    checks["exact_primary_models_pass"] = len(selected) == 18
    checks["fixed_p03_pass"] = bool(
        (selected["selected_parameter_set_id"] == config["frozen_model"]["parameter_set_id"])
        .all()
    )
    checks["selected_candidate_pass"] = (
        json.loads(
            (root / config["inputs"]["phase3b2_model_manifest"]).read_text("utf-8")
        )["scientific_verdict"]["selected_development_candidate"]
        == FG_WIND
    )
    phase3_repro = pd.read_csv(root / config["inputs"]["phase3b2_reproducibility"])
    phase4_repro = pd.read_csv(root / config["inputs"]["phase4_reproducibility"])
    checks["phase3_predictions_reproduce_pass"] = bool(phase3_repro["within_tolerance"].all())
    checks["phase4_predictions_reproduce_pass"] = bool(
        phase4_repro["prediction_reproduction_pass"].all()
    )
    north = pd.read_csv(root / config["inputs"]["phase4_north_diagnostic"])
    checks["north_zero_usable_wind_pass"] = bool(
        (north["usable_wind_rows"] == 0).all() and (north["missing_wind_rows"] == north["total_rows"]).all()
    )
    failed = sorted(
        key for key, value in checks.items() if key.endswith("_pass") and not bool(value)
    )
    checks["status"] = "PASS" if not failed else "FAIL"
    checks["failed_checks"] = failed
    checks["fg0_feature_names"] = phase4_checks["fg0_feature_names"]
    checks["fg_wind_feature_names"] = phase4_checks["fg_wind_feature_names"]
    if failed:
        raise ValueError(f"BLOCKED: frozen Phase 4B invariant failure: {failed}")
    return checks


def load_recorded_prediction(
    store: CheckpointStore,
    group: str,
    horizon: int,
    fold: str,
    split: dict[str, Any],
    parameters: dict[str, Any],
    matrix_checksum: str,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Load and hash-validate one exact frozen outer prediction checkpoint."""
    parameter_id = str(parameters["parameter_set_id"])
    key = CheckpointKey("primary", "outer", group, horizon, fold, parameter_id)
    input_hash = combination_input_hash(matrix_checksum, split, "outer", parameters, "primary")
    loaded = store.load(key, input_hash)
    if loaded is None:
        raise ValueError(f"BLOCKED: missing frozen outer prediction for {group}/{horizon}/{fold}")
    return loaded["predictions"], {
        "feature_group": group,
        "horizon_hours": horizon,
        "fold": fold,
        "input_hash": input_hash,
        "prediction_hash": loaded["output_hash"],
        **loaded["metadata"],
    }


def build_prediction_population(
    datasets: dict[int, pd.DataFrame],
    split_lookup: dict[tuple[str, int], dict[str, Any]],
    store: CheckpointStore,
    parameters: dict[str, Any],
    matrix_checksums: dict[tuple[str, int], str],
    stable_tolerance: float,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Reconstruct all 194,400 frozen rows and derive training-only strata."""
    populations: list[pd.DataFrame] = []
    target_threshold_rows: list[dict[str, Any]] = []
    ramp_threshold_rows: list[dict[str, Any]] = []
    lineage_rows: list[dict[str, Any]] = []
    for horizon in HORIZONS:
        dataset = datasets[horizon]
        for fold in FOLDS:
            split = split_lookup[(fold, horizon)]
            training, validation = split_training_validation(dataset, split, "outer")
            fg0, fg0_lineage = load_recorded_prediction(
                store, FG0, horizon, fold, split, parameters, matrix_checksums[(FG0, horizon)]
            )
            wind, wind_lineage = load_recorded_prediction(
                store,
                FG_WIND,
                horizon,
                fold,
                split,
                parameters,
                matrix_checksums[(FG_WIND, horizon)],
            )
            lineage_rows.extend([fg0_lineage, wind_lineage])
            keys = ["issue_time_sgt", "target_time_sgt", "region", "target_pm25_ugm3"]
            expected_hash = stable_frame_hash(validation, keys)
            if stable_frame_hash(fg0, keys) != expected_hash or stable_frame_hash(wind, keys) != expected_hash:
                raise ValueError("BLOCKED: recorded prediction row/target alignment changed")
            part = validation.copy()
            part["fold"] = fold
            part["persistence_prediction"] = part["own_pm25_lag_1h"].astype(float)
            part["fg0_prediction"] = fg0["prediction"].to_numpy(dtype=float)
            part["fg_wind_prediction"] = wind["prediction"].to_numpy(dtype=float)
            part["latest_available_pm25"] = part["own_pm25_lag_1h"].astype(float)
            if part[["persistence_prediction", "fg0_prediction", "fg_wind_prediction"]].isna().any().any():
                raise ValueError("Recorded prediction population contains missing predictions")
            part["wind_speed_usable"] = part[WIND_SPEED_VALUE].notna()
            part["wind_direction_usable"] = part[WIND_DIRECTION_VALUES[0]].notna()
            part["wind_availability_stratum"] = availability_strata(part)

            target_values = training["target_pm25_ugm3"].to_numpy(dtype=float)
            target_q = np.quantile(target_values, [0.5, 0.75, 0.9, 0.95])
            target_thresholds = dict(zip(("q50", "q75", "q90", "q95"), target_q, strict=True))
            target_threshold_rows.append(
                {"horizon_hours": horizon, "fold": fold, "training_rows": len(training), **target_thresholds}
            )
            part["target_concentration_stratum"] = assign_target_strata(
                part["target_pm25_ugm3"], target_thresholds
            )
            training_change = training["target_pm25_ugm3"] - training["own_pm25_lag_1h"]
            usable_training_change = training_change.dropna()
            if usable_training_change.empty:
                raise ValueError("No outer-training rows have a usable latest PM2.5 ramp reference")
            ramp_q = np.quantile(
                usable_training_change.abs().to_numpy(dtype=float), [0.5, 0.9]
            )
            ramp_thresholds = {"q50": float(ramp_q[0]), "q90": float(ramp_q[1])}
            ramp_threshold_rows.append(
                {
                    "horizon_hours": horizon,
                    "fold": fold,
                    "training_rows": len(training),
                    "usable_ramp_training_rows": len(usable_training_change),
                    "missing_ramp_reference_rows": int(training_change.isna().sum()),
                    **ramp_thresholds,
                }
            )
            part["signed_change"] = part["target_pm25_ugm3"] - part["latest_available_pm25"]
            part["absolute_change"] = part["signed_change"].abs()
            part["ramp_stratum"], part["ramp_direction"] = assign_ramp_strata(
                part["signed_change"], ramp_thresholds, stable_tolerance
            )
            part["month"] = part["issue_time_sgt"].dt.month
            part["hour"] = part["issue_time_sgt"].dt.hour
            part["weekday_weekend"] = np.where(
                part["issue_time_sgt"].dt.dayofweek >= 5, "WEEKEND", "WEEKDAY"
            )
            wind_residual = part["target_pm25_ugm3"] - part["fg_wind_prediction"]
            part["fg_wind_error_direction"] = np.select(
                [wind_residual > 0, wind_residual < 0],
                ["UNDERPREDICTION", "OVERPREDICTION"],
                default="EXACT",
            )
            high_cut = float(np.quantile(np.abs(wind_residual), 0.95))
            part["fg_wind_high_error_tail"] = np.where(
                np.abs(wind_residual) >= high_cut, "TOP_5_PERCENT", "OTHER_95_PERCENT"
            )
            populations.append(part)
    population = pd.concat(populations, ignore_index=True).sort_values(
        ["horizon_hours", "fold", "issue_time_sgt", "region"], ignore_index=True
    )
    if len(population) != 194_400 or population.duplicated(KEY_COLUMNS).any():
        raise ValueError(f"BLOCKED: expected 194400 unique prediction rows, found {len(population)}")
    if (
        population["wind_availability_stratum"].isna().any()
        or not set(population["wind_availability_stratum"]).issubset({"A", "B", "C", "D"})
        or len(population["wind_availability_stratum"]) != len(population)
    ):
        raise ValueError("Wind availability strata are not exhaustive in the full population")
    return (
        population,
        pd.DataFrame(target_threshold_rows),
        pd.DataFrame(ramp_threshold_rows),
        pd.DataFrame(lineage_rows),
    )


def error_metric_tables(population: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Calculate overall and one-dimensional fixed-slice model comparisons."""
    prediction_columns = {
        "persistence": "persistence_prediction",
        FG0: "fg0_prediction",
        FG_WIND: "fg_wind_prediction",
    }
    overall_rows: list[dict[str, Any]] = []
    for horizon, frame in population.groupby("horizon_hours", sort=True):
        for model, column in prediction_columns.items():
            overall_rows.append(
                {"horizon_hours": horizon, "model": model, **regression_error_summary(frame["target_pm25_ugm3"], frame[column])}
            )
    slice_columns = {
        "outer_fold": "fold",
        "region": "region",
        "month": "month",
        "hour_of_day": "hour",
        "weekday_weekend": "weekday_weekend",
        "wind_availability": "wind_availability_stratum",
        "target_concentration": "target_concentration_stratum",
        "ramp_magnitude": "ramp_stratum",
        "ramp_direction": "ramp_direction",
        "error_direction": "fg_wind_error_direction",
        "high_error_tail": "fg_wind_high_error_tail",
    }
    slice_rows: list[dict[str, Any]] = []
    for slice_type, column in slice_columns.items():
        for (horizon, value), frame in population.groupby(["horizon_hours", column], sort=True):
            metrics = {
                model: regression_error_summary(frame["target_pm25_ugm3"], frame[prediction])
                for model, prediction in prediction_columns.items()
            }
            wind_mae = metrics[FG_WIND]["mae"]
            fg0_mae = metrics[FG0]["mae"]
            persistence_mae = metrics["persistence"]["mae"]
            delta = wind_mae - fg0_mae
            slice_rows.append(
                {
                    "slice_type": slice_type,
                    "slice_value": value,
                    "horizon_hours": horizon,
                    "n": len(frame),
                    "persistence_mae": persistence_mae,
                    "persistence_rmse": metrics["persistence"]["rmse"],
                    "fg0_mae": fg0_mae,
                    "fg0_rmse": metrics[FG0]["rmse"],
                    "fg_wind_mae": wind_mae,
                    "fg_wind_rmse": metrics[FG_WIND]["rmse"],
                    "fg_wind_mean_bias": metrics[FG_WIND]["mean_residual_bias"],
                    "fg_wind_p90_absolute_error": metrics[FG_WIND]["p90_absolute_error"],
                    "fg_wind_p95_absolute_error": metrics[FG_WIND]["p95_absolute_error"],
                    "fg_wind_minus_fg0_mae": delta,
                    "fg_wind_minus_persistence_mae": wind_mae - persistence_mae,
                    "fg_wind_vs_fg0_outcome": "WIN" if delta < 0 else "LOSS" if delta > 0 else "TIE",
                    "fg_wind_vs_fg0_percentage_mae_change": 100.0 * delta / fg0_mae,
                }
            )
    return pd.DataFrame(overall_rows), pd.DataFrame(slice_rows)


def event_metrics(population: pd.DataFrame, thresholds: pd.DataFrame) -> pd.DataFrame:
    """Evaluate frozen 90th/95th percentile event diagnostics."""
    lookup = thresholds.set_index(["horizon_hours", "fold"])
    prediction_columns = {
        "persistence": "persistence_prediction",
        FG0: "fg0_prediction",
        FG_WIND: "fg_wind_prediction",
    }
    rows: list[dict[str, Any]] = []
    for (horizon, fold), frame in population.groupby(["horizon_hours", "fold"], sort=True):
        for event_name, threshold_column in (("ELEVATED", "q90"), ("EXTREME", "q95")):
            threshold = float(lookup.loc[(horizon, fold), threshold_column])
            observed = frame["target_pm25_ugm3"].to_numpy(dtype=float) >= threshold
            for model, column in prediction_columns.items():
                predicted = frame[column].to_numpy(dtype=float) >= threshold
                tp = int(np.sum(observed & predicted))
                fp = int(np.sum(~observed & predicted))
                fn = int(np.sum(observed & ~predicted))
                tn = int(np.sum(~observed & ~predicted))
                missed = frame.loc[observed & ~predicted, "target_pm25_ugm3"].to_numpy() - frame.loc[
                    observed & ~predicted, column
                ].to_numpy()
                precision = tp / (tp + fp) if tp + fp else np.nan
                recall = tp / (tp + fn) if tp + fn else np.nan
                rows.append(
                    {
                        "horizon_hours": horizon,
                        "fold": fold,
                        "event_type": event_name,
                        "training_threshold": threshold,
                        "model": model,
                        "n": len(frame),
                        "event_count": int(observed.sum()),
                        "predicted_event_count": int(predicted.sum()),
                        "true_positives": tp,
                        "false_positives": fp,
                        "false_negatives": fn,
                        "precision": precision,
                        "recall": recall,
                        "f1": 2 * precision * recall / (precision + recall)
                        if precision + recall > 0
                        else np.nan,
                        "false_alarm_rate": fp / (fp + tn) if fp + tn else np.nan,
                        "mean_underprediction_on_missed_events": float(missed.mean()) if len(missed) else np.nan,
                        "maximum_underprediction_on_missed_events": float(missed.max()) if len(missed) else np.nan,
                    }
                )
    return pd.DataFrame(rows)


def deterministic_worst_cases(population: pd.DataFrame, count: int) -> pd.DataFrame:
    """Retain deterministic largest-error/under/over cases and preserve labels."""
    rows: list[pd.DataFrame] = []
    for _horizon, frame in population.groupby("horizon_hours", sort=True):
        part = frame.copy()
        part["fg_wind_residual"] = part["target_pm25_ugm3"] - part["fg_wind_prediction"]
        part["fg_wind_absolute_error"] = part["fg_wind_residual"].abs()
        ordering = ["fg_wind_absolute_error", "issue_time_sgt", "region"]
        selections = {
            "LARGEST_ABSOLUTE_ERROR": part.sort_values(ordering, ascending=[False, True, True]).head(count),
            "LARGEST_UNDERPREDICTION": part.sort_values(
                ["fg_wind_residual", "issue_time_sgt", "region"], ascending=[False, True, True]
            ).head(count),
            "LARGEST_OVERPREDICTION": part.sort_values(
                ["fg_wind_residual", "issue_time_sgt", "region"], ascending=[True, True, True]
            ).head(count),
        }
        for label, selected in selections.items():
            selected = selected.copy()
            selected["category"] = label
            rows.append(selected)
    combined = pd.concat(rows, ignore_index=True)
    identity = [*KEY_COLUMNS]
    grouped = combined.groupby(identity, sort=False, dropna=False)
    first = grouped.first().reset_index()
    categories = grouped["category"].agg(lambda values: ";".join(sorted(set(values)))).reset_index()
    first = first.drop(columns="category").merge(categories, on=identity, validate="one_to_one")
    first["persistence_residual"] = first["target_pm25_ugm3"] - first["persistence_prediction"]
    first["fg0_residual"] = first["target_pm25_ugm3"] - first["fg0_prediction"]
    keep = [
        "issue_time_sgt",
        "target_time_sgt",
        "horizon_hours",
        "fold",
        "region",
        "category",
        "target_pm25_ugm3",
        "latest_available_pm25",
        "persistence_prediction",
        "fg0_prediction",
        "fg_wind_prediction",
        "persistence_residual",
        "fg0_residual",
        "fg_wind_residual",
        "fg_wind_absolute_error",
        "wind_availability_stratum",
        "target_concentration_stratum",
        "ramp_stratum",
        "ramp_direction",
        "month",
        "hour",
        "wind_speed_usable",
        "wind_direction_usable",
    ]
    return first[keep].sort_values(
        ["horizon_hours", "fg_wind_absolute_error", "issue_time_sgt", "region"],
        ascending=[True, False, True, True],
        ignore_index=True,
    )


def residual_diagnostics(population: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Calculate region-separated residual distributions and serial dependence."""
    distribution_rows: list[dict[str, Any]] = []
    autocorrelation_rows: list[dict[str, Any]] = []
    for (horizon, region), frame in population.groupby(["horizon_hours", "region"], sort=True):
        ordered = frame.sort_values("issue_time_sgt")
        residual = (
            ordered["target_pm25_ugm3"] - ordered["fg_wind_prediction"]
        ).to_numpy(dtype=float)
        absolute = np.abs(residual)
        distribution_rows.append(
            {
                "horizon_hours": horizon,
                "region": region,
                "n": len(residual),
                "mean": float(residual.mean()),
                "standard_deviation": float(residual.std(ddof=0)),
                "median": float(np.median(residual)),
                "iqr": float(np.quantile(residual, 0.75) - np.quantile(residual, 0.25)),
                "skewness": float(skew(residual, bias=False)),
                "excess_kurtosis": float(kurtosis(residual, fisher=True, bias=False)),
                "p90_absolute_error": float(np.quantile(absolute, 0.90)),
                "p95_absolute_error": float(np.quantile(absolute, 0.95)),
                "p99_absolute_error": float(np.quantile(absolute, 0.99)),
            }
        )
        series = pd.Series(residual)
        absolute_series = pd.Series(absolute)
        for lag in AUTOCORRELATION_LAGS:
            autocorrelation_rows.append(
                {
                    "horizon_hours": horizon,
                    "region": region,
                    "lag_hours": lag,
                    "n": len(residual) - lag,
                    "residual_autocorrelation": float(series.autocorr(lag=lag)),
                    "absolute_residual_autocorrelation": float(absolute_series.autocorr(lag=lag)),
                }
            )
    return pd.DataFrame(distribution_rows), pd.DataFrame(autocorrelation_rows)


def paired_block_bootstrap(
    population: pd.DataFrame, repetitions: int, block_length: int, seed: int
) -> pd.DataFrame:
    """Resample issue-time blocks jointly across regions with prediction pairing intact."""
    rows: list[dict[str, Any]] = []
    for horizon, horizon_frame in population.groupby("horizon_hours", sort=True):
        blocks: list[np.ndarray] = []
        issue_count = 0
        for _, fold_frame in horizon_frame.groupby("fold", sort=True):
            by_issue = fold_frame.assign(
                paired_delta=(
                    (fold_frame["target_pm25_ugm3"] - fold_frame["fg_wind_prediction"]).abs()
                    - (fold_frame["target_pm25_ugm3"] - fold_frame["fg0_prediction"]).abs()
                )
            ).groupby("issue_time_sgt", sort=True)["paired_delta"].mean()
            values = by_issue.to_numpy(dtype=float)
            issue_count += len(values)
            if len(values) < block_length:
                raise ValueError("Fold is shorter than requested bootstrap block")
            blocks.extend(values[start : start + block_length] for start in range(len(values) - block_length + 1))
        block_matrix = np.stack(blocks)
        generator = np.random.default_rng(seed + horizon + block_length)
        draws = np.empty(repetitions, dtype=float)
        blocks_per_draw = math.ceil(issue_count / block_length)
        for repetition in range(repetitions):
            selected = generator.integers(0, len(block_matrix), size=blocks_per_draw)
            draws[repetition] = np.concatenate(block_matrix[selected])[:issue_count].mean()
        observed = float(
            (
                (horizon_frame["target_pm25_ugm3"] - horizon_frame["fg_wind_prediction"]).abs()
                - (horizon_frame["target_pm25_ugm3"] - horizon_frame["fg0_prediction"]).abs()
            ).mean()
        )
        rows.append(
            {
                "horizon_hours": horizon,
                "block_length_hours": block_length,
                "repetitions": repetitions,
                "random_seed": seed,
                "issue_time_count": issue_count,
                "observed_paired_mae_delta": observed,
                "bootstrap_mean_delta": float(draws.mean()),
                "lower_2_5_percentile": float(np.quantile(draws, 0.025)),
                "upper_97_5_percentile": float(np.quantile(draws, 0.975)),
                "proportion_below_zero": float(np.mean(draws < 0)),
                "bootstrap_array_sha256": hashlib.sha256(draws.tobytes()).hexdigest(),
            }
        )
    return pd.DataFrame(rows)


def save_calibration_checkpoint(
    path: Path, predictions: np.ndarray, targets: np.ndarray, metadata: dict[str, Any]
) -> None:
    """Atomically save a completed calibration fit checkpoint."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, suffix=".npz", delete=False) as handle:
        temporary = Path(handle.name)
    try:
        np.savez_compressed(
            temporary,
            predictions=np.asarray(predictions, dtype=np.float64),
            targets=np.asarray(targets, dtype=np.float64),
            metadata_json=np.asarray(json.dumps(metadata, sort_keys=True, separators=(",", ":"))),
        )
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def fit_or_load_calibration(
    path: Path,
    dataset: pd.DataFrame,
    features: list[str],
    split: dict[str, Any],
    parameters: dict[str, Any],
    config: dict[str, Any],
    run_id: str,
    horizon: int,
    fold: str,
) -> dict[str, Any]:
    """Fit one frozen pre-tail model or restore its hash-validated checkpoint."""
    windows = calibration_windows(
        split,
        int(config["calibration"]["tail_days"]),
        int(config["calibration"]["shared_embargo_hours"]),
    )
    fit = dataset[
        (dataset["issue_time_sgt"] >= windows["fit_start"])
        & (dataset["issue_time_sgt"] <= windows["fit_end"])
    ].copy()
    calibration = dataset[
        (dataset["issue_time_sgt"] >= windows["calibration_start"])
        & (dataset["issue_time_sgt"] <= windows["calibration_end"])
    ].copy()
    if fit.empty or calibration.empty:
        raise ValueError("Empty calibration fit or tail")
    if not (fit["target_time_sgt"] < windows["calibration_start"]).all():
        raise ValueError("Calibration fit target entered the calibration tail")
    if not (calibration["target_time_sgt"] < windows["outer_validation_start"]).all():
        raise ValueError("Calibration target entered outer validation")
    signature = canonical_payload_hash(
        {
            "run_id": run_id,
            "horizon": horizon,
            "fold": fold,
            "features": features,
            "parameters": parameters,
            "windows": {key: value.isoformat() for key, value in windows.items()},
            "fit_hash": stable_frame_hash(fit, ["issue_time_sgt", "target_time_sgt", "region", *features]),
            "calibration_hash": stable_frame_hash(
                calibration, ["issue_time_sgt", "target_time_sgt", "region", "target_pm25_ugm3"]
            ),
        }
    )
    if path.exists():
        loaded = np.load(path, allow_pickle=False)
        metadata = json.loads(str(loaded["metadata_json"]))
        predictions = loaded["predictions"]
        targets = loaded["targets"]
        if metadata["input_signature"] != signature:
            raise ValueError("Calibration checkpoint input signature changed")
        if hashlib.sha256(predictions.tobytes()).hexdigest() != metadata["prediction_hash"]:
            raise ValueError("Calibration prediction checkpoint hash failed")
        if not np.array_equal(targets, calibration["target_pm25_ugm3"].to_numpy(dtype=float)):
            raise ValueError("Calibration checkpoint targets changed")
        metadata["checkpoint_reused"] = True
        return {"predictions": predictions, "calibration": calibration, "metadata": metadata}
    model = build_xgboost_model(
        parameters,
        int(config["frozen_model"]["random_seed"]),
        int(config["frozen_model"]["n_jobs"]),
        str(config["frozen_model"]["tree_method"]),
    )
    started = time.perf_counter()
    model.fit(
        fit[features].to_numpy(dtype=np.float32, copy=True),
        fit["target_pm25_ugm3"].to_numpy(dtype=np.float32),
    )
    predictions = model.predict(
        calibration[features].to_numpy(dtype=np.float32, copy=True)
    ).astype(np.float64)
    fit_seconds = time.perf_counter() - started
    targets = calibration["target_pm25_ugm3"].to_numpy(dtype=float)
    metadata = {
        "schema_version": config["artifacts"]["checkpoint_schema_version"],
        "run_id": run_id,
        "horizon_hours": horizon,
        "fold": fold,
        "input_signature": signature,
        "feature_count": len(features),
        "ordered_feature_hash": canonical_feature_list_hash(features),
        "parameter_set_id": parameters["parameter_set_id"],
        "fit_rows": len(fit),
        "calibration_rows": len(calibration),
        "fit_start": windows["fit_start"].isoformat(),
        "fit_end": windows["fit_end"].isoformat(),
        "maximum_fit_target_time": fit["target_time_sgt"].max().isoformat(),
        "calibration_start": windows["calibration_start"].isoformat(),
        "calibration_end": windows["calibration_end"].isoformat(),
        "outer_validation_start": windows["outer_validation_start"].isoformat(),
        "fit_seconds": fit_seconds,
        "prediction_hash": hashlib.sha256(predictions.tobytes()).hexdigest(),
        "target_hash": hashlib.sha256(targets.tobytes()).hexdigest(),
        "booster_sha256": hashlib.sha256(bytes(model.get_booster().save_raw(raw_format="ubj"))).hexdigest(),
        "checkpoint_reused": False,
    }
    save_calibration_checkpoint(path, predictions, targets, metadata)
    return {"predictions": predictions, "calibration": calibration, "metadata": metadata}


def calibration_quantiles(
    calibration_rows: pd.DataFrame, run_id: str, horizon: int, fold: str
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Calculate primary and predeclared secondary empirical band quantiles."""
    residual = calibration_rows["target_pm25_ugm3"].to_numpy(dtype=float) - calibration_rows[
        "calibration_prediction"
    ].to_numpy(dtype=float)
    absolute = np.abs(residual)
    summary_rows = []
    quantile_rows: list[dict[str, Any]] = []
    summary_rows.append(
        {
            "run_id": run_id,
            "horizon_hours": horizon,
            "fold": fold,
            "region": "ALL",
            "n": len(residual),
            "mae": float(absolute.mean()),
            "mean_residual": float(residual.mean()),
            "residual_standard_deviation": float(residual.std(ddof=0)),
        }
    )
    for coverage in NOMINAL_LEVELS:
        q, k = finite_sample_absolute_quantile(absolute, coverage)
        quantile_rows.append(
            {
                "run_id": run_id,
                "band_method": "HORIZON_SYMMETRIC",
                "horizon_hours": horizon,
                "fold": fold,
                "region_condition": "ALL",
                "nominal_coverage": coverage,
                "calibration_n": len(residual),
                "lower_residual_quantile": -q,
                "upper_residual_quantile": q,
                "absolute_residual_quantile": q,
                "lower_order_index": k,
                "upper_order_index": k,
            }
        )
        alpha = 1.0 - coverage
        lower, lower_k = nearest_rank_quantile(residual, alpha / 2.0)
        upper, upper_k = nearest_rank_quantile(residual, 1.0 - alpha / 2.0)
        quantile_rows.append(
            {
                "run_id": run_id,
                "band_method": "HORIZON_ASYMMETRIC",
                "horizon_hours": horizon,
                "fold": fold,
                "region_condition": "ALL",
                "nominal_coverage": coverage,
                "calibration_n": len(residual),
                "lower_residual_quantile": lower,
                "upper_residual_quantile": upper,
                "absolute_residual_quantile": np.nan,
                "lower_order_index": lower_k,
                "upper_order_index": upper_k,
            }
        )
    for region, frame in calibration_rows.groupby("region", sort=True):
        regional_residual = frame["target_pm25_ugm3"].to_numpy(dtype=float) - frame[
            "calibration_prediction"
        ].to_numpy(dtype=float)
        regional_absolute = np.abs(regional_residual)
        summary_rows.append(
            {
                "run_id": run_id,
                "horizon_hours": horizon,
                "fold": fold,
                "region": region,
                "n": len(frame),
                "mae": float(regional_absolute.mean()),
                "mean_residual": float(regional_residual.mean()),
                "residual_standard_deviation": float(regional_residual.std(ddof=0)),
            }
        )
        for coverage in NOMINAL_LEVELS:
            q, k = finite_sample_absolute_quantile(regional_absolute, coverage)
            quantile_rows.append(
                {
                    "run_id": run_id,
                    "band_method": "REGION_SYMMETRIC",
                    "horizon_hours": horizon,
                    "fold": fold,
                    "region_condition": region,
                    "nominal_coverage": coverage,
                    "calibration_n": len(frame),
                    "lower_residual_quantile": -q,
                    "upper_residual_quantile": q,
                    "absolute_residual_quantile": q,
                    "lower_order_index": k,
                    "upper_order_index": k,
                }
            )
    return pd.DataFrame(summary_rows), pd.DataFrame(quantile_rows)


def apply_interval_quantiles(population: pd.DataFrame, quantiles: pd.DataFrame) -> pd.DataFrame:
    """Apply only calibration-derived quantiles to untouched outer predictions."""
    parts: list[pd.DataFrame] = []
    for row in quantiles.itertuples(index=False):
        base = population[
            (population["horizon_hours"] == row.horizon_hours) & (population["fold"] == row.fold)
        ]
        if row.band_method == "REGION_SYMMETRIC":
            base = base[base["region"] == row.region_condition]
        result = base[[*KEY_COLUMNS, "target_pm25_ugm3", "fg_wind_prediction", "target_concentration_stratum", "ramp_stratum", "ramp_direction", "wind_availability_stratum", "month", "hour"]].copy()
        result["run_id"] = row.run_id
        result["band_method"] = row.band_method
        result["nominal_coverage"] = row.nominal_coverage
        result["lower"] = result["fg_wind_prediction"] + row.lower_residual_quantile
        result["upper"] = result["fg_wind_prediction"] + row.upper_residual_quantile
        result["display_lower"] = result["lower"].clip(lower=0.0)
        result["display_upper"] = result["upper"]
        parts.append(result)
    intervals = pd.concat(parts, ignore_index=True)
    return intervals.sort_values(
        ["run_id", "band_method", "nominal_coverage", "horizon_hours", "fold", "issue_time_sgt", "region"],
        ignore_index=True,
    )


def summarize_intervals(
    intervals: pd.DataFrame, grouping: list[str], group_label: str
) -> pd.DataFrame:
    """Summarize empirical band coverage, widths, misses, clipping and interval score."""
    rows: list[dict[str, Any]] = []
    keys = ["run_id", "band_method", "nominal_coverage", "horizon_hours", *grouping]
    for values, frame in intervals.groupby(keys, sort=True, dropna=False):
        if not isinstance(values, tuple):
            values = (values,)
        key_values = dict(zip(keys, values, strict=True))
        target = frame["target_pm25_ugm3"].to_numpy(dtype=float)
        lower = frame["lower"].to_numpy(dtype=float)
        upper = frame["upper"].to_numpy(dtype=float)
        display_lower = frame["display_lower"].to_numpy(dtype=float)
        covered = (target >= lower) & (target <= upper)
        display_covered = (target >= display_lower) & (target <= upper)
        width = upper - lower
        coverage = float(covered.mean())
        row = {
            **key_values,
            "group_type": group_label,
            "n": len(frame),
            "empirical_coverage": coverage,
            "coverage_error": coverage - float(key_values["nominal_coverage"]),
            "mean_interval_width": float(width.mean()),
            "median_interval_width": float(np.median(width)),
            "p90_interval_width": float(np.quantile(width, 0.90)),
            "lower_tail_miss_rate": float(np.mean(target < lower)),
            "upper_tail_miss_rate": float(np.mean(target > upper)),
            "mean_interval_score": float(
                interval_score(target, lower, upper, float(key_values["nominal_coverage"])).mean()
            ),
            "clipped_display_coverage": float(display_covered.mean()),
            "clipping_rate": float(np.mean(lower < 0)),
            "clipped_display_rows": int(np.sum(lower < 0)),
        }
        rows.append(row)
    return pd.DataFrame(rows)


def artifact_metadata(path: Path, root: Path, stage: str, rows: int, columns: int) -> dict[str, Any]:
    """Describe one ignored row-level or checkpoint artefact."""
    return {
        "path": str(path.relative_to(root)).replace("\\", "/"),
        "row_count": int(rows),
        "column_count": int(columns),
        "file_size_bytes": path.stat().st_size,
        "sha256": sha256_file(path),
        "creation_stage": stage,
    }

"""Leakage-safe pooled XGBoost training on corrected rolling folds."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from xgboost import XGBRegressor

from pm25_forecasting.evaluation.metrics import forecast_skill, mae, rmse


def load_phase2_v2_baselines(path: Path, required_split_version: str) -> pd.DataFrame:
    """Load only the active corrected Phase 2 baseline table."""
    if "v1" in path.name.lower() or "comparison" in path.name.lower():
        raise ValueError("Superseded/comparison Phase 2 artifacts cannot be active inputs")
    frame = pd.read_csv(path)
    if "split_version" not in frame.columns:
        raise ValueError("Baseline input lacks split_version provenance")
    versions = set(frame["split_version"].astype(str).unique())
    if versions != {required_split_version}:
        raise ValueError(f"Expected only {required_split_version}, found {sorted(versions)}")
    required_baselines = {
        "persistence",
        "previous_day_same_hour",
        "shifted_rolling_median",
    }
    if set(frame["baseline"].unique()) != required_baselines:
        raise ValueError("Corrected baseline input does not contain exactly the required baselines")
    return frame


def build_xgboost_model(
    parameter_set: dict[str, Any],
    random_seed: int,
    n_jobs: int,
    tree_method: str,
) -> XGBRegressor:
    """Build a deterministic CPU XGBoost regressor."""
    params = {key: value for key, value in parameter_set.items() if key != "parameter_set_id"}
    return XGBRegressor(
        **params,
        objective="reg:squarederror",
        eval_metric="mae",
        random_state=random_seed,
        seed=random_seed,
        n_jobs=n_jobs,
        tree_method=tree_method,
        missing=np.nan,
        verbosity=0,
    )


def _persistence_metric(
    baseline_metrics: pd.DataFrame,
    split_id: str,
    horizon_hours: int,
    region: str,
    metric: str,
) -> float:
    match = baseline_metrics[
        (baseline_metrics["split_id"] == split_id)
        & (baseline_metrics["horizon_hours"] == horizon_hours)
        & (baseline_metrics["region"] == region)
        & (baseline_metrics["baseline"] == "persistence")
    ]
    if len(match) != 1:
        raise ValueError(
            f"Expected one persistence row for {split_id}/{horizon_hours}/{region}"
        )
    return float(match.iloc[0][metric])


def evaluate_fold_models(
    dataset: pd.DataFrame,
    feature_names: list[str],
    split_manifest: dict[str, Any],
    horizon_hours: int,
    feature_group: str,
    calendar_encoding: str,
    parameter_set: dict[str, Any],
    baseline_metrics: pd.DataFrame,
    random_seed: int,
    n_jobs: int,
    tree_method: str,
    collect_failures: bool = False,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Fit/evaluate one configuration on every corrected validation fold."""
    metric_rows: list[dict[str, Any]] = []
    failure_frames: list[pd.DataFrame] = []
    parameter_set_id = str(parameter_set["parameter_set_id"])
    holdout_start = pd.Timestamp(split_manifest["final_holdout"]["start"])

    for fold in split_manifest["validation_folds"]:
        train_start = pd.Timestamp(fold["train_start"])
        train_end = pd.Timestamp(fold["train_end"])
        test_start = pd.Timestamp(fold["test_start"])
        test_end = pd.Timestamp(fold["test_end"])
        split_id = str(fold["split_id"])
        train = dataset[
            (dataset["issue_time_sgt"] >= train_start)
            & (dataset["issue_time_sgt"] <= train_end)
            & dataset["target_pm25_ugm3"].notna()
        ].copy()
        validation = dataset[
            (dataset["issue_time_sgt"] >= test_start)
            & (dataset["issue_time_sgt"] <= test_end)
            & dataset["target_pm25_ugm3"].notna()
        ].copy()

        if train.empty or validation.empty:
            raise ValueError(f"Empty training or validation data in {split_id}")
        if not (train["target_time_sgt"] < test_start).all():
            raise ValueError(f"Training target embargo failed in {split_id}")
        if (
            (train["issue_time_sgt"] >= holdout_start).any()
            or (train["target_time_sgt"] >= holdout_start).any()
            or (validation["issue_time_sgt"] >= holdout_start).any()
            or (validation["target_time_sgt"] >= holdout_start).any()
        ):
            raise ValueError("Sealed-holdout timestamp entered model or metric input")

        model = build_xgboost_model(parameter_set, random_seed, n_jobs, tree_method)
        started = time.perf_counter()
        model.fit(train[feature_names], train["target_pm25_ugm3"])
        training_seconds = time.perf_counter() - started
        predictions = model.predict(validation[feature_names]).astype(float)
        validation["prediction"] = predictions
        validation["absolute_error"] = (
            validation["target_pm25_ugm3"] - validation["prediction"]
        ).abs()
        validation["residual"] = (
            validation["target_pm25_ugm3"] - validation["prediction"]
        )

        region_results: list[dict[str, Any]] = []
        for region, region_frame in validation.groupby("region", sort=True):
            model_mae = mae(region_frame["target_pm25_ugm3"], region_frame["prediction"])
            model_rmse = rmse(region_frame["target_pm25_ugm3"], region_frame["prediction"])
            persistence_mae = _persistence_metric(
                baseline_metrics, split_id, horizon_hours, str(region), "mae"
            )
            row = {
                "split_version": split_manifest["split_version"],
                "model": "xgboost",
                "feature_group": feature_group,
                "calendar_encoding": calendar_encoding,
                "horizon_hours": int(horizon_hours),
                "region": str(region),
                "fold": split_id,
                "n": int(len(region_frame)),
                "mae": model_mae,
                "rmse": model_rmse,
                "mae_skill_vs_persistence": forecast_skill(model_mae, persistence_mae),
                "parameter_set_id": parameter_set_id,
                "training_rows": int(len(train)),
                "training_seconds": float(training_seconds),
            }
            metric_rows.append(row)
            region_results.append(row)

        persistence_macro_mae = float(
            np.mean(
                [
                    _persistence_metric(
                        baseline_metrics,
                        split_id,
                        horizon_hours,
                        str(region),
                        "mae",
                    )
                    for region in sorted(validation["region"].unique())
                ]
            )
        )
        macro_mae = float(np.mean([row["mae"] for row in region_results]))
        metric_rows.append(
            {
                "split_version": split_manifest["split_version"],
                "model": "xgboost",
                "feature_group": feature_group,
                "calendar_encoding": calendar_encoding,
                "horizon_hours": int(horizon_hours),
                "region": "macro",
                "fold": split_id,
                "n": int(len(validation)),
                "mae": macro_mae,
                "rmse": float(np.mean([row["rmse"] for row in region_results])),
                "mae_skill_vs_persistence": forecast_skill(
                    macro_mae, persistence_macro_mae
                ),
                "parameter_set_id": parameter_set_id,
                "training_rows": int(len(train)),
                "training_seconds": float(training_seconds),
            }
        )

        if collect_failures:
            failure = validation.nlargest(10, "absolute_error")[
                [
                    "issue_time_sgt",
                    "target_time_sgt",
                    "region",
                    "target_pm25_ugm3",
                    "prediction",
                    "residual",
                    "absolute_error",
                    "issue_quality_flag",
                    "target_quality_flag",
                ]
            ].copy()
            failure["fold"] = split_id
            failure["horizon_hours"] = int(horizon_hours)
            failure["feature_group"] = feature_group
            failure["parameter_set_id"] = parameter_set_id
            failure_frames.append(failure)

    metrics = pd.DataFrame(metric_rows).sort_values(
        ["horizon_hours", "feature_group", "fold", "region"], ignore_index=True
    )
    failures = (
        pd.concat(failure_frames, ignore_index=True)
        if failure_frames
        else pd.DataFrame()
    )
    return metrics, failures


def summarize_fold_metrics(fold_metrics: pd.DataFrame) -> pd.DataFrame:
    """Summarize mean, variability, minimum and maximum across folds."""
    grouping = [
        "model",
        "feature_group",
        "calendar_encoding",
        "horizon_hours",
        "region",
        "parameter_set_id",
    ]
    rows: list[dict[str, Any]] = []
    for keys, group in fold_metrics.groupby(grouping, dropna=False, sort=True):
        row = dict(zip(grouping, keys, strict=True))
        row.update(
            {
                "folds": int(group["fold"].nunique()),
                "n_total": int(group["n"].sum()),
                "mae_mean": float(group["mae"].mean()),
                "mae_std": float(group["mae"].std(ddof=0)),
                "mae_min": float(group["mae"].min()),
                "mae_max": float(group["mae"].max()),
                "rmse_mean": float(group["rmse"].mean()),
                "rmse_std": float(group["rmse"].std(ddof=0)),
                "rmse_min": float(group["rmse"].min()),
                "rmse_max": float(group["rmse"].max()),
                "mae_skill_vs_persistence_mean": float(
                    group["mae_skill_vs_persistence"].mean()
                ),
                "mae_skill_vs_persistence_std": float(
                    group["mae_skill_vs_persistence"].std(ddof=0)
                ),
                "training_seconds_total": float(
                    group.drop_duplicates("fold")["training_seconds"].sum()
                ),
            }
        )
        rows.append(row)
    return pd.DataFrame(rows).sort_values(
        ["horizon_hours", "feature_group", "region"], ignore_index=True
    )


def fit_validation_selected_artifact(
    dataset: pd.DataFrame,
    feature_names: list[str],
    parameter_set: dict[str, Any],
    split_manifest: dict[str, Any],
    horizon_hours: int,
    random_seed: int,
    n_jobs: int,
    tree_method: str,
    output_path: Path,
) -> dict[str, Any]:
    """Fit a validation-selected, explicitly non-production development artifact."""
    holdout_start = pd.Timestamp(split_manifest["final_holdout"]["start"])
    eligible = dataset[
        dataset["target_pm25_ugm3"].notna()
        & (dataset["issue_time_sgt"] < holdout_start)
        & (dataset["target_time_sgt"] < holdout_start)
    ].copy()
    if eligible.empty or (eligible["target_time_sgt"] >= holdout_start).any():
        raise ValueError("Development refit data failed final-holdout isolation")

    model_a = build_xgboost_model(parameter_set, random_seed, n_jobs, tree_method)
    model_b = build_xgboost_model(parameter_set, random_seed, n_jobs, tree_method)
    started = time.perf_counter()
    model_a.fit(eligible[feature_names], eligible["target_pm25_ugm3"])
    duration_a = time.perf_counter() - started
    model_b.fit(eligible[feature_names], eligible["target_pm25_ugm3"])
    probe = eligible.tail(1000)[feature_names]
    prediction_a = model_a.predict(probe)
    prediction_b = model_b.predict(probe)
    max_abs_difference = float(np.max(np.abs(prediction_a - prediction_b)))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "artifact_status": "validation_selected_not_production",
        "horizon_hours": int(horizon_hours),
        "feature_names": feature_names,
        "parameter_set": parameter_set,
        "random_seed": int(random_seed),
        "training_rows": int(len(eligible)),
        "maximum_training_issue_time": eligible["issue_time_sgt"].max().isoformat(),
        "maximum_training_target_time": eligible["target_time_sgt"].max().isoformat(),
        "sealed_holdout_start": holdout_start.isoformat(),
        "model": model_a,
    }
    joblib.dump(payload, output_path, compress=3)
    return {
        "artifact_path": str(output_path),
        "artifact_status": payload["artifact_status"],
        "training_rows": int(len(eligible)),
        "training_seconds": float(duration_a),
        "probe_rows": int(len(probe)),
        "repeated_fit_max_abs_prediction_difference": max_abs_difference,
        "reproducible_within_tolerance": bool(max_abs_difference <= 1e-12),
        "tolerance": 1e-12,
        "maximum_training_issue_time": payload["maximum_training_issue_time"],
        "maximum_training_target_time": payload["maximum_training_target_time"],
    }

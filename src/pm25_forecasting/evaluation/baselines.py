"""Leakage-safe Phase 2 PM2.5 baseline forecasts."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from pm25_forecasting.config import write_json
from pm25_forecasting.data.historical_pm25 import REGIONS
from pm25_forecasting.evaluation.metrics import forecast_skill, mae, rmse

BASELINE_COLUMNS = {
    "persistence": "prediction_persistence",
    "previous_day_same_hour": "prediction_previous_day_same_hour",
    "shifted_rolling_median": "prediction_shifted_rolling_median",
}


def assert_no_future_feature_usage(frame: pd.DataFrame) -> None:
    """Reject forecasts whose targets/features violate issue-time availability."""
    required_columns = {
        "issue_time_sgt",
        "target_time_sgt",
        "feature_source_time_max_sgt",
    }
    missing_columns = sorted(required_columns.difference(frame.columns))
    if missing_columns:
        raise ValueError(f"Feature-availability audit missing columns: {missing_columns}")

    target_violations = frame["target_time_sgt"] <= frame["issue_time_sgt"]
    future_feature_violations = (
        frame["feature_source_time_max_sgt"] > frame["issue_time_sgt"]
    )
    if target_violations.any():
        raise ValueError(
            f"Target alignment audit found {int(target_violations.sum())} target(s) "
            "at or before issue_time"
        )
    if future_feature_violations.any():
        raise ValueError(
            f"Feature-availability audit found {int(future_feature_violations.sum())} "
            "feature timestamp(s) after issue_time"
        )


def build_horizon_baseline_frame(
    wide: pd.DataFrame,
    horizon_hours: int,
    rolling_window_hours: int,
) -> pd.DataFrame:
    """Build direct h-hour baseline forecasts from issue-time-only information."""
    indexed = wide.set_index("timestamp_sgt").sort_index()
    frames: list[pd.DataFrame] = []
    for region in REGIONS:
        series = indexed[region].astype(float)
        frame = pd.DataFrame(
            {
                "issue_time_sgt": series.index,
                "region": region,
                "horizon_hours": horizon_hours,
                "target_time_sgt": series.index + pd.Timedelta(hours=horizon_hours),
                "target_pm25_ugm3": series.shift(-horizon_hours).to_numpy(),
                "prediction_persistence": series.to_numpy(),
                "prediction_previous_day_same_hour": series.shift(24 - horizon_hours).to_numpy(),
                "prediction_shifted_rolling_median": series.rolling(
                    rolling_window_hours, min_periods=rolling_window_hours
                ).median().to_numpy(),
                "feature_source_time_max_sgt": series.index,
                "persistence_source_time_sgt": series.index,
                "previous_day_source_time_sgt": series.index
                + pd.Timedelta(hours=horizon_hours - 24),
                "rolling_window_start_time_sgt": series.index
                - pd.Timedelta(hours=rolling_window_hours - 1),
                "rolling_window_end_time_sgt": series.index,
            }
        )
        frames.append(frame)
    out = pd.concat(frames, ignore_index=True)
    out["target_after_issue"] = out["target_time_sgt"] > out["issue_time_sgt"]
    out["features_available_at_issue"] = out["feature_source_time_max_sgt"] <= out["issue_time_sgt"]
    return out


def _common_evaluation_rows(frame: pd.DataFrame) -> pd.DataFrame:
    required = ["target_pm25_ugm3", *BASELINE_COLUMNS.values()]
    return frame.dropna(subset=required).copy()


def evaluate_validation_baselines(
    wide: pd.DataFrame,
    split_manifest: dict[str, Any],
    horizons_hours: list[int],
    rolling_window_hours: int,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Evaluate baselines by validation fold, horizon and region."""
    prediction_frames: list[pd.DataFrame] = []
    metric_rows: list[dict[str, Any]] = []

    for horizon in horizons_hours:
        horizon_frame = build_horizon_baseline_frame(wide, horizon, rolling_window_hours)
        assert_no_future_feature_usage(horizon_frame)
        horizon_frame = _common_evaluation_rows(horizon_frame)
        for fold in split_manifest["validation_folds"]:
            test_start = pd.Timestamp(fold["test_start"])
            test_end = pd.Timestamp(fold["test_end"])
            fold_frame = horizon_frame[
                (horizon_frame["issue_time_sgt"] >= test_start)
                & (horizon_frame["issue_time_sgt"] <= test_end)
            ].copy()
            fold_frame["split_id"] = fold["split_id"]
            fold_frame["split_version"] = split_manifest["split_version"]
            prediction_frames.append(fold_frame)

            for region, region_frame in fold_frame.groupby("region", sort=True):
                persistence_mae = mae(
                    region_frame["target_pm25_ugm3"], region_frame["prediction_persistence"]
                )
                for baseline_name, column in BASELINE_COLUMNS.items():
                    baseline_mae = mae(region_frame["target_pm25_ugm3"], region_frame[column])
                    metric_rows.append(
                        {
                            "split_id": fold["split_id"],
                            "split_version": split_manifest["split_version"],
                            "horizon_hours": horizon,
                            "region": region,
                            "baseline": baseline_name,
                            "n": int(len(region_frame)),
                            "mae": baseline_mae,
                            "rmse": rmse(region_frame["target_pm25_ugm3"], region_frame[column]),
                            "mae_skill_vs_persistence": forecast_skill(
                                baseline_mae, persistence_mae
                            ),
                        }
                    )

    predictions = pd.concat(prediction_frames, ignore_index=True)
    by_split = pd.DataFrame(metric_rows).sort_values(
        ["horizon_hours", "region", "split_id", "baseline"]
    )
    summary_rows: list[dict[str, Any]] = []
    for (horizon, region), group in predictions.groupby(["horizon_hours", "region"], sort=True):
        persistence_mae = mae(group["target_pm25_ugm3"], group["prediction_persistence"])
        for baseline_name, column in BASELINE_COLUMNS.items():
            baseline_mae = mae(group["target_pm25_ugm3"], group[column])
            summary_rows.append(
                {
                    "split_version": split_manifest["split_version"],
                    "horizon_hours": int(horizon),
                    "region": region,
                    "baseline": baseline_name,
                    "n": int(len(group)),
                    "mae": baseline_mae,
                    "rmse": rmse(group["target_pm25_ugm3"], group[column]),
                    "mae_skill_vs_persistence": forecast_skill(baseline_mae, persistence_mae),
                }
            )
    summary = pd.DataFrame(summary_rows).sort_values(["horizon_hours", "region", "baseline"])
    holdout_start = pd.Timestamp(split_manifest["final_holdout"]["start"])
    training_target_checks: list[dict[str, Any]] = []
    for fold in split_manifest["validation_folds"]:
        train_end = pd.Timestamp(fold["train_end"])
        validation_start = pd.Timestamp(fold["test_start"])
        for horizon in horizons_hours:
            max_training_target = train_end + pd.Timedelta(hours=horizon)
            training_target_checks.append(
                {
                    "split_id": fold["split_id"],
                    "horizon_hours": int(horizon),
                    "max_training_issue_time": train_end.isoformat(),
                    "max_training_target_time": max_training_target.isoformat(),
                    "min_validation_issue_time": validation_start.isoformat(),
                    "strictly_before_validation_issue": bool(
                        max_training_target < validation_start
                    ),
                }
            )

    feature_minus_issue = (
        predictions["feature_source_time_max_sgt"] - predictions["issue_time_sgt"]
    ).dt.total_seconds() / 3600
    leakage_audit = {
        "status": "pass",
        "split_version": split_manifest["split_version"],
        "checked_rows": int(len(predictions)),
        "target_after_issue_all_rows": bool(predictions["target_after_issue"].all()),
        "features_available_at_issue_all_rows": bool(predictions["features_available_at_issue"].all()),
        "target_alignment_violation_count": int((~predictions["target_after_issue"]).sum()),
        "future_feature_violation_count": int(
            (~predictions["features_available_at_issue"]).sum()
        ),
        "max_feature_source_minus_issue_hours": float(feature_minus_issue.max()),
        "training_target_availability_checks": training_target_checks,
        "training_target_availability_all_rows": bool(
            all(item["strictly_before_validation_issue"] for item in training_target_checks)
        ),
        "sealed_holdout_start": holdout_start.isoformat(),
        "prediction_issue_rows_in_holdout": int(
            (predictions["issue_time_sgt"] >= holdout_start).sum()
        ),
        "prediction_target_rows_in_holdout": int(
            (predictions["target_time_sgt"] >= holdout_start).sum()
        ),
        "max_horizon_hours": int(max(horizons_hours)),
        "rolling_window_hours": int(rolling_window_hours),
        "rules": [
            "Persistence uses same-region PM2.5 at issue_time.",
            "Previous-day same-hour uses target_time minus 24 hours, which is before issue_time for configured horizons.",
            "Shifted rolling median uses only observations up to issue_time.",
            "Final holdout is present in the split manifest but not evaluated in Phase 2.",
        ],
    }
    if (
        not leakage_audit["target_after_issue_all_rows"]
        or not leakage_audit["features_available_at_issue_all_rows"]
        or not leakage_audit["training_target_availability_all_rows"]
        or leakage_audit["prediction_issue_rows_in_holdout"] != 0
        or leakage_audit["prediction_target_rows_in_holdout"] != 0
    ):
        leakage_audit["status"] = "fail"
    return predictions, by_split, summary, leakage_audit


def write_baseline_outputs(
    predictions: pd.DataFrame,
    by_split: pd.DataFrame,
    summary: pd.DataFrame,
    leakage_audit: dict[str, Any],
    interim_root: Path,
    reports_root: Path,
) -> dict[str, Path]:
    """Write baseline predictions, metric tables and leakage audit outputs."""
    interim_root.mkdir(parents=True, exist_ok=True)
    tables_root = reports_root / "tables"
    tables_root.mkdir(parents=True, exist_ok=True)

    predictions_out = predictions.copy()
    for column in [
        "issue_time_sgt",
        "target_time_sgt",
        "feature_source_time_max_sgt",
        "persistence_source_time_sgt",
        "previous_day_source_time_sgt",
        "rolling_window_start_time_sgt",
        "rolling_window_end_time_sgt",
    ]:
        predictions_out[column] = predictions_out[column].dt.strftime("%Y-%m-%dT%H:%M:%S%z")
    prediction_path = interim_root / "baseline_predictions_validation.csv"
    by_split_path = tables_root / "baseline_metrics_by_split.csv"
    summary_path = tables_root / "baseline_metrics_summary.csv"
    leakage_json_path = reports_root / "leakage_audit.json"
    leakage_md_path = reports_root / "leakage_audit.md"

    predictions_out.to_csv(prediction_path, index=False)
    by_split.to_csv(by_split_path, index=False)
    summary.to_csv(summary_path, index=False)
    write_json(leakage_json_path, leakage_audit)

    leakage_md = [
        "# Leakage Audit",
        "",
        f"Status: {leakage_audit['status']}",
        "",
        f"- Split version: {leakage_audit['split_version']}",
        f"- Checked rows: {leakage_audit['checked_rows']}",
        f"- Target after issue for all rows: {leakage_audit['target_after_issue_all_rows']}",
        f"- Target alignment violations: {leakage_audit['target_alignment_violation_count']}",
        f"- Features available at issue for all rows: {leakage_audit['features_available_at_issue_all_rows']}",
        f"- Future feature timestamp violations: {leakage_audit['future_feature_violation_count']}",
        f"- Maximum feature-source minus issue-time difference: {leakage_audit['max_feature_source_minus_issue_hours']} hours",
        f"- Training targets strictly before validation issue times: {leakage_audit['training_target_availability_all_rows']}",
        f"- Prediction issue rows in sealed holdout: {leakage_audit['prediction_issue_rows_in_holdout']}",
        f"- Prediction target rows in sealed holdout: {leakage_audit['prediction_target_rows_in_holdout']}",
        f"- Rolling median window: {leakage_audit['rolling_window_hours']} hours",
        "",
        "## Rules Checked",
        "",
    ]
    leakage_md.extend(f"- {rule}" for rule in leakage_audit["rules"])
    leakage_md_path.write_text("\n".join(leakage_md) + "\n", encoding="utf-8")

    return {
        "prediction_path": prediction_path,
        "by_split_path": by_split_path,
        "summary_path": summary_path,
        "leakage_json_path": leakage_json_path,
        "leakage_md_path": leakage_md_path,
    }

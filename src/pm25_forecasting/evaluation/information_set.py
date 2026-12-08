"""Forecast-origin scenarios and matched PM2.5 baseline evaluation."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from pm25_forecasting.data.historical_pm25 import REGIONS
from pm25_forecasting.evaluation.metrics import forecast_skill, mae, rmse

SCENARIO_A = "scenario_a_current_observation_available"
SCENARIO_B = "scenario_b_one_hour_observation_latency"
SCENARIO_DELAYS = {SCENARIO_A: 0, SCENARIO_B: 1}
OBSERVATION_FEATURE_FAMILIES = {
    "own_region_current",
    "own_region_lag",
    "own_region_shifted_rolling",
    "cross_region_lag",
}
BASELINES = {
    "persistence": "prediction_persistence",
    "previous_day_same_hour": "prediction_previous_day_same_hour",
    "shifted_rolling_median": "prediction_shifted_rolling_median",
}


def scenario_delay_hours(scenario: str) -> int:
    """Return the declared observation delay for a supported scenario."""
    try:
        return SCENARIO_DELAYS[scenario]
    except KeyError as exc:
        raise ValueError(f"Unknown information-set scenario: {scenario}") from exc


def assert_single_scenario(frame: pd.DataFrame) -> str:
    """Reject metric inputs that mix forecast-origin assumptions."""
    if "scenario" not in frame.columns:
        raise ValueError("Metric input lacks a scenario label")
    labels = sorted(frame["scenario"].dropna().astype(str).unique())
    if len(labels) != 1:
        raise ValueError(f"Metric input mixes scenario labels: {labels}")
    scenario_delay_hours(labels[0])
    return labels[0]


def audit_feature_manifest_cutoff(
    feature_manifest: dict[str, Any], scenario: str
) -> dict[str, Any]:
    """Audit every observation-backed feature against a scenario cutoff.

    Region identity is static and calendar values are deterministic and known in
    advance, so neither has an observation timestamp. They are counted
    separately rather than being mislabelled as PM2.5 observations at issue time.
    """
    delay = scenario_delay_hours(scenario)
    maximum_allowed_offset = -delay
    observation_features: list[dict[str, Any]] = []
    non_observation_features: list[str] = []
    violations: list[dict[str, Any]] = []

    for entry in feature_manifest.get("features", []):
        family = str(entry["feature_family"])
        name = str(entry["feature_name"])
        if family not in OBSERVATION_FEATURE_FAMILIES:
            non_observation_features.append(name)
            continue
        lag_hours = int(entry["lag_hours"])
        source_offset = -lag_hours
        audited = {
            "feature_name": name,
            "feature_family": family,
            "source_offset_hours_from_issue_time": source_offset,
            "maximum_allowed_offset_hours_from_issue_time": maximum_allowed_offset,
            "passes": source_offset <= maximum_allowed_offset,
        }
        observation_features.append(audited)
        if not audited["passes"]:
            violations.append(audited)

    current_features = [
        item
        for item in observation_features
        if item["feature_family"] == "own_region_current"
    ]
    expected_current_count = 1 if scenario == SCENARIO_A else 0
    if len(current_features) != expected_current_count:
        violations.append(
            {
                "feature_name": "own_pm25_current",
                "reason": (
                    f"Scenario requires {expected_current_count} current-own feature(s), "
                    f"found {len(current_features)}"
                ),
            }
        )

    return {
        "scenario": scenario,
        "information_delay_hours": delay,
        "observation_feature_count": len(observation_features),
        "non_observation_feature_count": len(non_observation_features),
        "non_observation_feature_rule": (
            "Region identity is static and calendar features are deterministic from "
            "the forecast origin; they have no observation timestamp."
        ),
        "latest_observation_feature_offset_hours": (
            max(
                item["source_offset_hours_from_issue_time"]
                for item in observation_features
            )
            if observation_features
            else None
        ),
        "observation_features": observation_features,
        "violation_count": len(violations),
        "violations": violations,
        "passes": not violations,
    }


def assert_feature_manifest_cutoff(
    feature_manifest: dict[str, Any], scenario: str
) -> dict[str, Any]:
    """Raise unless all observation-backed model features respect the cutoff."""
    audit = audit_feature_manifest_cutoff(feature_manifest, scenario)
    if not audit["passes"]:
        raise ValueError(
            f"Feature manifest violates {scenario} information cutoff: "
            f"{audit['violations']}"
        )
    return audit


def assert_information_cutoff(frame: pd.DataFrame) -> None:
    """Prove targets and all observation sources respect the declared cutoff."""
    required = {
        "scenario",
        "issue_time_sgt",
        "target_time_sgt",
        "horizon_hours",
        "latest_available_observation_time_sgt",
        "feature_source_time_max_sgt",
        "persistence_source_time_sgt",
    }
    missing = sorted(required.difference(frame.columns))
    if missing:
        raise ValueError(f"Information-cutoff audit missing columns: {missing}")
    scenario = assert_single_scenario(frame)
    delay = scenario_delay_hours(scenario)
    expected_cutoff = frame["issue_time_sgt"] - pd.Timedelta(hours=delay)
    if not (frame["latest_available_observation_time_sgt"] == expected_cutoff).all():
        raise ValueError("Declared latest observation time does not match the scenario")
    expected_target = frame["issue_time_sgt"] + pd.to_timedelta(
        frame["horizon_hours"], unit="h"
    )
    if not (frame["target_time_sgt"] == expected_target).all():
        raise ValueError("Target time does not equal issue time plus horizon")
    if (frame["feature_source_time_max_sgt"] > expected_cutoff).any():
        raise ValueError("A baseline observation is newer than the information cutoff")
    if not (frame["persistence_source_time_sgt"] == expected_cutoff).all():
        raise ValueError("Persistence is not aligned to the scenario information cutoff")
    for column in [
        "previous_day_source_time_sgt",
        "rolling_window_end_time_sgt",
    ]:
        if column in frame.columns and (frame[column] > expected_cutoff).any():
            raise ValueError(f"{column} is newer than the information cutoff")


def assert_metric_scenario_integrity(metrics: pd.DataFrame) -> None:
    """Prove every skill value uses persistence from the same scenario and key."""
    required = {
        "scenario",
        "model",
        "horizon_hours",
        "region",
        "fold",
        "mae",
        "mae_skill_vs_persistence",
    }
    missing = sorted(required.difference(metrics.columns))
    if missing:
        raise ValueError(f"Scenario metric audit missing columns: {missing}")
    labels = set(metrics["scenario"].dropna().astype(str).unique())
    unsupported = labels.difference(SCENARIO_DELAYS)
    if unsupported:
        raise ValueError(f"Unsupported scenario labels in fair metrics: {sorted(unsupported)}")

    keys = ["scenario", "horizon_hours", "region", "fold"]
    persistence = metrics[metrics["model"] == "persistence"]
    counts = persistence.groupby(keys, dropna=False).size()
    if counts.empty or not (counts == 1).all():
        raise ValueError("Fair metrics do not contain exactly one matched persistence row per key")
    lookup = persistence.set_index(keys)["mae"]
    for row in metrics.itertuples(index=False):
        key = (row.scenario, row.horizon_hours, row.region, row.fold)
        expected = forecast_skill(float(row.mae), float(lookup.loc[key]))
        actual = row.mae_skill_vs_persistence
        if expected is None:
            if not pd.isna(actual):
                raise ValueError("Scenario skill should be missing when persistence MAE is zero")
        elif pd.isna(actual) or not np.isclose(float(actual), expected, rtol=0, atol=1e-12):
            raise ValueError(
                "Metric skill is not aligned to persistence from the same scenario/key"
            )


def build_scenario_baseline_frame(
    wide: pd.DataFrame,
    horizon_hours: int,
    rolling_window_hours: int,
    scenario: str,
) -> pd.DataFrame:
    """Build matched baselines under one explicit observation-availability scenario."""
    delay = scenario_delay_hours(scenario)
    indexed = wide.set_index("timestamp_sgt").sort_index()
    frames: list[pd.DataFrame] = []
    for region in REGIONS:
        series = indexed[region].astype(float)
        cutoff = series.index - pd.Timedelta(hours=delay)
        previous_day_shift = 24 - horizon_hours
        rolling = series.shift(delay).rolling(
            rolling_window_hours, min_periods=rolling_window_hours
        ).median()
        previous_source = series.index + pd.Timedelta(hours=horizon_hours - 24)
        maximum_source = pd.DatetimeIndex(
            np.maximum(cutoff.asi8, previous_source.asi8), tz=cutoff.tz
        )
        frame = pd.DataFrame(
            {
                "scenario": scenario,
                "issue_time_sgt": series.index,
                "region": region,
                "horizon_hours": int(horizon_hours),
                "target_time_sgt": series.index + pd.Timedelta(hours=horizon_hours),
                "target_pm25_ugm3": series.shift(-horizon_hours).to_numpy(),
                "prediction_persistence": series.shift(delay).to_numpy(),
                "prediction_previous_day_same_hour": series.shift(
                    previous_day_shift
                ).to_numpy(),
                "prediction_shifted_rolling_median": rolling.to_numpy(),
                "latest_available_observation_time_sgt": cutoff,
                "feature_source_time_max_sgt": maximum_source,
                "persistence_source_time_sgt": cutoff,
                "previous_day_source_time_sgt": previous_source,
                "rolling_window_start_time_sgt": cutoff
                - pd.Timedelta(hours=rolling_window_hours - 1),
                "rolling_window_end_time_sgt": cutoff,
                "information_delay_hours": delay,
            }
        )
        frames.append(frame)
    output = pd.concat(frames, ignore_index=True)
    assert_information_cutoff(output)
    return output


def evaluate_scenario_baselines(
    wide: pd.DataFrame,
    split_manifest: dict[str, Any],
    horizons_hours: list[int],
    rolling_window_hours: int,
    scenario: str,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Evaluate all matched baselines by corrected fold, region, and macro average."""
    prediction_frames: list[pd.DataFrame] = []
    metric_rows: list[dict[str, Any]] = []
    holdout_start = pd.Timestamp(split_manifest["final_holdout"]["start"])
    for horizon in horizons_hours:
        horizon_frame = build_scenario_baseline_frame(
            wide, int(horizon), rolling_window_hours, scenario
        ).dropna(subset=["target_pm25_ugm3", *BASELINES.values()])
        for fold in split_manifest["validation_folds"]:
            start = pd.Timestamp(fold["test_start"])
            end = pd.Timestamp(fold["test_end"])
            fold_frame = horizon_frame[
                (horizon_frame["issue_time_sgt"] >= start)
                & (horizon_frame["issue_time_sgt"] <= end)
            ].copy()
            fold_frame["fold"] = fold["split_id"]
            fold_frame["split_version"] = split_manifest["split_version"]
            if (
                (fold_frame["issue_time_sgt"] >= holdout_start).any()
                or (fold_frame["target_time_sgt"] >= holdout_start).any()
            ):
                raise ValueError("Sealed holdout entered baseline metric inputs")
            prediction_frames.append(fold_frame)
            region_rows: list[dict[str, Any]] = []
            for region, region_frame in fold_frame.groupby("region", sort=True):
                persistence_mae = mae(
                    region_frame["target_pm25_ugm3"],
                    region_frame["prediction_persistence"],
                )
                for model, prediction_column in BASELINES.items():
                    model_mae = mae(
                        region_frame["target_pm25_ugm3"], region_frame[prediction_column]
                    )
                    row = {
                        "scenario": scenario,
                        "split_version": split_manifest["split_version"],
                        "model": model,
                        "horizon_hours": int(horizon),
                        "region": str(region),
                        "fold": fold["split_id"],
                        "n": int(len(region_frame)),
                        "mae": model_mae,
                        "rmse": rmse(
                            region_frame["target_pm25_ugm3"],
                            region_frame[prediction_column],
                        ),
                        "mae_skill_vs_persistence": forecast_skill(
                            model_mae, persistence_mae
                        ),
                        "latest_available_observation_offset_hours": -scenario_delay_hours(
                            scenario
                        ),
                        "feature_group": "scenario_matched_baseline",
                        "calendar_encoding": "none",
                        "parameter_set": "not_applicable",
                    }
                    metric_rows.append(row)
                    region_rows.append(row)
            for model in BASELINES:
                selected = [row for row in region_rows if row["model"] == model]
                persistence_macro = float(
                    np.mean(
                        [
                            row["mae"]
                            for row in region_rows
                            if row["model"] == "persistence"
                        ]
                    )
                )
                macro_mae = float(np.mean([row["mae"] for row in selected]))
                metric_rows.append(
                    {
                        **selected[0],
                        "region": "macro",
                        "n": int(sum(row["n"] for row in selected)),
                        "mae": macro_mae,
                        "rmse": float(np.mean([row["rmse"] for row in selected])),
                        "mae_skill_vs_persistence": forecast_skill(
                            macro_mae, persistence_macro
                        ),
                    }
                )
    predictions = pd.concat(prediction_frames, ignore_index=True)
    metrics = pd.DataFrame(metric_rows).sort_values(
        ["scenario", "horizon_hours", "fold", "model", "region"],
        ignore_index=True,
    )
    return predictions, metrics

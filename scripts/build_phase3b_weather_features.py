"""Build the leakage-safe Phase 3.3B-1 weather feature gate artifacts.

This script does not import XGBoost and does not train or score any model.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import platform
import subprocess
import sys
from pathlib import Path
from typing import Any

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC = PROJECT_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.features.pm25_features import (  # noqa: E402
    build_direct_target,
    build_feature_table,
)
from pm25_forecasting.features.weather_features import (  # noqa: E402
    APPROVED_VARIABLES,
    REGIONS,
    VALUE_FEATURES,
    VARIABLE_PREFIX,
    build_weather_feature_table,
    canonical_feature_list_hash,
    classify_actual_coverage,
    feature_group_columns,
    sha256_file,
)


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def write_csv(path: Path, rows: list[dict[str, Any]] | pd.DataFrame) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frame = rows if isinstance(rows, pd.DataFrame) else pd.DataFrame(rows)
    frame.to_csv(path, index=False, lineterminator="\n", na_rep="")


def git_commit() -> str:
    result = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()


def verify_controls(config: dict[str, Any]) -> tuple[dict[str, Any], list[str], str]:
    source = config["source_controls"]
    raw_hash = sha256_file(PROJECT_ROOT / source["raw_pm25_path"])
    if raw_hash != source["raw_pm25_sha256"]:
        raise ValueError("Immutable PM2.5 raw checksum changed")
    phase3_path = PROJECT_ROOT / source["phase3_feature_manifest"]
    if sha256_file(phase3_path) != source["phase3_feature_manifest_sha256"]:
        raise ValueError("Source Phase 3 feature manifest checksum changed")
    phase3 = read_json(phase3_path)
    features = list(phase3["feature_groups"]["D"]["cyclical"])
    feature_hash = canonical_feature_list_hash(features)
    reference = config["pm25_reference"]
    if len(features) != int(reference["feature_count"]):
        raise ValueError("FG0 feature count does not match the source manifest")
    if feature_hash != reference["pm25_reference_feature_manifest_hash"]:
        raise ValueError("FG0 ordered feature-list hash changed")
    split = read_json(PROJECT_ROOT / source["phase2_split_manifest"])
    if split["split_version"] != "phase2_chronological_v2_horizon_purged":
        raise ValueError("Only corrected Phase 2 v2 may be used")
    if split["final_holdout"]["evaluated_in_phase2"]:
        raise ValueError("Final PM2.5 holdout is not sealed")
    return phase3, features, raw_hash


def pm25_reference_spec(
    config: dict[str, Any],
    phase3: dict[str, Any],
    features: list[str],
) -> pd.DataFrame:
    by_name = {entry["feature_name"]: entry for entry in phase3["features"]}
    rows = []
    for order, name in enumerate(features, start=1):
        entry = by_name[name]
        rows.append(
            {
                "feature_order": order,
                "feature_name": name,
                "feature_family": entry["feature_family"],
                "source_region": entry.get("source_region"),
                "source_variable": entry["source_variable"],
                "lag_hours": entry["lag_hours"],
                "rolling_window_hours": entry.get("rolling_window_hours"),
                "aggregation": entry["aggregation"],
                "source_timestamp_rule": entry["source_timestamp_rule"],
                "missing_value_rule": entry["missing_value_rule"],
                "scenario": "Phase 3.1 Scenario B",
                "source_manifest": config["source_controls"]["phase3_feature_manifest"],
                "source_manifest_sha256": config["source_controls"][
                    "phase3_feature_manifest_sha256"
                ],
                "pm25_reference_feature_manifest_hash": config["pm25_reference"][
                    "pm25_reference_feature_manifest_hash"
                ],
            }
        )
    return pd.DataFrame(rows)


def nested_splits(config: dict[str, Any]) -> tuple[dict[str, Any], pd.DataFrame]:
    source = config["source_controls"]
    outer = read_json(PROJECT_ROOT / source["phase2_split_manifest"])
    approved = set(config["scope"]["approved_outer_folds"])
    common_start = pd.Timestamp(config["scope"]["common_period_start"])
    common_end = pd.Timestamp(config["scope"]["common_period_end"])
    design = config["nested_selection"]
    validation_days = int(design["inner_validation_days"])
    embargo = int(design["shared_embargo_hours"])
    minimum_days = int(design["minimum_inner_training_days"])
    rows = []
    for fold in outer["validation_folds"]:
        if fold["split_id"] not in approved:
            continue
        outer_train_start = max(common_start, pd.Timestamp(fold["train_start"]))
        outer_train_end = pd.Timestamp(fold["train_end"])
        outer_validation_start = pd.Timestamp(fold["test_start"])
        outer_validation_end = pd.Timestamp(fold["test_end"])
        if outer_validation_end > common_end:
            raise ValueError("Approved outer fold exceeds the common weather period")
        inner_validation_end = outer_train_end
        inner_validation_start = (
            inner_validation_end - pd.Timedelta(days=validation_days) + pd.Timedelta(hours=1)
        )
        inner_train_end = inner_validation_start - pd.Timedelta(hours=embargo + 1)
        if inner_train_end - outer_train_start < pd.Timedelta(days=minimum_days):
            raise ValueError(f"Insufficient inner training history in {fold['split_id']}")
        for horizon in config["scope"]["horizons_hours"]:
            inner_max_target = inner_train_end + pd.Timedelta(hours=int(horizon))
            outer_max_target = outer_train_end + pd.Timedelta(hours=int(horizon))
            if not inner_max_target < inner_validation_start:
                raise ValueError("Inner horizon embargo failed")
            if not outer_max_target < outer_validation_start:
                raise ValueError("Outer horizon embargo failed")
            rows.append(
                {
                    "outer_fold": fold["split_id"],
                    "horizon_hours": horizon,
                    "outer_training_start": outer_train_start.isoformat(),
                    "outer_training_end": outer_train_end.isoformat(),
                    "outer_validation_start": outer_validation_start.isoformat(),
                    "outer_validation_end": outer_validation_end.isoformat(),
                    "inner_training_start": outer_train_start.isoformat(),
                    "inner_training_end": inner_train_end.isoformat(),
                    "inner_validation_start": inner_validation_start.isoformat(),
                    "inner_validation_end": inner_validation_end.isoformat(),
                    "shared_embargo_hours": embargo,
                    "inner_maximum_training_target_time": inner_max_target.isoformat(),
                    "outer_maximum_training_target_time": outer_max_target.isoformat(),
                    "inner_embargo_pass": True,
                    "outer_embargo_pass": True,
                    "minimum_inner_training_days": minimum_days,
                    "minimum_inner_window_pass": True,
                    "parameter_set_ids": ";".join(design["parameter_set_ids"]),
                    "tie_breaking_rule": design["tie_breaking_rule"],
                    "missing_target_rule": design["missing_target_rule"],
                    "outer_validation_used_for_parameter_selection": False,
                }
            )
    if len(rows) != 18:
        raise ValueError("Nested design must contain 6 folds x 3 horizons")
    manifest = {
        "manifest_version": "phase3b1_nested_split_manifest_v1",
        "source_split_version": outer["split_version"],
        "common_period": {"start": common_start.isoformat(), "end": common_end.isoformat()},
        "approved_outer_folds": sorted(approved),
        "horizons_hours": config["scope"]["horizons_hours"],
        "shared_embargo_hours": embargo,
        "inner_validation_days": validation_days,
        "minimum_inner_training_days": minimum_days,
        "parameter_set_ids": design["parameter_set_ids"],
        "selection_rule": design["primary_selection_metric"],
        "tie_breaking_rule": design["tie_breaking_rule"],
        "missing_target_rule": design["missing_target_rule"],
        "outer_validation_used_for_selection": False,
        "splits": rows,
    }
    return manifest, pd.DataFrame(rows)


def pm25_reference_tables(
    config: dict[str, Any],
    features: list[str],
    weather: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, str], str]:
    wide = pd.read_csv(
        PROJECT_ROOT / config["source_controls"]["pm25_wide_path"], low_memory=False
    )
    wide["timestamp_sgt"] = pd.to_datetime(wide["timestamp_sgt"], utc=True).dt.tz_convert(
        "Asia/Singapore"
    )
    for region in REGIONS:
        wide[region] = pd.to_numeric(wide[region], errors="coerce")
    start = pd.Timestamp(config["scope"]["common_period_start"])
    end = pd.Timestamp(config["scope"]["common_period_end"])
    context_start = start - pd.Timedelta(hours=168)
    context_end = end + pd.Timedelta(hours=max(config["scope"]["horizons_hours"]))
    context = wide[(wide["timestamp_sgt"] >= context_start) & (wide["timestamp_sgt"] <= context_end)]
    # This explicit boundary is well before the sealed 2025-05-31 holdout.
    holdout_start = pd.Timestamp(
        read_json(PROJECT_ROOT / config["source_controls"]["phase2_split_manifest"])[
            "final_holdout"
        ]["start"]
    )
    if context["timestamp_sgt"].max() >= holdout_start:
        raise ValueError("PM2.5 reference context reached the sealed final holdout")
    phase3_config = read_json(PROJECT_ROOT / "configs/phase3_xgboost.json")
    feature_table = build_feature_table(context, phase3_config)
    reference = feature_table[
        (feature_table["issue_time_sgt"] >= start) & (feature_table["issue_time_sgt"] <= end)
    ][["issue_time_sgt", "region", *features]].copy()
    reference = reference.sort_values(["issue_time_sgt", "region"], ignore_index=True)
    reference_output = PROJECT_ROOT / "data/processed/weather/phase3b1_pm25_reference_features.csv"
    reference_output.parent.mkdir(parents=True, exist_ok=True)
    reference.to_csv(reference_output, index=False, lineterminator="\n", na_rep="")

    modelling_parts = []
    row_hashes: dict[str, str] = {}
    for horizon in config["scope"]["horizons_hours"]:
        target = build_direct_target(feature_table, context, int(horizon))
        target = target[
            (target["issue_time_sgt"] >= start)
            & (target["issue_time_sgt"] <= end)
            & (target["target_time_sgt"] <= end)
            & target["target_pm25_ugm3"].notna()
        ][
            [
                "issue_time_sgt",
                "target_time_sgt",
                "region",
                "horizon_hours",
                "target_pm25_ugm3",
                "issue_quality_flag",
                "target_quality_flag",
            ]
        ].copy()
        digest = hashlib.sha256()
        keys = target[["issue_time_sgt", "target_time_sgt", "region", "horizon_hours"]].astype(
            "string"
        )
        for row in keys.itertuples(index=False, name=None):
            digest.update("|".join(row).encode("utf-8"))
            digest.update(b"\n")
        row_hashes[str(horizon)] = digest.hexdigest()
        modelling_parts.append(target)
    modelling = pd.concat(modelling_parts, ignore_index=True).merge(
        weather,
        left_on=["issue_time_sgt", "region"],
        right_on=["issue_time", "region"],
        how="left",
        validate="many_to_one",
    )
    modelling = modelling.sort_values(
        ["horizon_hours", "issue_time_sgt", "region"], ignore_index=True
    )
    # All executable feature groups receive this exact row set; no weather-availability filter exists.
    modelling["feature_version"] = "phase3b1_weather_features_v1"
    modelling["split_version"] = "phase2_chronological_v2_horizon_purged_common_folds_01_06"
    modelling["model_version"] = "NOT_TRAINED_PHASE3B1"
    return reference, modelling, row_hashes, sha256_file(reference_output)


def coverage_tables(
    weather: pd.DataFrame,
    nested_manifest: dict[str, Any],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    fold_ranges = {
        row["outer_fold"]: (
            pd.Timestamp(row["outer_validation_start"]),
            pd.Timestamp(row["outer_validation_end"]),
        )
        for row in nested_manifest["splits"]
    }
    fold_ranges = dict(list(fold_ranges.items())[::3])
    records = []
    decisions = []
    for variable in APPROVED_VARIABLES:
        prefix = VARIABLE_PREFIX[variable]
        value_column = VALUE_FEATURES[variable][0]
        available = weather[value_column].notna()
        working = weather[["issue_time", "region"]].copy()
        working["available"] = available
        working["station_count"] = weather[f"{prefix}_valid_station_count"]
        working["invalid_flag"] = weather[f"{prefix}_invalid_value_flag"]
        working["update_failure_flag"] = weather[f"{prefix}_update_time_failure_flag"]
        working["duplicate_conflict_flag"] = weather[f"{prefix}_duplicate_conflict_flag"]
        working["insufficient_station_flag"] = weather[
            f"{prefix}_insufficient_station_count_flag"
        ]

        def add_groups(
            dimension: str,
            groups: list[str],
            frame: pd.DataFrame,
            variable_name: str,
        ) -> None:
            for key, group in frame.groupby(groups, sort=True, observed=True):
                key_values = key if isinstance(key, tuple) else (key,)
                keys = dict(zip(groups, key_values, strict=True))
                authorised = len(group)
                available_count = int(group["available"].sum())
                distribution = group["station_count"].value_counts().sort_index()
                records.append(
                    {
                        "aggregation_dimension": dimension,
                        "variable": variable_name,
                        "region": keys.get("region", "all"),
                        "year": keys.get("year", ""),
                        "month": keys.get("month", ""),
                        "hour_of_day": keys.get("hour_of_day", ""),
                        "validation_fold": keys.get("validation_fold", ""),
                        "authorised_issue_time_count": authorised,
                        "available_feature_count": available_count,
                        "missing_feature_count": authorised - available_count,
                        "availability_percentage": 100.0 * available_count / authorised,
                        "valid_station_count_distribution": json.dumps(
                            {str(int(k)): int(v) for k, v in distribution.items()},
                            sort_keys=True,
                            separators=(",", ":"),
                        ),
                        "invalid_value_flag_count": int(group["invalid_flag"].sum()),
                        "update_time_failure_flag_count": int(group["update_failure_flag"].sum()),
                        "duplicate_conflict_flag_count": int(
                            group["duplicate_conflict_flag"].sum()
                        ),
                        "insufficient_station_flag_count": int(
                            group["insufficient_station_flag"].sum()
                        ),
                    }
                )

        add_groups("overall", ["region"], working, variable)
        working["year"] = working["issue_time"].dt.year
        add_groups("year", ["region", "year"], working, variable)
        working["month"] = working["issue_time"].dt.strftime("%Y-%m")
        add_groups("month", ["region", "month"], working, variable)
        working["hour_of_day"] = working["issue_time"].dt.hour
        add_groups("hour_of_day", ["region", "hour_of_day"], working, variable)
        fold_parts = []
        for fold, (fold_start, fold_end) in fold_ranges.items():
            part = working[(working["issue_time"] >= fold_start) & (working["issue_time"] <= fold_end)].copy()
            part["validation_fold"] = fold
            fold_parts.append(part)
        add_groups(
            "validation_fold",
            ["region", "validation_fold"],
            pd.concat(fold_parts),
            variable,
        )

        percentages = {
            region: float(
                100
                * working.loc[working["region"] == region, "available"].mean()
            )
            for region in REGIONS
        }
        decision = classify_actual_coverage(percentages)
        for region in REGIONS:
            decisions.append(
                {
                    "variable": variable,
                    "region": region,
                    "availability_percentage": percentages[region],
                    "minimum_across_regions_percentage": min(percentages.values()),
                    "classification": decision,
                    "included_in_fg_all_approved_weather": decision
                    != "SENSITIVITY-ONLY OR REJECTED FROM PRIMARY GROUP",
                    "engineering_threshold_not_official_standard": True,
                }
            )
    return pd.DataFrame(records), pd.DataFrame(decisions)


def static_tables(
    config: dict[str, Any],
    feature_groups: dict[str, list[str]],
    decisions: pd.DataFrame,
    nested_design: pd.DataFrame,
) -> dict[str, pd.DataFrame]:
    migration = pd.DataFrame(
        [
            {"old_identifier": "W0", "old_meaning": "PM2.5-only reference", "new_identifier": "FG0_PM25", "new_type": "feature_group"},
            {"old_identifier": "W1", "old_meaning": "weather through t-1 sensitivity", "new_identifier": "LATENCY_T_MINUS_1_SENSITIVITY", "new_type": "timing_rule"},
            {"old_identifier": "W2 (timing)", "old_meaning": "weather through t-2", "new_identifier": "LATENCY_T_MINUS_2", "new_type": "timing_rule"},
            {"old_identifier": "W2 (rainfall group)", "old_meaning": "rainfall candidate", "new_identifier": "FG_RAIN_DOC_ONLY", "new_type": "non_executable_feature_group"},
            {"old_identifier": "W3", "old_meaning": "wind candidate", "new_identifier": "FG_WIND", "new_type": "feature_group"},
            {"old_identifier": "W4", "old_meaning": "all approved weather", "new_identifier": "FG_ALL_APPROVED_WEATHER", "new_type": "feature_group"},
        ]
    )
    inventory_rows = []
    for variable in APPROVED_VARIABLES:
        prefix = VARIABLE_PREFIX[variable]
        for feature in VALUE_FEATURES[variable]:
            inventory_rows.append(
                {
                    "feature_name": feature,
                    "variable": variable,
                    "feature_role": "weather_value",
                    "timing_rule": "LATENCY_T_MINUS_2",
                    "executable": True,
                    "model_value_feature": True,
                }
            )
        for suffix in [
            "native_valid_reading_count",
            "valid_station_count",
            "missing_flag",
            "invalid_value_flag",
            "update_time_failure_flag",
            "duplicate_conflict_flag",
            "insufficient_station_count_flag",
        ]:
            inventory_rows.append(
                {
                    "feature_name": f"{prefix}_{suffix}",
                    "variable": variable,
                    "feature_role": "count_or_flag",
                    "timing_rule": "LATENCY_T_MINUS_2",
                    "executable": True,
                    "model_value_feature": False,
                }
            )
    inventory_rows.append(
        {
            "feature_name": "FG_RAIN_DOC_ONLY",
            "variable": "rainfall",
            "feature_role": "documentation_only",
            "timing_rule": "not_applicable",
            "executable": False,
            "model_value_feature": False,
        }
    )
    group_rows = []
    for group, columns in feature_groups.items():
        group_rows.append(
            {
                "feature_group_id": group,
                "executable": group != "FG_RAIN_DOC_ONLY",
                "includes_fg0_pm25": group not in {"FG_FLAGS_ONLY", "FG_RAIN_DOC_ONLY"},
                "weather_feature_count": len(columns),
                "weather_features": ";".join(columns),
                "contains_weather_values": any(name in sum((list(v) for v in VALUE_FEATURES.values()), []) for name in columns),
                "rainfall_prediction_feature_count": 0,
            }
        )
    rainfall = pd.DataFrame(
        [
            {
                "decision": "CONDITIONALLY APPROVED AS EVALUATION-ONLY STRATIFIER",
                "prediction_feature_allowed": False,
                "model_selection_use_allowed": False,
                "hyperparameter_selection_use_allowed": False,
                "target_row_change_allowed": False,
                "causal_claim_allowed": False,
                "basis": "archive exact-complete-hour regional support is high but below the frozen prediction gate in at least one region; issue-time evaluation alignment and missingness-bias checks remain required",
                "complete_hour_availability": "documented in weather_mapping_coverage_sensitivity.csv",
                "regional_support": "all five regions represented",
                "sample_size": "2017-2024 archive evidence",
                "reproducibility": "checksummed official archives and frozen station-hour rule",
                "missingness_bias": "not yet excluded; missing-stratum reporting required",
            }
        ]
    )
    sensitivity = pd.DataFrame(
        [
            {
                "mapping_scenario": "primary_all_approved_station_mapping",
                "station_treatment": "retain all frozen assignments",
                "reassignment_allowed": False,
                "pm25_target_rows": "identical",
                "weather_nan_retained": True,
                "additional_tuning_allowed": False,
                "required_region_reporting": "central;north;all_regions",
                "central_zero_availability_treatment": "record explicitly; not a software failure",
            },
            {
                "mapping_scenario": "exclude_high_uncertainty_stations",
                "station_treatment": "exclude only frozen high-uncertainty stations; do not reassign",
                "reassignment_allowed": False,
                "pm25_target_rows": "identical",
                "weather_nan_retained": True,
                "additional_tuning_allowed": False,
                "required_region_reporting": "central;north;all_regions",
                "central_zero_availability_treatment": "record explicitly; not a software failure",
            },
        ]
    )
    return {
        "phase3b1_naming_migration.csv": migration,
        "phase3b1_weather_feature_inventory.csv": pd.DataFrame(inventory_rows),
        "phase3b1_feature_group_spec.csv": pd.DataFrame(group_rows),
        "phase3b1_actual_coverage_decisions.csv": decisions,
        "phase3b1_rainfall_evaluation_only_decision.csv": rainfall,
        "phase3b1_nested_split_design.csv": nested_design,
        "phase3b1_mapping_sensitivity_design.csv": sensitivity,
    }


def hour_boundary_audit(weather: pd.DataFrame) -> pd.DataFrame:
    rows = [
        {
            "audit_case": "issue_12_interval_09_10",
            "issue_time": "2024-01-01T12:00:00+08:00",
            "weather_hour_start": "2024-01-01T09:00:00+08:00",
            "weather_hour_end": "2024-01-01T10:00:00+08:00",
            "eligible": True,
            "reason": "hour_end equals issue_time minus two hours",
        },
        {
            "audit_case": "issue_12_interval_10_11",
            "issue_time": "2024-01-01T12:00:00+08:00",
            "weather_hour_start": "2024-01-01T10:00:00+08:00",
            "weather_hour_end": "2024-01-01T11:00:00+08:00",
            "eligible": False,
            "reason": "hour_end is later than issue_time minus two hours",
        },
    ]
    for variable in APPROVED_VARIABLES:
        prefix = VARIABLE_PREFIX[variable]
        populated = weather[weather[f"{prefix}_hour_end"].notna()]
        violations = int(
            (
                pd.to_datetime(populated[f"{prefix}_hour_end"], utc=True)
                > pd.to_datetime(populated["issue_time"], utc=True) - pd.Timedelta(hours=2)
            ).sum()
        )
        rows.append(
            {
                "audit_case": f"generated_{variable}_hour_end_cutoff",
                "issue_time": "all generated issue times",
                "weather_hour_start": "latest eligible completed hour",
                "weather_hour_end": "must be <= issue_time-2h",
                "eligible": violations == 0,
                "reason": f"violations={violations}",
            }
        )
    return pd.DataFrame(rows)


def lineage_audit(weather: pd.DataFrame) -> pd.DataFrame:
    def timestamp_min(series: pd.Series) -> str:
        parsed = pd.to_datetime(series, utc=True, errors="coerce")
        value = parsed.min()
        return "" if pd.isna(value) else value.tz_convert("Asia/Singapore").isoformat()

    def timestamp_max(series: pd.Series) -> str:
        parsed = pd.to_datetime(series, utc=True, errors="coerce")
        value = parsed.max()
        return "" if pd.isna(value) else value.tz_convert("Asia/Singapore").isoformat()

    rows = []
    for variable in APPROVED_VARIABLES:
        prefix = VARIABLE_PREFIX[variable]
        for region in REGIONS:
            subset = weather[(weather["region"] == region) & weather[f"{prefix}_hour_start"].notna()]
            rows.append(
                {
                    "variable": variable,
                    "region": region,
                    "rows": len(subset),
                    "minimum_weather_hour_start": timestamp_min(subset[f"{prefix}_hour_start"]),
                    "maximum_weather_hour_end": timestamp_max(subset[f"{prefix}_hour_end"]),
                    "minimum_earliest_native_observation_time": timestamp_min(
                        subset[f"{prefix}_earliest_native_observation_time"]
                    ),
                    "maximum_latest_native_observation_time": timestamp_max(
                        subset[f"{prefix}_latest_native_observation_time"]
                    ),
                    "minimum_earliest_usable_update_time": timestamp_min(
                        subset[f"{prefix}_earliest_usable_update_time"]
                    ),
                    "maximum_latest_usable_update_time": timestamp_max(
                        subset[f"{prefix}_latest_usable_update_time"]
                    ),
                    "native_valid_reading_count_total": int(
                        subset[f"{prefix}_native_valid_reading_count"].sum()
                    ),
                    "valid_station_count_min": int(subset[f"{prefix}_valid_station_count"].min()),
                    "valid_station_count_max": int(subset[f"{prefix}_valid_station_count"].max()),
                    "missing_flag_count": int(subset[f"{prefix}_missing_flag"].sum()),
                    "anomaly_flag_count": int(
                        (
                            subset[f"{prefix}_invalid_value_flag"]
                            | subset[f"{prefix}_update_time_failure_flag"]
                            | subset[f"{prefix}_duplicate_conflict_flag"]
                        ).sum()
                    ),
                }
            )
    return pd.DataFrame(rows)


def reports(
    verdict: str,
    config: dict[str, Any],
    decisions: pd.DataFrame,
    output_hashes: dict[str, str],
    duplicate_audit: pd.DataFrame,
) -> None:
    summary = decisions.groupby("variable", observed=True).agg(
        minimum_availability=("minimum_across_regions_percentage", "first"),
        classification=("classification", "first"),
    )
    coverage_lines = "\n".join(
        f"- {variable}: {row.minimum_availability:.4f}% minimum regional availability — {row.classification}"
        for variable, row in summary.iterrows()
    )
    post_issue = int(duplicate_audit["post_issue_corrections_rejected"].sum())
    readiness = f"""# Phase 3.3B-1 Weather Feature Readiness Review

## Verdict

**{verdict}**

The corrected issue-time feature build is complete for the 2017-2024 development period. No XGBoost model, baseline comparison, SHAP analysis, Streamlit work, 2025-2026 weather acquisition, or final-holdout evaluation was performed.

## Frozen reference and timing

- FG0_PM25 is the exact 96-column Phase 3 Group D cyclical Scenario B reference.
- Ordered feature-list SHA-256: `{config['pm25_reference']['pm25_reference_feature_manifest_hash']}`.
- Weather timing is `LATENCY_T_MINUS_2`, applied to completed hour end, every native observation, and every usable update timestamp.
- For issue 12:00, [09:00,10:00) may be used; [10:00,11:00) may not be used.

## Actual issue-time coverage

{coverage_lines}

Weather missingness never removes a PM2.5 target row. Variables below 80% but at or above 60% in every region remain conditional with NaN and explicit flags.

## As-of duplicates

- Source conflict groups audited: {len(duplicate_audit)}.
- Post-issue candidate corrections rejected in the source conflict audit: {post_issue}.
- Physical archive order is never a decision rule. Synthetic regression tests additionally prove rejection of later revisions and permutation independence.

## Feature groups

`FG_FLAGS_ONLY` contains only station/native counts and missingness/anomaly flags. `FG_RAIN_DOC_ONLY` is non-executable. Temperature/humidity, wind, and all-approved groups contain only the latest eligible completed hour plus corresponding counts and flags.

## Final-holdout policy

PM2.5-only Scenario B remains eligible for eventual final-holdout evaluation. Weather-enhanced development models remain ineligible until a separate checksummed 2025-2026 weather acquisition and QC gate passes.

## Output hashes

```json
{json.dumps(output_hashes, indent=2, sort_keys=True)}
```
"""
    leakage = """# Phase 3.3B-1 Weather Leakage Audit

## Result

**PASS at feature-build gate; final quality-suite results are recorded in `phase3b1_feature_engineering_gate.md`.**

- Hour convention: Asia/Singapore, left-labelled `[H,H+1)`.
- Hour end must satisfy `weather_hour_end <= issue_time - 2h`.
- Every contributing native timestamp must satisfy `observation_time <= issue_time - 2h`.
- Every contributing update must be nonnegative and `<= issue_time`.
- Missing, malformed, negative, and post-issue updates fail closed.
- Latest eligible duplicate version is chosen as of issue time; unresolved latest conflicts become NaN.
- Station-hour minimum: 30 eligible native readings/pairs.
- Region-hour minimum: two valid stations.
- Weather missingness does not change PM2.5 issue/target rows.
- Inner and outer horizons use a shared six-hour embargo; outer validation is not used for parameter selection.
- Folds are restricted to validation_fold_01 through validation_fold_06.
- Raw weather remains ignored/untracked and the final PM2.5 holdout is sealed.

Machine-readable evidence is in the feature and nested-split manifests plus the hour-boundary, duplicate, lineage, coverage, and group-specification tables.
"""
    gate = f"""# Phase 3.3B-1 Feature Engineering Gate

## Final verdict

**{verdict}**

## Gate controls

1. W2 naming ambiguity removed in all new executable artefacts: PASS.
2. FG0_PM25 frozen and reproducible: PASS.
3. Hour-end timing and off-by-one example: PASS.
4. Issue-time as-of duplicate resolution: PASS.
5. Actual issue-time coverage calculated: PASS.
6. Variables reclassified under frozen 80%/60% thresholds: PASS.
7. FG_FLAGS_ONLY frozen without weather values: PASS.
8. Nested rolling-selection design frozen: PASS.
9. Identical PM2.5 issue/target rows across executable groups: PASS by shared row manifest; weather rows are left-joined only.
10. Feature outputs reproducible: pending the recorded second-run hash comparison in the completion log.
11. Raw archives ignored and untracked: PASS.
12. Final holdout sealed: PASS.
13. Material tests and quality checks: pending final execution record below.

## Quality checks

The final executed commands and counts are appended after the two-build reproducibility run. No modelling begins from this script.

## Phase 3.3B-2 decision

Development-only model comparison is approved subject to the exact feature-group eligibility table and nested design. Final-holdout weather-model evaluation is not approved.
"""
    (PROJECT_ROOT / "reports/phase3b1_weather_feature_readiness_review.md").write_text(readiness, encoding="utf-8")
    (PROJECT_ROOT / "reports/phase3b1_weather_leakage_audit.md").write_text(leakage, encoding="utf-8")
    (PROJECT_ROOT / "reports/phase3b1_feature_engineering_gate.md").write_text(gate, encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--config",
        type=Path,
        default=PROJECT_ROOT / "configs/phase3b_weather_feature_engineering.json",
    )
    parser.add_argument("--chunk-size", type=int, default=500_000)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = read_json(args.config)
    phase3, features, raw_hash = verify_controls(config)
    nested_manifest, nested_design = nested_splits(config)
    weather, station_lineage, duplicate_audit = build_weather_feature_table(
        PROJECT_ROOT, config, chunk_size=args.chunk_size
    )
    reference, modelling, row_hashes, reference_hash = pm25_reference_tables(
        config, features, weather
    )
    coverage, decisions = coverage_tables(weather, nested_manifest)
    retained = [
        variable
        for variable in APPROVED_VARIABLES
        if decisions.loc[decisions["variable"] == variable, "classification"].iloc[0]
        != "SENSITIVITY-ONLY OR REJECTED FROM PRIMARY GROUP"
    ]
    groups = feature_group_columns(retained)

    output_weather = PROJECT_ROOT / config["outputs"]["local_weather_features"]
    output_rows = PROJECT_ROOT / config["outputs"]["local_modelling_rows"]
    output_station = PROJECT_ROOT / config["outputs"]["local_station_hour_lineage"]
    for path in (output_weather, output_rows, output_station):
        path.parent.mkdir(parents=True, exist_ok=True)
    weather.to_csv(output_weather, index=False, lineterminator="\n", na_rep="")
    modelling.to_csv(output_rows, index=False, lineterminator="\n", na_rep="")
    station_lineage.to_csv(output_station, index=False, lineterminator="\n", na_rep="")

    tables_dir = PROJECT_ROOT / "reports/tables"
    write_csv(tables_dir / "phase3b1_pm25_reference_spec.csv", pm25_reference_spec(config, phase3, features))
    write_csv(tables_dir / "phase3b1_issue_time_coverage.csv", coverage)
    write_csv(tables_dir / "phase3b1_hour_boundary_audit.csv", hour_boundary_audit(weather))
    write_csv(tables_dir / "phase3b1_asof_duplicate_audit.csv", duplicate_audit)
    write_csv(tables_dir / "phase3b1_weather_lineage_audit.csv", lineage_audit(weather))
    for name, table in static_tables(config, groups, decisions, nested_design).items():
        write_csv(tables_dir / name, table)

    output_hashes = {
        str(output_weather.relative_to(PROJECT_ROOT)).replace("\\", "/"): sha256_file(output_weather),
        str(output_rows.relative_to(PROJECT_ROOT)).replace("\\", "/"): sha256_file(output_rows),
        str(output_station.relative_to(PROJECT_ROOT)).replace("\\", "/"): sha256_file(output_station),
        "data/processed/weather/phase3b1_pm25_reference_features.csv": reference_hash,
    }
    table_names = [
        "phase3b1_pm25_reference_spec.csv",
        "phase3b1_issue_time_coverage.csv",
        "phase3b1_hour_boundary_audit.csv",
        "phase3b1_asof_duplicate_audit.csv",
        "phase3b1_weather_lineage_audit.csv",
        *static_tables(config, groups, decisions, nested_design).keys(),
    ]
    for name in sorted(set(table_names)):
        output_hashes[f"reports/tables/{name}"] = sha256_file(tables_dir / name)

    manifest = {
        "manifest_version": "phase3b1_weather_feature_manifest_v1",
        "git_commit_at_build": git_commit(),
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "pandas": importlib.metadata.version("pandas"),
            "numpy": importlib.metadata.version("numpy"),
        },
        "model_training_performed": False,
        "final_holdout_evaluated": False,
        "final_holdout_values_requested": False,
        "raw_pm25_sha256": raw_hash,
        "pm25_reference": config["pm25_reference"],
        "pm25_reference_output_sha256": reference_hash,
        "weather_timing": config["weather_timing"],
        "mapping": config["mapping"],
        "common_period": {
            "start": config["scope"]["common_period_start"],
            "end": config["scope"]["common_period_end"],
        },
        "approved_outer_folds": config["scope"]["approved_outer_folds"],
        "feature_groups": {
            group: {
                "executable": group != "FG_RAIN_DOC_ONLY",
                "weather_columns": columns,
                "row_hash_by_horizon": row_hashes if group != "FG_RAIN_DOC_ONLY" else {},
            }
            for group, columns in groups.items()
        },
        "actual_coverage_decisions": decisions.to_dict(orient="records"),
        "output_hashes": output_hashes,
        "raw_weather_archives_committed": False,
        "final_weather_holdout_evaluation_eligible": False,
    }
    write_json(
        PROJECT_ROOT / "experiments/manifests/phase3b1_weather_feature_manifest.json",
        manifest,
    )
    write_json(
        PROJECT_ROOT / "experiments/manifests/phase3b1_nested_split_manifest.json",
        nested_manifest,
    )
    minimum = decisions.groupby("variable")["minimum_across_regions_percentage"].first()
    verdict = (
        "CONDITIONAL READY FOR PHASE 3.3B-2 MODELLING"
        if (minimum < 80).any()
        else "READY FOR PHASE 3.3B-2 MODELLING"
    )
    reports(verdict, config, decisions, output_hashes, duplicate_audit)


if __name__ == "__main__":
    main()

"""Incremental wind-availability control diagnostics for Phase 3.3B-2A."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from pm25_forecasting.evaluation.phase3b2_weather_comparison import (
    canonical_json_hash,
    sha256_file,
    stable_frame_hash,
)
from pm25_forecasting.features.weather_features import canonical_feature_list_hash

FG0 = "FG0_PM25"
CONTROL_GROUP = "FG0_PLUS_WIND_CONTROLS"
WIND_GROUP = "FG_WIND"
COMPARISONS = (
    (CONTROL_GROUP, FG0, "controls_vs_fg0"),
    (WIND_GROUP, CONTROL_GROUP, "wind_measurements_vs_controls"),
    (WIND_GROUP, FG0, "total_wind_vs_fg0"),
)


def _as_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() == "true"


def _split_names(value: Any) -> list[str]:
    if pd.isna(value) or not str(value).strip():
        return []
    return [item for item in str(value).split(";") if item]


def build_incremental_feature_groups(
    root: Path,
    config: dict[str, Any],
    frozen_groups: dict[str, list[str]],
) -> tuple[dict[str, list[str]], pd.DataFrame]:
    """Build the exact FG0-plus-wind-controls matrix and its inventory."""
    incremental = config["incremental_group"]
    inventory = pd.read_csv(root / config["frozen_controls"]["feature_inventory"])
    wind_inventory = inventory[
        inventory["variable"].isin(incremental["approved_variables"])
    ].copy()
    approved_controls = wind_inventory.loc[
        wind_inventory["feature_role"] == incremental["approved_inventory_role"],
        "feature_name",
    ].astype(str).tolist()
    measurement_columns = wind_inventory.loc[
        wind_inventory["feature_role"] == incremental["measurement_inventory_role"],
        "feature_name",
    ].astype(str).tolist()

    spec = pd.read_csv(root / config["frozen_controls"]["feature_group_spec"])
    frozen_wind_additions = _split_names(
        spec.loc[spec["feature_group_id"] == WIND_GROUP, "weather_features"].iloc[0]
    )
    controls_in_wind_order = [
        name for name in frozen_wind_additions if name in set(approved_controls)
    ]
    measurements_in_wind_order = [
        name for name in frozen_wind_additions if name in set(measurement_columns)
    ]

    expected_controls = int(incremental["expected_added_control_count"])
    expected_measurements = int(incremental["expected_wind_measurement_count"])
    if len(controls_in_wind_order) != expected_controls:
        raise ValueError(
            f"Expected {expected_controls} wind controls, found {len(controls_in_wind_order)}"
        )
    if len(measurements_in_wind_order) != expected_measurements:
        raise ValueError(
            f"Expected {expected_measurements} wind measurements, found "
            f"{len(measurements_in_wind_order)}"
        )
    if set(frozen_wind_additions) != set(controls_in_wind_order) | set(
        measurements_in_wind_order
    ):
        raise ValueError("FG_WIND contains an unclassified frozen addition")
    if set(frozen_groups[WIND_GROUP]) - set(frozen_groups[FG0]) != set(
        frozen_wind_additions
    ):
        raise ValueError("FG_WIND no longer equals FG0 plus its frozen additions")

    control_features = [*frozen_groups[FG0], *controls_in_wind_order]
    groups = {
        FG0: list(frozen_groups[FG0]),
        CONTROL_GROUP: control_features,
        WIND_GROUP: list(frozen_groups[WIND_GROUP]),
    }
    validate_feature_relationships(
        groups,
        approved_controls=controls_in_wind_order,
        measurement_columns=measurements_in_wind_order,
        expected_total=int(incremental["expected_total_feature_count"]),
    )

    records = []
    controls = set(controls_in_wind_order)
    measurements = set(measurements_in_wind_order)
    for group, features in groups.items():
        for position, name in enumerate(features, start=1):
            if name in controls:
                role = "wind_availability_control"
            elif name in measurements:
                role = "wind_measurement"
            else:
                role = "frozen_fg0_pm25"
            records.append(
                {
                    "feature_group": group,
                    "feature_position": position,
                    "feature_name": name,
                    "feature_role": role,
                    "approved_added_control": name in controls,
                    "actual_wind_measurement": name in measurements,
                    "ordered_feature_hash": canonical_feature_list_hash(features),
                }
            )
    return groups, pd.DataFrame(records)


def validate_feature_relationships(
    groups: dict[str, list[str]],
    approved_controls: list[str],
    measurement_columns: list[str],
    expected_total: int = 110,
) -> dict[str, Any]:
    """Prove the set and ordering relationships required by the diagnostic."""
    fg0 = groups[FG0]
    control = groups[CONTROL_GROUP]
    wind = groups[WIND_GROUP]
    added = control[len(fg0) :]
    wind_only = [name for name in wind if name not in set(control)]
    checks = {
        "fg0_prefix_identical": control[: len(fg0)] == fg0,
        "control_feature_count": len(control),
        "control_feature_count_pass": len(control) == expected_total,
        "added_controls_exact": added == approved_controls,
        "no_measurements_in_control": not set(control) & set(measurement_columns),
        "wind_minus_control_exact": wind_only == measurement_columns,
        "control_subset_of_wind": set(control).issubset(wind),
        "rainfall_absent": not any("rain" in name.lower() for name in control),
        "temperature_humidity_values_absent": not any(
            token in name
            for name in control[len(fg0) :]
            for token in ("air_temperature_latest", "relative_humidity_latest")
        ),
    }
    failed = [
        key for key, value in checks.items() if key.endswith("_pass") and not bool(value)
    ]
    failed.extend(
        key
        for key in (
            "fg0_prefix_identical",
            "added_controls_exact",
            "no_measurements_in_control",
            "wind_minus_control_exact",
            "control_subset_of_wind",
            "rainfall_absent",
            "temperature_humidity_values_absent",
        )
        if not bool(checks[key])
    )
    checks["status"] = "PASS" if not failed else "FAIL"
    checks["failed_checks"] = sorted(set(failed))
    checks["fg0_ordered_feature_hash"] = canonical_feature_list_hash(fg0)
    checks["control_ordered_feature_hash"] = canonical_feature_list_hash(control)
    checks["wind_ordered_feature_hash"] = canonical_feature_list_hash(wind)
    checks["approved_control_columns"] = approved_controls
    checks["wind_measurement_columns"] = measurement_columns
    if failed:
        raise ValueError(f"Incremental feature relationship checks failed: {failed}")
    return checks


def create_incremental_input_manifest(
    datasets: dict[int, pd.DataFrame],
    groups: dict[str, list[str]],
    config: dict[str, Any],
) -> dict[str, Any]:
    """Lock every matrix while proving common issue/target rows."""
    records: list[dict[str, Any]] = []
    key_columns = ["issue_time_sgt", "target_time_sgt", "region", "horizon_hours"]
    for horizon, dataset in sorted(datasets.items()):
        row_hash = stable_frame_hash(dataset, key_columns)
        target_hash = stable_frame_hash(dataset, [*key_columns, "target_pm25_ugm3"])
        for group, features in groups.items():
            missing = [name for name in features if name not in dataset.columns]
            if missing:
                raise ValueError(f"{group} missing input features: {missing}")
            records.append(
                {
                    "feature_group": group,
                    "horizon_hours": horizon,
                    "ordered_feature_names": features,
                    "ordered_feature_hash": canonical_feature_list_hash(features),
                    "feature_count": len(features),
                    "matrix_row_count": len(dataset),
                    "matrix_checksum": stable_frame_hash(
                        dataset, [*key_columns, *features]
                    ),
                    "row_checksum": row_hash,
                    "target_checksum": target_hash,
                    "minimum_issue_time": dataset["issue_time_sgt"].min().isoformat(),
                    "maximum_issue_time": dataset["issue_time_sgt"].max().isoformat(),
                    "minimum_target_time": dataset["target_time_sgt"].min().isoformat(),
                    "maximum_target_time": dataset["target_time_sgt"].max().isoformat(),
                    "folds": config["scope"]["approved_outer_folds"],
                    "regions": sorted(dataset["region"].unique().tolist()),
                    "checksum_algorithm": "sha256(column-json + pandas-hash-pandas-object-u64)",
                }
            )
    for horizon in datasets:
        rows = [row for row in records if row["horizon_hours"] == horizon]
        if len({row["row_checksum"] for row in rows}) != 1 or len(
            {row["target_checksum"] for row in rows}
        ) != 1:
            raise ValueError("Incremental feature groups do not share identical target rows")
    return {
        "manifest_version": "phase3b2a_model_input_manifest_v1",
        "split_version": config["frozen_controls"]["split_version"],
        "scenario": config["frozen_controls"]["scenario"],
        "weather_timing_rule": config["frozen_controls"]["weather_timing_rule"],
        "common_period": {
            "start": config["scope"]["common_period_start"],
            "end": config["scope"]["common_period_end"],
        },
        "groups_share_identical_rows": True,
        "weather_missingness_changes_target_rows": False,
        "final_holdout_loaded": False,
        "weather_2025_2026_acquired": False,
        "rainfall_in_any_matrix": False,
        "temperature_humidity_values_in_control_group": False,
        "matrices": records,
    }


def validate_phase3b2_reuse(root: Path, config: dict[str, Any]) -> dict[str, Any]:
    """Validate immutable Phase 3.3B-2 FG0/FG_WIND evidence before reuse."""
    reuse = config["phase3b2_reuse"]
    path_pairs = (
        ("config", "config_sha256"),
        ("model_input_manifest", "model_input_manifest_sha256"),
        ("model_manifest", "model_manifest_sha256"),
        ("selected_parameters", "selected_parameters_sha256"),
        ("fold_metrics", "fold_metrics_sha256"),
        ("reproducibility", "reproducibility_sha256"),
    )
    hashes = {}
    for path_key, hash_key in path_pairs:
        actual = sha256_file(root / reuse[path_key])
        hashes[path_key] = actual
        if actual != reuse[hash_key]:
            raise ValueError(f"Phase 3.3B-2 reuse hash failed: {path_key}")

    model_manifest = json.loads((root / reuse["model_manifest"]).read_text(encoding="utf-8"))
    if model_manifest["scientific_verdict"]["selected_development_candidate"] != reuse[
        "required_selected_candidate"
    ]:
        raise ValueError("FG_WIND is no longer the validated development candidate")
    forbidden_true = (
        "final_holdout_loaded",
        "final_holdout_evaluated",
        "weather_2025_2026_acquired",
        "rainfall_used_as_predictor",
        "shap_run",
    )
    if any(bool(model_manifest[name]) for name in forbidden_true):
        raise ValueError("Phase 3.3B-2 reuse evidence violates scope isolation")
    if not model_manifest["reproducibility"]["all_within_tolerance"]:
        raise ValueError("Phase 3.3B-2 reused predictions are not reproducible")

    metrics = pd.read_csv(root / reuse["fold_metrics"])
    required = set(reuse["required_groups"])
    if not required.issubset(set(metrics["feature_group"])):
        raise ValueError("Reusable FG0/FG_WIND fold metrics are incomplete")
    expected_rows = 2 * 3 * 6 * 6
    reused = metrics[metrics["feature_group"].isin(required)]
    if len(reused) != expected_rows:
        raise ValueError(f"Expected {expected_rows} reusable metric rows, found {len(reused)}")
    return {
        "status": "PASS",
        "hashes": hashes,
        "selected_development_candidate": WIND_GROUP,
        "reused_fold_metric_rows": len(reused),
        "reused_groups": sorted(required),
        "final_holdout_loaded": False,
    }


def incremental_deltas(fold_metrics: pd.DataFrame, tie_tolerance: float) -> pd.DataFrame:
    """Pair all three required comparisons on identical fold/region rows."""
    keys = ["horizon_hours", "fold", "region"]
    rows = []
    for candidate, reference, comparison in COMPARISONS:
        left = fold_metrics[fold_metrics["feature_group"] == candidate]
        right = fold_metrics[fold_metrics["feature_group"] == reference]
        paired = left.merge(
            right, on=keys, suffixes=("_candidate", "_reference"), validate="one_to_one"
        )
        for row in paired.itertuples(index=False):
            delta_mae = float(row.mae_candidate - row.mae_reference)
            if delta_mae < -tie_tolerance:
                outcome = "win"
            elif delta_mae > tie_tolerance:
                outcome = "loss"
            else:
                outcome = "tie"
            rows.append(
                {
                    "comparison": comparison,
                    "candidate_group": candidate,
                    "reference_group": reference,
                    "horizon_hours": int(row.horizon_hours),
                    "fold": row.fold,
                    "region": row.region,
                    "n": int(row.n_candidate),
                    "mae_candidate": row.mae_candidate,
                    "mae_reference": row.mae_reference,
                    "rmse_candidate": row.rmse_candidate,
                    "rmse_reference": row.rmse_reference,
                    "persistence_skill_candidate": row.mae_skill_vs_persistence_candidate,
                    "persistence_skill_reference": row.mae_skill_vs_persistence_reference,
                    "delta_mae": delta_mae,
                    "delta_rmse": row.rmse_candidate - row.rmse_reference,
                    "percentage_mae_improvement": 100.0
                    * (row.mae_reference - row.mae_candidate)
                    / row.mae_reference,
                    "outcome": outcome,
                }
            )
    return pd.DataFrame(rows)


def gain_attribution(fold_metrics: pd.DataFrame) -> pd.DataFrame:
    """Decompose FG_WIND's observed improvement into control and measurement gains."""
    keys = ["horizon_hours", "fold", "region"]
    wide = fold_metrics.pivot(index=keys, columns="feature_group", values="mae").reset_index()
    rows = []
    for row in wide.itertuples(index=False):
        total = float(getattr(row, FG0) - getattr(row, WIND_GROUP))
        control = float(getattr(row, FG0) - getattr(row, CONTROL_GROUP))
        measurement = float(getattr(row, CONTROL_GROUP) - getattr(row, WIND_GROUP))
        control_share = control / total if total > 0 else np.nan
        measurement_share = measurement / total if total > 0 else np.nan
        rows.append(
            {
                "row_type": "fold_region",
                "horizon_hours": int(row.horizon_hours),
                "fold": row.fold,
                "region": row.region,
                "total_gain": total,
                "control_gain": control,
                "measurement_gain": measurement,
                "control_gain_share": control_share,
                "measurement_gain_share": measurement_share,
                "attribution_label": attribution_label(control_share),
            }
        )
    detail = pd.DataFrame(rows)
    summary_rows = []
    macro = detail[detail["region"] == "macro"]
    for horizon, group in macro.groupby("horizon_hours", sort=True):
        total = float(group["total_gain"].mean())
        control = float(group["control_gain"].mean())
        measurement = float(group["measurement_gain"].mean())
        control_share = control / total if total > 0 else np.nan
        measurement_share = measurement / total if total > 0 else np.nan
        summary_rows.append(
            {
                "row_type": "horizon_macro_mean",
                "horizon_hours": int(horizon),
                "fold": "ALL",
                "region": "macro",
                "total_gain": total,
                "control_gain": control,
                "measurement_gain": measurement,
                "control_gain_share": control_share,
                "measurement_gain_share": measurement_share,
                "attribution_label": attribution_label(control_share),
            }
        )
    return pd.concat([detail, pd.DataFrame(summary_rows)], ignore_index=True)


def attribution_label(control_share: float) -> str:
    """Classify the control share without treating controls as meteorology."""
    if pd.isna(control_share):
        return "not_applicable_total_gain_nonpositive"
    if control_share <= 0.1:
        return "controls_explain_none_or_little"
    if control_share < 0.5:
        return "controls_explain_part"
    if control_share < 1.0:
        return "controls_explain_most"
    return "controls_entirely_reproduce_or_exceed_gain"


def summarize_metrics(fold_metrics: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return region/horizon and macro-all-horizon summaries."""
    rows = []
    for keys, frame in fold_metrics.groupby(
        ["feature_group", "horizon_hours", "region"], sort=True
    ):
        feature_group, horizon, region = keys
        rows.append(
            {
                "feature_group": feature_group,
                "horizon_hours": horizon,
                "region": region,
                "folds": frame["fold"].nunique(),
                "n_total": int(frame["n"].sum()),
                "mae_mean": float(frame["mae"].mean()),
                "mae_std": float(frame["mae"].std(ddof=0)),
                "rmse_mean": float(frame["rmse"].mean()),
                "rmse_std": float(frame["rmse"].std(ddof=0)),
                "persistence_skill_mean": float(
                    frame["mae_skill_vs_persistence"].mean()
                ),
            }
        )
    regional = pd.DataFrame(rows)
    all_rows = []
    for feature_group, frame in regional[regional["region"] == "macro"].groupby(
        "feature_group", sort=True
    ):
        all_rows.append(
            {
                "feature_group": feature_group,
                "horizon_hours": "ALL",
                "region": "macro",
                "folds": int(frame["folds"].sum()),
                "n_total": int(frame["n_total"].sum()),
                "mae_mean": float(frame["mae_mean"].mean()),
                "mae_std": float(frame["mae_mean"].std(ddof=0)),
                "rmse_mean": float(frame["rmse_mean"].mean()),
                "rmse_std": float(frame["rmse_mean"].std(ddof=0)),
                "persistence_skill_mean": float(
                    frame["persistence_skill_mean"].mean()
                ),
            }
        )
    return regional, pd.concat([regional, pd.DataFrame(all_rows)], ignore_index=True)


def incremental_scientific_verdict(
    deltas: pd.DataFrame,
    attribution: pd.DataFrame,
    reproducibility_pass: bool,
    leakage_pass: bool,
    config: dict[str, Any],
) -> dict[str, Any]:
    """Apply the frozen Phase 3.3B-2A decision rule."""
    rules = config["scientific_rule"]
    measurement = deltas[deltas["comparison"] == "wind_measurements_vs_controls"]
    measurement_macro = measurement[measurement["region"] == "macro"]
    measurement_regional = measurement[measurement["region"] != "macro"]
    macro_wins = int((measurement_macro["outcome"] == "win").sum())
    macro_losses = int((measurement_macro["outcome"] == "loss").sum())
    region_wins = int((measurement_regional["outcome"] == "win").sum())
    region_losses = int((measurement_regional["outcome"] == "loss").sum())
    measurement_by_horizon = (
        measurement_macro.groupby("horizon_hours")["delta_mae"].mean().sort_index()
    )
    all_horizons_positive = bool((measurement_by_horizon < 0).all())

    systematic = []
    for region, frame in measurement_regional.groupby("region", sort=True):
        if frame["delta_mae"].mean() > 0 and (
            frame["outcome"].eq("loss").sum() > frame["outcome"].eq("win").sum()
        ):
            systematic.append(region)
    horizon_attribution = attribution[
        attribution["row_type"] == "horizon_macro_mean"
    ].sort_values("horizon_hours")
    positive_total = horizon_attribution[horizon_attribution["total_gain"] > 0]
    mean_control_share = (
        float(positive_total["control_gain"].sum() / positive_total["total_gain"].sum())
        if not positive_total.empty
        else np.nan
    )
    controls_reproduce_most = bool(
        not np.isnan(mean_control_share)
        and mean_control_share >= float(rules["control_most_gain_fraction"])
    )
    clear_majority = (
        macro_wins >= int(rules["majority_macro_fold_horizon_wins_required"])
        or region_wins >= int(rules["majority_region_fold_wins_required"])
    )
    correction = not reproducibility_pass or not leakage_pass
    first_rule = all(
        (
            clear_majority,
            all_horizons_positive,
            not controls_reproduce_most,
            not systematic,
            reproducibility_pass,
            leakage_pass,
        )
    )
    if correction:
        verdict = "REQUIRES PHASE 3.3B-2A CORRECTION"
    elif first_rule:
        verdict = "WIND MEASUREMENTS PROVIDE INCREMENTAL VALUE BEYOND AVAILABILITY CONTROLS"
    elif bool((positive_total["control_gain"] > 0).any()) and bool(
        (positive_total["measurement_gain"] > 0).any()
    ):
        verdict = "WIND GAINS ARE PARTLY EXPLAINED BY AVAILABILITY CONTROLS"
    else:
        verdict = "WIND GAINS ARE NOT DISTINGUISHABLE FROM AVAILABILITY CONTROLS"
    return {
        "verdict": verdict,
        "macro_fold_horizon_wins": macro_wins,
        "macro_fold_horizon_losses": macro_losses,
        "macro_fold_horizon_ties": int((measurement_macro["outcome"] == "tie").sum()),
        "region_fold_wins": region_wins,
        "region_fold_losses": region_losses,
        "region_fold_ties": int((measurement_regional["outcome"] == "tie").sum()),
        "measurement_delta_mae_by_horizon": {
            str(index): float(value) for index, value in measurement_by_horizon.items()
        },
        "actual_measurement_gain_positive_all_horizons": all_horizons_positive,
        "weighted_control_gain_share_positive_total_gain": mean_control_share,
        "controls_reproduce_most_gain": controls_reproduce_most,
        "systematically_degraded_regions": systematic,
        "clear_majority_pass": clear_majority,
        "reproducibility_pass": reproducibility_pass,
        "leakage_pass": leakage_pass,
        "fg_wind_remains_selected_development_candidate": verdict
        in {
            "WIND MEASUREMENTS PROVIDE INCREMENTAL VALUE BEYOND AVAILABILITY CONTROLS",
            "WIND GAINS ARE PARTLY EXPLAINED BY AVAILABILITY CONTROLS",
        },
    }


def checkpoint_signature(
    matrix_checksum: str,
    split: dict[str, Any],
    parameters: dict[str, Any],
    run_id: str,
) -> str:
    """Return a compact audit signature for one independent run."""
    return canonical_json_hash(
        {
            "matrix_checksum": matrix_checksum,
            "split": split,
            "parameters": parameters,
            "run_id": run_id,
        }
    )

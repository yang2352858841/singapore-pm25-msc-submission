"""Audit Phase 3 forecast-origin fairness without opening the final holdout."""

from __future__ import annotations

import gc
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.config import load_json_config, write_json
from pm25_forecasting.evaluation.information_set import (
    SCENARIO_A,
    SCENARIO_B,
    assert_feature_manifest_cutoff,
    assert_metric_scenario_integrity,
    assert_single_scenario,
    evaluate_scenario_baselines,
)
from pm25_forecasting.evaluation.metrics import forecast_skill
from pm25_forecasting.evaluation.splits import assert_split_integrity
from pm25_forecasting.features.pm25_features import (
    build_direct_target,
    build_feature_table,
    create_feature_manifest,
    dataframe_sha256,
    feature_columns,
    load_pre_holdout_wide,
)
from pm25_forecasting.models.xgboost_validation import evaluate_fold_models

EXPECTED_RAW_SHA256 = "463bc213c94f0775358a202240f6f0d89aed1f83c9744611a068a8bc7fbe2a69"
EXPECTED_SPLIT_VERSION = "phase2_chronological_v2_horizon_purged"
EXPECTED_HORIZONS = [1, 3, 6]
EXPECTED_PARAMETER_IDS = {
    "xgb_p01_balanced",
    "xgb_p02_shallow_regularized",
    "xgb_p03_deeper_regularized",
}
ORIGINAL = "original_phase3_asymmetric"
TABLES = ROOT / "reports" / "tables"
MANIFEST_PATH = ROOT / "experiments" / "manifests" / "phase3_information_set_manifest.json"
REPORT_PATH = ROOT / "reports" / "phase3_information_set_fairness_audit.md"


def sha256_file(path: Path) -> str:
    """Return a file's SHA-256 digest."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def git_commit() -> str:
    """Return the current commit without changing repository state."""
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=ROOT,
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unavailable"


def baseline_input(metrics: pd.DataFrame) -> pd.DataFrame:
    """Convert one scenario's regional metrics for XGBoost skill calculation."""
    assert_single_scenario(metrics)
    return metrics[metrics["region"] != "macro"].rename(
        columns={"fold": "split_id", "model": "baseline"}
    )


def attach_scenario(
    metrics: pd.DataFrame,
    scenario: str,
    persistence_metrics: pd.DataFrame,
    offset: int,
    *,
    expected_persistence_scenario: str,
) -> pd.DataFrame:
    """Attach provenance and recompute skill against explicitly matched persistence."""
    actual_persistence_scenario = assert_single_scenario(persistence_metrics)
    if actual_persistence_scenario != expected_persistence_scenario:
        raise ValueError(
            "Persistence scenario mismatch: "
            f"expected {expected_persistence_scenario}, got {actual_persistence_scenario}"
        )
    output = metrics.copy()
    output["scenario"] = scenario
    lookup = persistence_metrics[
        persistence_metrics["model"] == "persistence"
    ].set_index(["horizon_hours", "region", "fold"])["mae"]
    output["mae_skill_vs_persistence"] = output.apply(
        lambda row: forecast_skill(
            float(row["mae"]),
            float(lookup.loc[(row["horizon_hours"], row["region"], row["fold"])]),
        ),
        axis=1,
    )
    output["latest_available_observation_offset_hours"] = offset
    output["parameter_set"] = output["parameter_set_id"]
    return output


def run_scenario_a_validation(
    wide: pd.DataFrame,
    config: dict[str, Any],
    split_manifest: dict[str, Any],
    baselines_a: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[int, str], dict[int, dict[str, Any]]]:
    """Repeat the frozen Phase 3 protocol with current own-region PM2.5 added."""
    features = build_feature_table(wide, config, include_current_own=True)
    baseline_for_model = baseline_input(baselines_a)
    cache: dict[tuple[int, str, str, str], pd.DataFrame] = {}
    selected_frames: list[pd.DataFrame] = []
    search_frames: list[pd.DataFrame] = []
    encodings: dict[int, str] = {}
    parameters: dict[int, dict[str, Any]] = {}
    p01 = config["parameter_sets"][0]
    holdout_start = pd.Timestamp(split_manifest["final_holdout"]["start"])

    for horizon_value in config["horizons_hours"]:
        horizon = int(horizon_value)
        dataset = build_direct_target(features, wide, horizon)
        eligible = dataset[dataset["target_pm25_ugm3"].notna()]
        if (
            (dataset["issue_time_sgt"] >= holdout_start).any()
            or (eligible["target_time_sgt"] >= holdout_start).any()
        ):
            raise ValueError("Sealed holdout entered Scenario A feature or target rows")

        calendar_scores: list[tuple[float, str]] = []
        for encoding in config["calendar_encodings"]:
            names = feature_columns(
                config, "C", str(encoding), include_current_own=True
            )
            result, _ = evaluate_fold_models(
                dataset,
                names,
                split_manifest,
                horizon,
                "C",
                str(encoding),
                p01,
                baseline_for_model,
                int(config["random_seed"]),
                int(config["n_jobs"]),
                str(config["tree_method"]),
            )
            key = (horizon, "C", str(encoding), str(p01["parameter_set_id"]))
            cache[key] = result
            macro = result[result["region"] == "macro"].copy()
            if len(macro) != 8:
                raise ValueError("Scenario A calendar screen did not use all eight folds")
            macro["search_stage"] = "calendar_encoding"
            search_frames.append(macro)
            calendar_scores.append((float(macro["mae"].mean()), str(encoding)))
        selected_encoding = min(calendar_scores, key=lambda value: (value[0], value[1]))[1]
        encodings[horizon] = selected_encoding

        parameter_scores: list[tuple[float, str, dict[str, Any]]] = []
        for parameter_set in config["parameter_sets"]:
            key = (
                horizon,
                "D",
                selected_encoding,
                str(parameter_set["parameter_set_id"]),
            )
            names = feature_columns(
                config, "D", selected_encoding, include_current_own=True
            )
            result, _ = evaluate_fold_models(
                dataset,
                names,
                split_manifest,
                horizon,
                "D",
                selected_encoding,
                parameter_set,
                baseline_for_model,
                int(config["random_seed"]),
                int(config["n_jobs"]),
                str(config["tree_method"]),
            )
            cache[key] = result
            macro = result[result["region"] == "macro"].copy()
            if len(macro) != 8:
                raise ValueError("Scenario A parameter search did not use all eight folds")
            macro["search_stage"] = "three_configuration_parameter_search"
            search_frames.append(macro)
            parameter_scores.append(
                (
                    float(macro["mae"].mean()),
                    str(parameter_set["parameter_set_id"]),
                    parameter_set,
                )
            )
        selected_parameter = min(
            parameter_scores, key=lambda value: (value[0], value[1])
        )[2]
        parameters[horizon] = selected_parameter

        for group in config["feature_groups"]:
            encoding = selected_encoding if group in {"C", "D"} else "raw"
            key = (
                horizon,
                str(group),
                encoding,
                str(selected_parameter["parameter_set_id"]),
            )
            if key not in cache:
                names = feature_columns(
                    config,
                    str(group),
                    encoding,
                    include_current_own=True,
                )
                cache[key], _ = evaluate_fold_models(
                    dataset,
                    names,
                    split_manifest,
                    horizon,
                    str(group),
                    encoding,
                    selected_parameter,
                    baseline_for_model,
                    int(config["random_seed"]),
                    int(config["n_jobs"]),
                    str(config["tree_method"]),
                )
            selected_frames.append(cache[key])
        del dataset
        gc.collect()
    return (
        pd.concat(selected_frames, ignore_index=True),
        pd.concat(search_frames, ignore_index=True),
        encodings,
        parameters,
    )


def summarize_metrics(metrics: pd.DataFrame) -> pd.DataFrame:
    """Summarize fold means and population standard deviations."""
    grouping = [
        "scenario",
        "model",
        "horizon_hours",
        "region",
        "feature_group",
        "calendar_encoding",
        "parameter_set",
        "latest_available_observation_offset_hours",
    ]
    return (
        metrics.groupby(grouping, dropna=False, as_index=False)
        .agg(
            folds=("fold", "nunique"),
            n_total=("n", "sum"),
            mae_mean=("mae", "mean"),
            mae_std=("mae", lambda values: values.std(ddof=0)),
            rmse_mean=("rmse", "mean"),
            rmse_std=("rmse", lambda values: values.std(ddof=0)),
            mae_skill_vs_persistence_mean=("mae_skill_vs_persistence", "mean"),
            mae_skill_vs_persistence_std=(
                "mae_skill_vs_persistence",
                lambda values: values.std(ddof=0),
            ),
        )
        .sort_values(["scenario", "horizon_hours", "model", "region"])
        .reset_index(drop=True)
    )


def markdown_table(frame: pd.DataFrame) -> str:
    """Render a dataframe as a dependency-free Markdown table."""
    headers = [str(column) for column in frame.columns]
    lines = [
        "| " + " | ".join(headers) + " |",
        "|" + "|".join(["---"] * len(headers)) + "|",
    ]
    for row in frame.itertuples(index=False, name=None):
        values = []
        for value in row:
            values.append(f"{value:.4f}" if isinstance(value, float) else str(value))
        lines.append("| " + " | ".join(values) + " |")
    return "\n".join(lines)


def embargo_audit(
    split_manifest: dict[str, Any], horizons: list[int]
) -> list[dict[str, Any]]:
    """Return all strict fold/horizon target-availability checks."""
    rows: list[dict[str, Any]] = []
    for fold in split_manifest["validation_folds"]:
        train_end = pd.Timestamp(fold["train_end"])
        validation_start = pd.Timestamp(fold["test_start"])
        for horizon in horizons:
            maximum_training_target = train_end + pd.Timedelta(hours=horizon)
            rows.append(
                {
                    "fold": fold["split_id"],
                    "horizon_hours": horizon,
                    "maximum_training_target_time": maximum_training_target.isoformat(),
                    "minimum_validation_issue_time": validation_start.isoformat(),
                    "passes": maximum_training_target < validation_start,
                }
            )
    if len(rows) != 24 or not all(row["passes"] for row in rows):
        raise ValueError("Not all 24 corrected fold/horizon embargo checks passed")
    return rows


def holdout_audit(
    feature_table: pd.DataFrame,
    wide: pd.DataFrame,
    split_manifest: dict[str, Any],
    horizons: list[int],
) -> dict[str, Any]:
    """Mechanically count any final-holdout entry across analytical row roles."""
    holdout_start = pd.Timestamp(split_manifest["final_holdout"]["start"])
    counts = {
        "feature_issue_rows_in_holdout": int(
            (feature_table["issue_time_sgt"] >= holdout_start).sum()
        ),
        "feature_observation_source_rows_in_holdout": 0,
        "eligible_target_rows_in_holdout": 0,
        "training_issue_rows_in_holdout": 0,
        "training_target_rows_in_holdout": 0,
        "validation_issue_rows_in_holdout": 0,
        "validation_target_rows_in_holdout": 0,
        "metric_input_rows_in_holdout": 0,
        "target_alignment_violations": 0,
    }
    horizon_rows: list[dict[str, Any]] = []
    for horizon in horizons:
        dataset = build_direct_target(feature_table, wide, horizon)
        expected_target = dataset["issue_time_sgt"] + pd.Timedelta(hours=horizon)
        target_violations = int((dataset["target_time_sgt"] != expected_target).sum())
        counts["target_alignment_violations"] += target_violations
        eligible = dataset[dataset["target_pm25_ugm3"].notna()]
        eligible_holdout = int((eligible["target_time_sgt"] >= holdout_start).sum())
        counts["eligible_target_rows_in_holdout"] += eligible_holdout
        row = {
            "horizon_hours": horizon,
            "target_alignment_violations": target_violations,
            "eligible_target_rows_in_holdout": eligible_holdout,
        }
        for fold in split_manifest["validation_folds"]:
            train = eligible[
                (eligible["issue_time_sgt"] >= pd.Timestamp(fold["train_start"]))
                & (eligible["issue_time_sgt"] <= pd.Timestamp(fold["train_end"]))
            ]
            validation = eligible[
                (eligible["issue_time_sgt"] >= pd.Timestamp(fold["test_start"]))
                & (eligible["issue_time_sgt"] <= pd.Timestamp(fold["test_end"]))
            ]
            counts["training_issue_rows_in_holdout"] += int(
                (train["issue_time_sgt"] >= holdout_start).sum()
            )
            counts["training_target_rows_in_holdout"] += int(
                (train["target_time_sgt"] >= holdout_start).sum()
            )
            validation_issue = int(
                (validation["issue_time_sgt"] >= holdout_start).sum()
            )
            validation_target = int(
                (validation["target_time_sgt"] >= holdout_start).sum()
            )
            counts["validation_issue_rows_in_holdout"] += validation_issue
            counts["validation_target_rows_in_holdout"] += validation_target
            counts["metric_input_rows_in_holdout"] += validation_issue + validation_target
        horizon_rows.append(row)
        del dataset, eligible
        gc.collect()

    if any(counts.values()):
        raise ValueError(f"Final-holdout or target-alignment audit failed: {counts}")
    return {
        "sealed_holdout_start": holdout_start.isoformat(),
        "maximum_loaded_timestamp": wide["timestamp_sgt"].max().isoformat(),
        "pre_holdout_wide_rows_loaded": int(len(wide)),
        "feature_rows_checked": int(len(feature_table)),
        "counts": counts,
        "by_horizon": horizon_rows,
        "passes": True,
    }


def original_artifact_paths(run_manifest: dict[str, Any]) -> list[Path]:
    """Resolve the historical Phase 3 output set that must remain unchanged."""
    paths = {
        Path(value).resolve()
        for value in run_manifest.get("output_paths", {}).values()
        if Path(value).exists()
    }
    paths.update(
        {
            (ROOT / "reports" / "phase3_gate_review.md").resolve(),
            (ROOT / "experiments" / "manifests" / "phase3_run_manifest.json").resolve(),
        }
    )
    return sorted(paths, key=str)


def artifact_hashes(paths: list[Path]) -> dict[str, str]:
    """Hash a set of historical artifacts using repository-relative labels."""
    return {
        str(path.relative_to(ROOT)): sha256_file(path)
        for path in paths
        if path.exists()
    }


def verify_original_baseline_fidelity(
    original_comparison: pd.DataFrame, baselines_a: pd.DataFrame
) -> dict[str, Any]:
    """Prove regenerated current-cutoff baselines reproduce original Phase 3 rows."""
    original = original_comparison[
        original_comparison["model"] != "xgboost"
    ][["model", "horizon_hours", "region", "fold", "mae", "rmse"]].copy()
    regenerated = baselines_a[baselines_a["region"] != "macro"][
        ["model", "horizon_hours", "region", "fold", "mae", "rmse"]
    ].copy()
    keys = ["model", "horizon_hours", "region", "fold"]
    merged = original.merge(
        regenerated,
        on=keys,
        how="outer",
        suffixes=("_original", "_regenerated"),
        indicator=True,
        validate="one_to_one",
    )
    if not (merged["_merge"] == "both").all():
        raise ValueError("Original Phase 3 baseline keys were not reproduced exactly")
    mae_difference = np.abs(merged["mae_original"] - merged["mae_regenerated"])
    rmse_difference = np.abs(merged["rmse_original"] - merged["rmse_regenerated"])
    maximum_difference = float(max(mae_difference.max(), rmse_difference.max()))
    if maximum_difference > 1e-12:
        raise ValueError("Regenerated Scenario A baselines do not reproduce original Phase 3")
    return {
        "rows_checked": int(len(merged)),
        "maximum_absolute_metric_difference": maximum_difference,
        "passes": True,
    }


def scenario_definition_rows(config: dict[str, Any]) -> pd.DataFrame:
    """Create explicit forecast-origin definitions for historical and fair results."""
    rows: list[dict[str, Any]] = []
    for scenario, delay in ((ORIGINAL, None), (SCENARIO_A, 0), (SCENARIO_B, 1)):
        for horizon in config["horizons_hours"]:
            for model in [
                "persistence",
                "previous_day_same_hour",
                "shifted_rolling_median",
                "xgboost",
            ]:
                model_delay = (
                    1
                    if scenario == ORIGINAL and model == "xgboost"
                    else (0 if scenario == ORIGINAL else delay)
                )
                rows.append(
                    {
                        "scenario": scenario,
                        "model": model,
                        "horizon_hours": int(horizon),
                        "observation_timestamp_definition": (
                            "Official SGT label attached to a regional one-hour average; "
                            "interval-end semantics are a project assumption, not officially defined"
                        ),
                        "issue_time_definition": (
                            "Nominal hourly SGT forecast origin t at which the information set is frozen"
                        ),
                        "latest_available_observation_time": (
                            f"issue_time minus {model_delay} hour(s)"
                        ),
                        "target_time_definition": f"issue_time plus {horizon} hour(s)",
                        "forecast_horizon_definition": (
                            "target_time minus issue_time in elapsed hours"
                        ),
                        "information_delay_hours": model_delay,
                        "publication_latency_status": "PUBLICATION LATENCY NOT DOCUMENTED",
                    }
                )
    return pd.DataFrame(rows)


def conclusion_map(comparison: pd.DataFrame) -> dict[str, dict[int, bool]]:
    """Return positive/negative XGBoost skill conclusions by scenario and horizon."""
    xgb = comparison[
        (comparison["model"] == "xgboost") & (comparison["region"] == "macro")
    ]
    return {
        scenario: {
            int(row.horizon_hours): bool(row.mae_skill_vs_persistence_mean > 0)
            for row in xgb[xgb["scenario"] == scenario].itertuples()
        }
        for scenario in (ORIGINAL, SCENARIO_A, SCENARIO_B)
    }


def main() -> int:
    config_path = ROOT / "configs" / "phase3_xgboost.json"
    split_path = ROOT / "experiments" / "manifests" / "phase2_chronological_splits.json"
    original_manifest_path = ROOT / "experiments" / "manifests" / "phase3_run_manifest.json"
    wide_path = ROOT / "data" / "processed" / "pm25" / "pm25_regional_hourly_wide.csv"
    raw_path = (
        ROOT
        / "data"
        / "raw"
        / "pm25"
        / "20260710T175440+0800"
        / "Historical1hrPM2.5.csv"
    )
    config = load_json_config(config_path)
    splits = load_json_config(split_path)
    original_run_manifest = load_json_config(original_manifest_path)
    if splits["split_version"] != EXPECTED_SPLIT_VERSION:
        raise ValueError("Only corrected Phase 2 v2 splits are permitted")
    if [int(value) for value in config["horizons_hours"]] != EXPECTED_HORIZONS:
        raise ValueError("Information-set audit requires exactly the 1h, 3h and 6h horizons")
    if len(splits["validation_folds"]) != 8:
        raise ValueError("Information-set audit requires all eight corrected folds")
    if {item["parameter_set_id"] for item in config["parameter_sets"]} != EXPECTED_PARAMETER_IDS:
        raise ValueError("The frozen three-configuration XGBoost search was changed")
    if splits["final_holdout"]["evaluated_in_phase2"]:
        raise ValueError("Final holdout is not sealed")
    assert_split_integrity(splits)
    embargo_checks = embargo_audit(splits, EXPECTED_HORIZONS)

    raw_hash_before = sha256_file(raw_path)
    if raw_hash_before != EXPECTED_RAW_SHA256:
        raise ValueError("Immutable raw PM2.5 checksum changed")
    historical_paths = original_artifact_paths(original_run_manifest)
    historical_hashes_before = artifact_hashes(historical_paths)
    wide = load_pre_holdout_wide(wide_path, splits)

    _, baselines_a = evaluate_scenario_baselines(
        wide, splits, EXPECTED_HORIZONS, 24, SCENARIO_A
    )
    _, baselines_b = evaluate_scenario_baselines(
        wide, splits, EXPECTED_HORIZONS, 24, SCENARIO_B
    )
    xgb_a_raw, search_a, encodings_a, parameters_a = run_scenario_a_validation(
        wide, config, splits, baselines_a
    )
    xgb_a = attach_scenario(
        xgb_a_raw,
        SCENARIO_A,
        baselines_a,
        0,
        expected_persistence_scenario=SCENARIO_A,
    )

    original_fold = pd.read_csv(TABLES / "phase3_fold_metrics.csv")
    original_xgb = original_fold[original_fold["model"] == "xgboost"].copy()
    xgb_b = attach_scenario(
        original_xgb,
        SCENARIO_B,
        baselines_b,
        -1,
        expected_persistence_scenario=SCENARIO_B,
    )

    baseline_columns = list(baselines_a.columns)
    fair_metrics = pd.concat(
        [
            baselines_a[baseline_columns],
            baselines_b[baseline_columns],
            xgb_a[baseline_columns],
            xgb_b[baseline_columns],
        ],
        ignore_index=True,
    ).sort_values(
        ["scenario", "horizon_hours", "fold", "model", "feature_group", "region"],
        ignore_index=True,
    )
    assert_metric_scenario_integrity(fair_metrics)
    selected_fair = fair_metrics[
        (fair_metrics["model"] != "xgboost") | (fair_metrics["feature_group"] == "D")
    ].copy()
    fold_output = selected_fair[
        [
            "scenario",
            "model",
            "horizon_hours",
            "region",
            "fold",
            "mae",
            "rmse",
            "mae_skill_vs_persistence",
            "latest_available_observation_offset_hours",
            "feature_group",
            "calendar_encoding",
            "parameter_set",
            "n",
            "split_version",
        ]
    ]
    summary_selected = summarize_metrics(selected_fair)
    regional = summary_selected[summary_selected["region"] != "macro"].copy()
    ablation = summarize_metrics(fair_metrics[fair_metrics["model"] == "xgboost"])
    ablation = ablation[ablation["region"] == "macro"].copy()

    original_comparison_source = pd.read_csv(TABLES / "phase3_baseline_comparison.csv")
    baseline_fidelity = verify_original_baseline_fidelity(
        original_comparison_source, baselines_a
    )
    original_baselines = baselines_a.copy()
    original_baselines["scenario"] = ORIGINAL
    original_xgb_asymmetric = attach_scenario(
        original_xgb,
        ORIGINAL,
        baselines_a,
        -1,
        expected_persistence_scenario=SCENARIO_A,
    )
    original_metrics = pd.concat(
        [original_baselines, original_xgb_asymmetric], ignore_index=True
    )
    original_selected = original_metrics[
        (original_metrics["model"] != "xgboost")
        | (original_metrics["feature_group"] == "D")
    ]
    comparison = summarize_metrics(
        pd.concat([original_selected, selected_fair], ignore_index=True)
    )
    comparison = comparison[comparison["region"] == "macro"].copy()
    conclusions = conclusion_map(comparison)
    conclusion_changes = {
        scenario: {
            horizon: conclusions[scenario][horizon] != conclusions[ORIGINAL][horizon]
            for horizon in EXPECTED_HORIZONS
        }
        for scenario in (SCENARIO_A, SCENARIO_B)
    }

    feature_manifest_a = create_feature_manifest(config, include_current_own=True)
    feature_manifest_b = create_feature_manifest(config, include_current_own=False)
    cutoff_a = assert_feature_manifest_cutoff(feature_manifest_a, SCENARIO_A)
    cutoff_b = assert_feature_manifest_cutoff(feature_manifest_b, SCENARIO_B)
    names_a = list(
        dict.fromkeys(
            feature_columns(config, "D", "raw", include_current_own=True)
            + feature_columns(config, "D", "cyclical", include_current_own=True)
        )
    )
    names_b = list(
        dict.fromkeys(
            feature_columns(config, "D", "raw", include_current_own=False)
            + feature_columns(config, "D", "cyclical", include_current_own=False)
        )
    )
    features_a_first = build_feature_table(wide, config, include_current_own=True)
    hash_a_first = dataframe_sha256(
        features_a_first, ["issue_time_sgt", "region", *names_a]
    )
    holdout_a = holdout_audit(
        features_a_first, wide, splits, EXPECTED_HORIZONS
    )
    del features_a_first
    gc.collect()
    features_a_second = build_feature_table(wide, config, include_current_own=True)
    hash_a_second = dataframe_sha256(
        features_a_second, ["issue_time_sgt", "region", *names_a]
    )
    del features_a_second
    gc.collect()
    features_b_first = build_feature_table(wide, config, include_current_own=False)
    hash_b_first = dataframe_sha256(
        features_b_first, ["issue_time_sgt", "region", *names_b]
    )
    holdout_b = holdout_audit(
        features_b_first, wide, splits, EXPECTED_HORIZONS
    )
    del features_b_first
    gc.collect()
    features_b_second = build_feature_table(wide, config, include_current_own=False)
    hash_b_second = dataframe_sha256(
        features_b_second, ["issue_time_sgt", "region", *names_b]
    )
    del features_b_second
    gc.collect()
    original_feature_hash = original_run_manifest["determinism_settings"][
        "feature_generation_hash_run_1"
    ]
    if hash_a_first != hash_a_second:
        raise ValueError("Scenario A feature generation is not deterministic")
    if hash_b_first != hash_b_second or hash_b_first != original_feature_hash:
        raise ValueError("Scenario B features do not reproduce original Phase 3")

    scenarios = scenario_definition_rows(config)
    TABLES.mkdir(parents=True, exist_ok=True)
    paths = {
        "scenarios": TABLES / "phase3_information_set_scenarios.csv",
        "summary": TABLES / "phase3_information_set_summary.csv",
        "fold_metrics": TABLES / "phase3_information_set_fold_metrics.csv",
        "regional_metrics": TABLES / "phase3_information_set_regional_metrics.csv",
        "feature_ablation": TABLES / "phase3_information_set_feature_ablation.csv",
        "original_vs_fair": TABLES / "phase3_original_vs_fair_comparison.csv",
    }
    scenarios.to_csv(paths["scenarios"], index=False)
    summary_selected.to_csv(paths["summary"], index=False)
    fold_output.to_csv(paths["fold_metrics"], index=False)
    regional.to_csv(paths["regional_metrics"], index=False)
    ablation.to_csv(paths["feature_ablation"], index=False)
    comparison.to_csv(paths["original_vs_fair"], index=False)

    macro = summary_selected[summary_selected["region"] == "macro"].copy()
    macro_view = macro[
        [
            "scenario",
            "model",
            "horizon_hours",
            "mae_mean",
            "mae_std",
            "rmse_mean",
            "rmse_std",
            "mae_skill_vs_persistence_mean",
        ]
    ].round(4)
    verdict = "PASS WITH OPERATIONAL ASSUMPTION"
    phase4_approved = True
    report = f"""# Phase 3 Information-Set Fairness Audit

## Final verdict

**{verdict}**

Corrected Phase 2 v2 remains the only active split version. The final holdout was not loaded or evaluated. Original Phase 3 outputs remain unchanged historical evidence. The original comparison was information-set asymmetric: persistence used own-region PM2.5 at issue time while XGBoost's newest observation-backed feature was one hour older.

## Forecast-origin definitions

- **Observation timestamp:** the official SGT time label attached to a regional one-hour PM2.5 average. NEA documents the one-hour averaging duration, and annual historical datasets document SGT ISO 8601 timestamps, but the official sources reviewed do not explicitly define the label as interval-start or interval-end. Treating it as the end of the represented past hour is a project operational assumption.
- **Issue time:** the nominal hourly SGT forecast origin `t`, when the permitted information set is frozen.
- **Latest available observation time:** Scenario A uses `y(t)`; Scenario B uses `y(t-1)`.
- **Target time:** exactly `issue_time + horizon`.
- **Forecast horizon:** elapsed hours from issue time to target time; direct horizons are 1h, 3h and 6h.

## Official evidence and unresolved latency

- NEA states that the 1-hour concentration is an average over one hour and has been published hourly across five regions since 2014 [1].
- The official data.gov.sg real-time API guide says the PM2.5 feed is updated hourly from NEA, uses SGT date-time queries, covers major regions and reports µg/m3 [2].
- The live official response schema contains distinct `timestamp` and `updatedTimestamp` fields [3]. Annual historical PM2.5 tables likewise expose `Timestamp` and `Update Timestamp` fields and state that timestamps are SGT ISO 8601 [4].
- None of the reviewed official sources defines a guaranteed publication delay, guarantees simultaneous regional availability, or formally defines `updatedTimestamp`/`Update Timestamp` as public-availability time. **PUBLICATION LATENCY NOT DOCUMENTED.**
- The data.gov.sg dataset catalogue currently says every 15 minutes while its API guide says hourly. This cadence-description discrepancy does not establish boundary-time availability.

Primary definition: **Scenario B, one-hour observation latency**, for forecasts issued exactly at the hourly boundary. It is operationally conservative and reproducible when latency is undocumented. Scenario A is the secondary sensitivity analysis for a system that has verified `y(t)` is already available. The primary choice is not based on which scenario has better metrics.

Official sources accessed 2026-07-15:

1. https://www.nea.gov.sg/our-services/pollution-control/air-pollution/faqs
2. https://guide.data.gov.sg/developer-guide/real-time-apis
3. https://api-open.data.gov.sg/v2/real-time/api/pm25
4. https://data.gov.sg/datasets/d_468a8a5ff6ab9b781068bd9aaf8792f8/view
5. https://data.gov.sg/datasets/d_e1058d6974c877257e32048ab128ad83/view

## Fair rolling-validation results

Macro means and fold population standard deviations across all eight corrected folds:

{markdown_table(macro_view)}

Full fold and region results are in `phase3_information_set_fold_metrics.csv` and `phase3_information_set_regional_metrics.csv`. Scenario A and Scenario B are never pooled into one score; every skill value was recomputed against persistence from the same scenario, horizon, region and fold.

## Conclusion comparison

- Original Phase 3 positive XGBoost skill by horizon: `{conclusions[ORIGINAL]}`.
- Scenario A positive XGBoost skill by horizon: `{conclusions[SCENARIO_A]}`; conclusion changed relative to original: `{conclusion_changes[SCENARIO_A]}`.
- Scenario B positive XGBoost skill by horizon: `{conclusions[SCENARIO_B]}`; conclusion changed relative to original: `{conclusion_changes[SCENARIO_B]}`.
- Scenario B reuses original Phase 3 XGBoost fold metrics because its PM2.5 information cutoff, targets, corrected folds, features and model-selection criterion are identical. Scenario-matched baselines and skills were regenerated.
- Scenario A was fully regenerated with the explicit `own_pm25_current` feature in every feature group, no current cross-region feature, the same calendar screen, the same three frozen parameter configurations, all eight folds and all three horizons.

## Leakage, embargo, holdout and reproducibility controls

- Target alignment violations: 0 in both scenarios.
- Observation-feature cutoff violations: Scenario A `{cutoff_a['violation_count']}`; Scenario B `{cutoff_b['violation_count']}`.
- Strict training-target embargo checks: `{sum(row['passes'] for row in embargo_checks)}/24`; the shared six-hour embargo remains active before validation and holdout.
- Final-holdout entry counts, Scenario A: `{json.dumps(holdout_a['counts'], sort_keys=True)}`.
- Final-holdout entry counts, Scenario B: `{json.dumps(holdout_b['counts'], sort_keys=True)}`.
- Scenario A feature hashes: `{hash_a_first}` and `{hash_a_second}` (identical: `{hash_a_first == hash_a_second}`).
- Scenario B feature hashes: `{hash_b_first}` and `{hash_b_second}` (identical and equal to original Phase 3: `{hash_b_first == hash_b_second == original_feature_hash}`).
- Original current-cutoff baseline rows reproduced: `{baseline_fidelity['rows_checked']}`; maximum absolute metric difference `{baseline_fidelity['maximum_absolute_metric_difference']}`.
- Raw checksum before and after: `{raw_hash_before}`.
- Scenario A selected encodings: `{json.dumps(encodings_a, sort_keys=True)}`.
- Scenario A selected parameter IDs: `{json.dumps({key: value['parameter_set_id'] for key, value in parameters_a.items()}, sort_keys=True)}`.
- Scenario A search evidence retained: `{len(search_a)}` macro fold rows.

## Phase 4 gate

Phase 4 SHAP is **approved under the declared primary Scenario B operational assumption**, with Scenario A retained as forecast-origin sensitivity evidence. This audit does not start Phase 4. Interpretation must remain model-association analysis, not causal source attribution.
"""
    REPORT_PATH.write_text(report, encoding="utf-8")

    historical_hashes_after = artifact_hashes(historical_paths)
    if historical_hashes_before != historical_hashes_after:
        raise ValueError("A historical Phase 3 artifact was overwritten")
    raw_hash_after = sha256_file(raw_path)
    if raw_hash_after != raw_hash_before:
        raise ValueError("Raw checksum changed during the audit")
    output_hashes = {key: sha256_file(value) for key, value in paths.items()} | {
        "report": sha256_file(REPORT_PATH)
    }
    output_signature = hashlib.sha256(
        json.dumps(output_hashes, sort_keys=True).encode("utf-8")
    ).hexdigest()
    manifest = {
        "run_version": "phase3_information_set_fairness_v1",
        "verdict": verdict,
        "split_version": splits["split_version"],
        "final_holdout_evaluated": False,
        "final_holdout_values_requested_by_loader": False,
        "raw_csv_sha256_before": raw_hash_before,
        "raw_csv_sha256_after": raw_hash_after,
        "publication_latency_documented": False,
        "publication_latency_statement": "PUBLICATION LATENCY NOT DOCUMENTED",
        "primary_scenario": SCENARIO_B,
        "primary_forecast_origin": (
            "Nominal hourly SGT boundary t; observation-backed information cutoff t-1; "
            "target time t+h."
        ),
        "secondary_sensitivity_scenario": SCENARIO_A,
        "original_comparison_asymmetric": True,
        "conclusions": {
            scenario: {str(key): value for key, value in result.items()}
            for scenario, result in conclusions.items()
        },
        "conclusion_changes": {
            scenario: {str(key): value for key, value in result.items()}
            for scenario, result in conclusion_changes.items()
        },
        "phase4_shap_approved": phase4_approved,
        "phase4_started": False,
        "scenario_a": {
            "feature_manifest": feature_manifest_a,
            "feature_cutoff_audit": cutoff_a,
            "selected_calendar_encoding_by_horizon": encodings_a,
            "selected_parameters_by_horizon": parameters_a,
            "parameter_search_configuration_count": 3,
            "feature_generation_hash_run_1": hash_a_first,
            "feature_generation_hash_run_2": hash_a_second,
            "feature_generation_identical": hash_a_first == hash_a_second,
            "holdout_audit": holdout_a,
        },
        "scenario_b": {
            "feature_manifest": feature_manifest_b,
            "feature_cutoff_audit": cutoff_b,
            "feature_generation_hash_run_1": hash_b_first,
            "feature_generation_hash_run_2": hash_b_second,
            "feature_generation_identical": hash_b_first == hash_b_second,
            "feature_hash_matches_original_phase3": hash_b_first == original_feature_hash,
            "holdout_audit": holdout_b,
            "xgboost_output_reuse": (
                "Original Phase 3 XGBoost fold metrics are exactly compatible with the "
                "t-1 observation cutoff; matched baselines and skill were regenerated."
            ),
        },
        "controls": {
            "corrected_folds": 8,
            "horizons": EXPECTED_HORIZONS,
            "embargo_checks": embargo_checks,
            "embargo_checks_passed": sum(row["passes"] for row in embargo_checks),
            "training_validation_embargo_hours": splits["purge_policy"][
                "training_to_validation_embargo_issue_rows"
            ],
            "validation_holdout_embargo_hours": splits["purge_policy"][
                "validation_to_holdout_embargo_issue_rows"
            ],
            "baseline_fidelity": baseline_fidelity,
            "historical_phase3_artifacts_unchanged": (
                historical_hashes_before == historical_hashes_after
            ),
            "historical_phase3_artifact_sha256": historical_hashes_after,
        },
        "official_evidence": [
            {
                "url": "https://www.nea.gov.sg/our-services/pollution-control/air-pollution/faqs",
                "supports": "one-hour average; hourly publication across five regions",
            },
            {
                "url": "https://guide.data.gov.sg/developer-guide/real-time-apis",
                "supports": "hourly PM2.5 API update description; SGT query; regional readings; unit",
            },
            {
                "url": "https://api-open.data.gov.sg/v2/real-time/api/pm25",
                "supports": "live response exposes distinct timestamp and updatedTimestamp fields",
            },
            {
                "url": "https://data.gov.sg/datasets/d_468a8a5ff6ab9b781068bd9aaf8792f8/view",
                "supports": "historical SGT ISO 8601 timestamps and separate Update Timestamp field",
            },
        ],
        "official_evidence_access_date": "2026-07-15",
        "git_commit_at_run": git_commit(),
        "source_files_sha256": {
            str(path.relative_to(ROOT)): sha256_file(path)
            for path in [
                Path(__file__),
                ROOT / "src" / "pm25_forecasting" / "evaluation" / "information_set.py",
                ROOT / "src" / "pm25_forecasting" / "features" / "pm25_features.py",
                config_path,
                split_path,
            ]
        },
        "output_paths": {key: str(value) for key, value in paths.items()}
        | {"report": str(REPORT_PATH)},
        "output_sha256": output_hashes,
        "output_generation_signature": output_signature,
    }
    write_json(MANIFEST_PATH, manifest)
    print(f"Phase 3.1 information-set fairness audit complete: {REPORT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

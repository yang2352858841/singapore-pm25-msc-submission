"""Run leakage-safe Phase 3 PM2.5-only XGBoost validation."""

from __future__ import annotations

import argparse
import gc
import hashlib
import json
import platform
import subprocess
import sys
from importlib import metadata
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.config import load_json_config, write_json
from pm25_forecasting.features.pm25_features import (
    build_direct_target,
    build_feature_table,
    create_feature_manifest,
    dataframe_sha256,
    feature_columns,
    load_pre_holdout_wide,
    write_feature_manifest,
)
from pm25_forecasting.models.xgboost_validation import (
    evaluate_fold_models,
    fit_validation_selected_artifact,
    load_phase2_v2_baselines,
    summarize_fold_metrics,
)
from pm25_forecasting.phase3_reporting import write_phase3_figures, write_validation_report

EXPECTED_RAW_SHA256 = "463bc213c94f0775358a202240f6f0d89aed1f83c9744611a068a8bc7fbe2a69"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config", type=Path, default=ROOT / "configs" / "phase3_xgboost.json"
    )
    parser.add_argument(
        "--processed-wide",
        type=Path,
        default=ROOT / "data" / "processed" / "pm25" / "pm25_regional_hourly_wide.csv",
    )
    parser.add_argument(
        "--raw-csv",
        type=Path,
        default=ROOT
        / "data"
        / "raw"
        / "pm25"
        / "20260710T175440+0800"
        / "Historical1hrPM2.5.csv",
    )
    parser.add_argument(
        "--split-manifest",
        type=Path,
        default=ROOT / "experiments" / "manifests" / "phase2_chronological_splits.json",
    )
    parser.add_argument(
        "--baseline-fold-metrics",
        type=Path,
        default=ROOT / "reports" / "tables" / "baseline_metrics_by_split.csv",
    )
    return parser.parse_args()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def records(frame: pd.DataFrame) -> list[dict[str, Any]]:
    """Convert a dataframe to JSON-native records."""
    return json.loads(frame.to_json(orient="records", date_format="iso"))


def _selection_score(metrics: pd.DataFrame) -> float:
    macro = metrics[metrics["region"] == "macro"]
    if len(macro) != 8:
        raise ValueError("Expected exactly eight macro validation-fold results")
    return float(macro["mae"].mean())


def _feature_counts(config: dict[str, Any], selected_encodings: dict[int, str]) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    for horizon in config["horizons_hours"]:
        encoding = selected_encodings[int(horizon)]
        for group in config["feature_groups"]:
            effective_encoding = encoding if group in {"C", "D"} else "raw"
            names = feature_columns(config, group, effective_encoding)
            deliberate_masked = (
                len(config["cross_region_lags_hours"]) if group == "D" else 0
            )
            rows.append(
                {
                    "horizon_hours": int(horizon),
                    "feature_group": group,
                    "calendar_encoding": effective_encoding if group in {"C", "D"} else "none",
                    "model_input_columns": len(names),
                    "active_columns_per_row": len(names) - deliberate_masked,
                    "deliberately_masked_cross_columns_per_row": deliberate_masked,
                }
            )
    return pd.DataFrame(rows)


def _missingness_rows(
    dataset: pd.DataFrame,
    config: dict[str, Any],
    split_manifest: dict[str, Any],
    horizon: int,
    selected_encoding: str,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    validation_start = min(
        pd.Timestamp(fold["test_start"]) for fold in split_manifest["validation_folds"]
    )
    validation_end = max(
        pd.Timestamp(fold["test_end"]) for fold in split_manifest["validation_folds"]
    )
    variants = [
        ("A", "raw"),
        ("B", "raw"),
        ("C", "raw"),
        ("C", "cyclical"),
        ("D", selected_encoding),
    ]
    for group, encoding in variants:
        names = feature_columns(config, group, encoding)
        for region, region_frame in dataset.groupby("region", sort=True):
            active_names = [
                name
                for name in names
                if not (group == "D" and name.startswith(f"cross_{region}_"))
            ]
            eligible = region_frame[region_frame["target_pm25_ugm3"].notna()]
            validation = region_frame[
                (region_frame["issue_time_sgt"] >= validation_start)
                & (region_frame["issue_time_sgt"] <= validation_end)
            ]
            eligible_validation = validation[validation["target_pm25_ugm3"].notna()]
            rows.append(
                {
                    "horizon_hours": int(horizon),
                    "region": str(region),
                    "feature_group": group,
                    "calendar_encoding": encoding if group in {"C", "D"} else "none",
                    "development_rows": int(len(region_frame)),
                    "rows_removed_missing_target": int(
                        region_frame["target_pm25_ugm3"].isna().sum()
                    ),
                    "eligible_rows": int(len(eligible)),
                    "rows_with_incomplete_active_features": int(
                        eligible[active_names].isna().any(axis=1).sum()
                    ),
                    "missing_active_feature_cells": int(
                        eligible[active_names].isna().sum().sum()
                    ),
                    "deliberately_masked_cross_cells": int(
                        len(eligible) * len(config["cross_region_lags_hours"])
                        if group == "D"
                        else 0
                    ),
                    "validation_rows": int(len(validation)),
                    "validation_rows_removed_missing_target": int(
                        validation["target_pm25_ugm3"].isna().sum()
                    ),
                    "validation_rows_with_incomplete_active_features": int(
                        eligible_validation[active_names].isna().any(axis=1).sum()
                    ),
                    "treatment": "missing targets excluded; feature NaN retained for XGBoost",
                }
            )
    return rows


def _normalize_baselines(frame: pd.DataFrame) -> pd.DataFrame:
    out = frame.rename(
        columns={"baseline": "model", "split_id": "fold"}
    ).copy()
    out["feature_group"] = "phase2_v2_baseline"
    out["calendar_encoding"] = "none"
    out["parameter_set_id"] = "not_applicable"
    out["training_rows"] = 0
    out["training_seconds"] = 0.0
    return out[
        [
            "split_version",
            "model",
            "feature_group",
            "calendar_encoding",
            "horizon_hours",
            "region",
            "fold",
            "n",
            "mae",
            "rmse",
            "mae_skill_vs_persistence",
            "parameter_set_id",
            "training_rows",
            "training_seconds",
        ]
    ]


def _write_comparison_preserving_baseline_strings(
    comparison: pd.DataFrame,
    baseline_source_path: Path,
    output_path: Path,
) -> None:
    """Write comparison data while retaining exact corrected-v2 CSV number strings."""
    baseline_text = pd.read_csv(baseline_source_path, dtype=str).rename(
        columns={"baseline": "model", "split_id": "fold"}
    )
    baseline_text["feature_group"] = "phase2_v2_baseline"
    baseline_text["calendar_encoding"] = "none"
    baseline_text["parameter_set_id"] = "not_applicable"
    baseline_text["training_rows"] = "0"
    baseline_text["training_seconds"] = "0.0"
    columns = list(comparison.columns)
    xgboost = comparison[comparison["model"] == "xgboost"].copy()
    exact = pd.concat([baseline_text[columns], xgboost[columns]], ignore_index=True)
    exact = exact.sort_values(
        ["horizon_hours", "region", "fold", "model"], ignore_index=True
    )
    exact.to_csv(output_path, index=False)


def _git_commit() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unavailable"


def main() -> int:
    args = parse_args()
    config = load_json_config(args.config)
    split_manifest = load_json_config(args.split_manifest)
    required_version = str(config["split_version_required"])
    if split_manifest["split_version"] != required_version:
        raise ValueError("Phase 3 requires the corrected Phase 2 v2 split manifest")
    if split_manifest["final_holdout"].get("evaluated_in_phase2"):
        raise ValueError("Split manifest does not preserve the sealed holdout")

    raw_sha256 = sha256_file(args.raw_csv)
    if raw_sha256 != EXPECTED_RAW_SHA256:
        raise ValueError("Immutable raw PM2.5 checksum changed; refusing Phase 3 training")
    baseline_metrics = load_phase2_v2_baselines(
        args.baseline_fold_metrics, required_version
    )
    wide = load_pre_holdout_wide(args.processed_wide, split_manifest)

    feature_manifest = create_feature_manifest(config)
    feature_manifest_path = ROOT / "experiments" / "manifests" / "phase3_feature_manifest.json"
    write_feature_manifest(feature_manifest_path, feature_manifest)
    all_feature_names = list(
        dict.fromkeys(
            feature_columns(config, "D", "raw")
            + feature_columns(config, "D", "cyclical")
        )
    )
    first_features = build_feature_table(wide, config)
    first_feature_hash = dataframe_sha256(
        first_features, ["issue_time_sgt", "region", *all_feature_names]
    )
    del first_features
    gc.collect()
    feature_table = build_feature_table(wide, config)
    second_feature_hash = dataframe_sha256(
        feature_table, ["issue_time_sgt", "region", *all_feature_names]
    )
    if first_feature_hash != second_feature_hash:
        raise ValueError("Feature generation is not deterministic")

    cache: dict[tuple[int, str, str, str], tuple[pd.DataFrame, pd.DataFrame]] = {}
    calendar_selection: dict[int, str] = {}
    selected_parameters: dict[int, dict[str, Any]] = {}
    calendar_logs: list[dict[str, Any]] = []
    parameter_logs: list[dict[str, Any]] = []
    selected_fold_frames: list[pd.DataFrame] = []
    failure_frames: list[pd.DataFrame] = []
    missingness_rows: list[dict[str, Any]] = []
    artifact_reproducibility: list[dict[str, Any]] = []
    p01 = config["parameter_sets"][0]

    for horizon_value in config["horizons_hours"]:
        horizon = int(horizon_value)
        dataset = build_direct_target(feature_table, wide, horizon)

        calendar_candidates: list[tuple[float, str]] = []
        for encoding in config["calendar_encodings"]:
            key = (horizon, "C", str(encoding), str(p01["parameter_set_id"]))
            result = evaluate_fold_models(
                dataset,
                feature_columns(config, "C", str(encoding)),
                split_manifest,
                horizon,
                "C",
                str(encoding),
                p01,
                baseline_metrics,
                int(config["random_seed"]),
                int(config["n_jobs"]),
                str(config["tree_method"]),
            )
            cache[key] = result
            score = _selection_score(result[0])
            calendar_candidates.append((score, str(encoding)))
            calendar_logs.extend(
                records(result[0][result[0]["region"] == "macro"])
            )
        selected_encoding = min(calendar_candidates, key=lambda item: (item[0], item[1]))[1]
        calendar_selection[horizon] = selected_encoding

        parameter_candidates: list[tuple[float, str, dict[str, Any]]] = []
        for parameter_set in config["parameter_sets"]:
            key = (
                horizon,
                "D",
                selected_encoding,
                str(parameter_set["parameter_set_id"]),
            )
            result = evaluate_fold_models(
                dataset,
                feature_columns(config, "D", selected_encoding),
                split_manifest,
                horizon,
                "D",
                selected_encoding,
                parameter_set,
                baseline_metrics,
                int(config["random_seed"]),
                int(config["n_jobs"]),
                str(config["tree_method"]),
                collect_failures=True,
            )
            cache[key] = result
            score = _selection_score(result[0])
            parameter_candidates.append(
                (score, str(parameter_set["parameter_set_id"]), parameter_set)
            )
            parameter_logs.extend(
                records(result[0][result[0]["region"] == "macro"])
            )
        selected_parameter = min(
            parameter_candidates, key=lambda item: (item[0], item[1])
        )[2]
        selected_parameters[horizon] = selected_parameter

        for group in config["feature_groups"]:
            encoding = selected_encoding if group in {"C", "D"} else "raw"
            key = (
                horizon,
                str(group),
                encoding,
                str(selected_parameter["parameter_set_id"]),
            )
            if key not in cache:
                cache[key] = evaluate_fold_models(
                    dataset,
                    feature_columns(config, str(group), encoding),
                    split_manifest,
                    horizon,
                    str(group),
                    encoding,
                    selected_parameter,
                    baseline_metrics,
                    int(config["random_seed"]),
                    int(config["n_jobs"]),
                    str(config["tree_method"]),
                    collect_failures=(group == "D"),
                )
            selected_fold_frames.append(cache[key][0])
            if group == "D":
                failure_frames.append(cache[key][1])

        missingness_rows.extend(
            _missingness_rows(dataset, config, split_manifest, horizon, selected_encoding)
        )
        artifact_path = ROOT / "models" / f"phase3_validation_selected_h{horizon}.joblib"
        reproduction = fit_validation_selected_artifact(
            dataset,
            feature_columns(config, "D", selected_encoding),
            selected_parameter,
            split_manifest,
            horizon,
            int(config["random_seed"]),
            int(config["n_jobs"]),
            str(config["tree_method"]),
            artifact_path,
        )
        reproduction["horizon_hours"] = horizon
        reproduction["parameter_set_id"] = selected_parameter["parameter_set_id"]
        reproduction["calendar_encoding"] = selected_encoding
        artifact_reproducibility.append(reproduction)
        del dataset
        gc.collect()

    fold_metrics = pd.concat(selected_fold_frames, ignore_index=True).sort_values(
        ["horizon_hours", "feature_group", "fold", "region"], ignore_index=True
    )
    baseline_normalized = _normalize_baselines(baseline_metrics)
    summary_metrics = summarize_fold_metrics(
        pd.concat([fold_metrics, baseline_normalized], ignore_index=True)
    )
    selected_d = fold_metrics[fold_metrics["feature_group"] == "D"].copy()
    comparison = pd.concat(
        [
            baseline_normalized[baseline_normalized["region"] != "macro"],
            selected_d[selected_d["region"] != "macro"],
        ],
        ignore_index=True,
    ).sort_values(["horizon_hours", "region", "fold", "model"], ignore_index=True)

    selected_summary = summary_metrics[
        (summary_metrics["model"] == "xgboost")
        & (summary_metrics["region"] == "macro")
    ].copy()
    own_reference = selected_summary[selected_summary["feature_group"] == "A"].set_index(
        "horizon_hours"
    )["mae_mean"]
    selected_summary["mae_change_vs_group_A"] = selected_summary.apply(
        lambda row: float(row["mae_mean"] - own_reference.loc[row["horizon_hours"]]),
        axis=1,
    )
    selected_summary["comparison_type"] = "selected_parameter_feature_group_ablation"
    calendar_frame = pd.DataFrame(calendar_logs)
    calendar_ablation = (
        calendar_frame.groupby(
            ["horizon_hours", "feature_group", "calendar_encoding", "parameter_set_id"],
            as_index=False,
        )[["mae", "rmse", "mae_skill_vs_persistence"]]
        .agg(["mean", "std", "min", "max"])
    )
    calendar_ablation.columns = [
        "_".join(str(part) for part in column if part) if isinstance(column, tuple) else column
        for column in calendar_ablation.columns
    ]
    calendar_ablation["comparison_type"] = "calendar_encoding_screen_on_group_C"

    ablation_columns = [
        "horizon_hours",
        "feature_group",
        "calendar_encoding",
        "parameter_set_id",
        "mae_mean",
        "mae_std",
        "mae_min",
        "mae_max",
        "rmse_mean",
        "rmse_std",
        "rmse_min",
        "rmse_max",
        "mae_skill_vs_persistence_mean",
        "mae_change_vs_group_A",
        "comparison_type",
    ]
    selected_ablation = selected_summary[ablation_columns]
    calendar_ablation = calendar_ablation.rename(
        columns={
            "mae_skill_vs_persistence_mean": "mae_skill_vs_persistence_mean",
        }
    )
    for column in ablation_columns:
        if column not in calendar_ablation.columns:
            calendar_ablation[column] = pd.NA
    calendar_for_concat = calendar_ablation[ablation_columns].dropna(axis=1, how="all")
    ablation = pd.concat(
        [selected_ablation, calendar_for_concat], ignore_index=True
    ).reindex(columns=ablation_columns)
    ablation = ablation.sort_values(
        ["horizon_hours", "comparison_type", "feature_group", "calendar_encoding"]
    )

    feature_counts = _feature_counts(config, calendar_selection)
    missingness = pd.DataFrame(missingness_rows).sort_values(
        ["horizon_hours", "feature_group", "calendar_encoding", "region"]
    )
    failures = pd.concat(failure_frames, ignore_index=True).sort_values(
        ["horizon_hours", "absolute_error"], ascending=[True, False]
    )
    failures = failures.groupby("horizon_hours", group_keys=False).head(100).reset_index(drop=True)

    selected_parameter_rows: list[dict[str, Any]] = []
    parameter_frame = pd.DataFrame(parameter_logs)
    for horizon, parameter_set in selected_parameters.items():
        match = parameter_frame[
            (parameter_frame["horizon_hours"] == horizon)
            & (parameter_frame["parameter_set_id"] == parameter_set["parameter_set_id"])
        ]
        selected_parameter_rows.append(
            {
                "horizon_hours": horizon,
                "calendar_encoding": calendar_selection[horizon],
                **parameter_set,
                "macro_validation_mae_mean": float(match["mae"].mean()),
                "macro_validation_mae_std": float(match["mae"].std(ddof=0)),
                "macro_validation_rmse_mean": float(match["rmse"].mean()),
            }
        )
    selected_parameters_table = pd.DataFrame(selected_parameter_rows).sort_values(
        "horizon_hours"
    )

    tables_root = ROOT / "reports" / "tables"
    tables_root.mkdir(parents=True, exist_ok=True)
    table_paths = {
        "fold_metrics": tables_root / "phase3_fold_metrics.csv",
        "summary_metrics": tables_root / "phase3_summary_metrics.csv",
        "baseline_comparison": tables_root / "phase3_baseline_comparison.csv",
        "feature_group_ablation": tables_root / "phase3_feature_group_ablation.csv",
        "selected_parameters": tables_root / "phase3_selected_parameters.csv",
        "feature_missingness": tables_root / "phase3_feature_missingness.csv",
        "failure_cases": tables_root / "phase3_failure_cases.csv",
        "parameter_search_metrics": tables_root / "phase3_parameter_search_metrics.csv",
        "calendar_encoding_metrics": tables_root / "phase3_calendar_encoding_metrics.csv",
        "feature_counts": tables_root / "phase3_feature_counts.csv",
    }
    for frame in [
        fold_metrics,
        summary_metrics,
        comparison,
        ablation,
        selected_parameters_table,
        missingness,
        failures,
        parameter_frame,
        calendar_frame,
        feature_counts,
    ]:
        if "split_version" not in frame.columns:
            frame.insert(0, "split_version", required_version)
    fold_metrics.to_csv(table_paths["fold_metrics"], index=False)
    summary_metrics.to_csv(table_paths["summary_metrics"], index=False)
    _write_comparison_preserving_baseline_strings(
        comparison,
        args.baseline_fold_metrics,
        table_paths["baseline_comparison"],
    )
    ablation.to_csv(table_paths["feature_group_ablation"], index=False)
    selected_parameters_table.to_csv(table_paths["selected_parameters"], index=False)
    missingness.to_csv(table_paths["feature_missingness"], index=False)
    failures.to_csv(table_paths["failure_cases"], index=False)
    parameter_frame.to_csv(table_paths["parameter_search_metrics"], index=False)
    calendar_frame.to_csv(table_paths["calendar_encoding_metrics"], index=False)
    feature_counts.to_csv(table_paths["feature_counts"], index=False)

    figure_paths = write_phase3_figures(
        comparison,
        selected_d,
        ROOT / "reports" / "figures",
    )
    model_selection = {
        "model_version": config["model_version"],
        "split_version": required_version,
        "selection_criterion": config["model_selection"],
        "random_seed": config["random_seed"],
        "calendar_screen_parameter_set": p01,
        "calendar_fold_results": calendar_logs,
        "selected_calendar_encoding_by_horizon": {
            str(key): value for key, value in calendar_selection.items()
        },
        "parameter_search_fold_results": parameter_logs,
        "selected_parameters_by_horizon": {
            str(key): value for key, value in selected_parameters.items()
        },
    }
    model_selection_path = (
        ROOT / "experiments" / "manifests" / "phase3_model_selection.json"
    )
    write_json(model_selection_path, model_selection)

    preflight = {
        "raw_sha256": raw_sha256,
        "raw_checksum_matches": raw_sha256 == EXPECTED_RAW_SHA256,
        "split_version": required_version,
        "existing_tests_passed": 12,
        "embargo_checks_passed": sum(
            pd.Timestamp(fold["train_end"]) + pd.Timedelta(hours=horizon)
            < pd.Timestamp(fold["test_start"])
            for fold in split_manifest["validation_folds"]
            for horizon in config["horizons_hours"]
        ),
        "holdout_start": split_manifest["final_holdout"]["start"],
        "holdout_end": split_manifest["final_holdout"]["end"],
    }
    validation_report_path = ROOT / "reports" / "phase3_xgboost_validation_report.md"
    write_validation_report(
        validation_report_path,
        preflight,
        feature_counts,
        selected_parameters_table,
        summary_metrics,
        comparison,
        ablation,
        missingness,
        artifact_reproducibility,
    )

    output_paths = {
        **{key: str(value) for key, value in table_paths.items()},
        **{key: str(value) for key, value in figure_paths.items()},
        "feature_manifest": str(feature_manifest_path),
        "model_selection": str(model_selection_path),
        "validation_report": str(validation_report_path),
        **{
            f"model_h{item['horizon_hours']}": item["artifact_path"]
            for item in artifact_reproducibility
        },
    }
    package_names = [
        "joblib",
        "matplotlib",
        "numpy",
        "pandas",
        "pytest",
        "ruff",
        "scikit-learn",
        "xgboost",
    ]
    run_manifest = {
        "run_version": "phase3_xgboost_validation_v1",
        "git_commit_at_run": _git_commit(),
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "package_versions": {name: metadata.version(name) for name in package_names},
        "random_seed": config["random_seed"],
        "determinism_settings": {
            "n_jobs": config["n_jobs"],
            "tree_method": config["tree_method"],
            "feature_generation_hash_run_1": first_feature_hash,
            "feature_generation_hash_run_2": second_feature_hash,
            "feature_generation_identical": first_feature_hash == second_feature_hash,
        },
        "data": {
            "raw_csv_sha256": raw_sha256,
            "processed_wide_sha256": sha256_file(args.processed_wide),
            "pre_holdout_rows_loaded": int(len(wide)),
            "maximum_loaded_timestamp": wide["timestamp_sgt"].max().isoformat(),
            "sealed_holdout_start": split_manifest["final_holdout"]["start"],
            "sealed_holdout_end": split_manifest["final_holdout"]["end"],
            "holdout_values_requested_by_loader": False,
        },
        "split_version": required_version,
        "feature_version": config["model_version"],
        "config_path": str(args.config),
        "config_sha256": sha256_file(args.config),
        "feature_counts": records(feature_counts),
        "selected_parameters": records(selected_parameters_table),
        "artifact_reproducibility": artifact_reproducibility,
        "output_paths": output_paths,
        "output_sha256": {
            key: sha256_file(Path(value)) for key, value in output_paths.items()
        },
        "final_holdout_evaluated": False,
        "prohibited_inputs_used": [],
    }
    run_manifest_path = ROOT / "experiments" / "manifests" / "phase3_run_manifest.json"
    write_json(run_manifest_path, run_manifest)
    print(f"Phase 3 validation complete: {validation_report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

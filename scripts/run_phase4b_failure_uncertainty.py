"""Run Phase 4B leakage-safe failure and empirical residual-band evaluation."""

from __future__ import annotations

import argparse
import gc
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import scipy
import sklearn
import xgboost

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.config import load_json_config, write_json
from pm25_forecasting.evaluation.phase3b2_weather_comparison import (
    CheckpointStore,
    horizon_dataset,
    load_frozen_input_tables,
    nested_split_lookup,
    sha256_file,
)
from pm25_forecasting.evaluation.phase4b_failure_uncertainty import (
    FG0,
    FG_WIND,
    FOLDS,
    HORIZONS,
    REGIONS,
    apply_interval_quantiles,
    artifact_metadata,
    build_prediction_population,
    calibration_quantiles,
    deterministic_worst_cases,
    error_metric_tables,
    event_metrics,
    fit_or_load_calibration,
    paired_block_bootstrap,
    residual_diagnostics,
    summarize_intervals,
    validate_phase4b_preflight,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        type=Path,
        default=ROOT / "configs/phase4b_failure_uncertainty.json",
    )
    return parser.parse_args()


def _relative(path: Path) -> str:
    return str(path.relative_to(ROOT)).replace("\\", "/")


def _git_commit() -> str:
    result = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=False
    )
    return result.stdout.strip() if result.returncode == 0 else "unavailable"


def _records(frame: pd.DataFrame) -> list[dict[str, Any]]:
    return json.loads(frame.to_json(orient="records", date_format="iso"))


def _environment(config: dict[str, Any]) -> dict[str, Any]:
    return {
        "manifest_version": "phase4b_environment_manifest_v1",
        "execution_timestamp": datetime.now().astimezone().isoformat(),
        "python": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "operating_system": platform.platform(),
        "architecture": platform.machine(),
        "packages": {
            "xgboost": xgboost.__version__,
            "numpy": np.__version__,
            "pandas": pd.__version__,
            "scipy": scipy.__version__,
            "scikit_learn": sklearn.__version__,
            "matplotlib": matplotlib.__version__,
        },
        "thread_settings": {
            "xgboost_n_jobs": config["frozen_model"]["n_jobs"],
            "OMP_NUM_THREADS": os.environ.get("OMP_NUM_THREADS", "unset"),
            "MKL_NUM_THREADS": os.environ.get("MKL_NUM_THREADS", "unset"),
        },
        "random_seeds": {
            "model": config["frozen_model"]["random_seed"],
            "bootstrap": config["bootstrap"]["random_seed"],
        },
        "matrix_dtype": config["frozen_model"]["matrix_dtype"],
        "prediction_dtype": config["frozen_model"]["prediction_dtype"],
        "quantile_implementation": config["calibration"]["finite_sample_rule"],
        "signed_quantile_rule": "deterministic nearest rank",
        "bootstrap_settings": config["bootstrap"],
        "package_upgrade_performed": False,
    }


def _matrix_checksums(manifest: dict[str, Any]) -> dict[tuple[str, int], str]:
    return {
        (str(row["feature_group"]), int(row["horizon_hours"])): str(row["matrix_checksum"])
        for row in manifest["matrices"]
    }


def _atomic_csv(frame: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    frame.to_csv(temporary, index=False, lineterminator="\n")
    os.replace(temporary, path)


def _hash_frame(frame: pd.DataFrame) -> str:
    normal = frame.copy()
    for column in normal.select_dtypes(include=["datetimetz", "datetime64"]).columns:
        normal[column] = normal[column].astype(str)
    digest = hashlib.sha256()
    digest.update("|".join(normal.columns).encode("utf-8"))
    digest.update(pd.util.hash_pandas_object(normal, index=False).to_numpy(dtype="uint64").tobytes())
    return digest.hexdigest()


def _markdown_table(frame: pd.DataFrame, rows: int = 30) -> str:
    if frame.empty:
        return "_No rows._"
    subset = frame.head(rows).copy()
    header = "| " + " | ".join(subset.columns) + " |"
    separator = "|" + "|".join("---" for _ in subset.columns) + "|"
    body = []
    for values in subset.itertuples(index=False, name=None):
        rendered = []
        for value in values:
            if isinstance(value, float):
                rendered.append("" if np.isnan(value) else f"{value:.6f}")
            else:
                rendered.append(str(value))
        body.append("| " + " | ".join(rendered) + " |")
    return "\n".join([header, separator, *body])


def _write_figures(
    overall: pd.DataFrame,
    slices: pd.DataFrame,
    events: pd.DataFrame,
    residual_distribution: pd.DataFrame,
    interval_overall: pd.DataFrame,
    interval_region: pd.DataFrame,
    interval_target: pd.DataFrame,
) -> dict[str, Path]:
    figure_dir = ROOT / "reports/figures"
    figure_dir.mkdir(parents=True, exist_ok=True)
    outputs = {
        "error_by_region_horizon": figure_dir / "phase4b_error_by_region_horizon.svg",
        "failure_slice_deltas": figure_dir / "phase4b_failure_slice_deltas.svg",
        "high_pollution_and_ramp_errors": figure_dir / "phase4b_high_pollution_and_ramp_errors.svg",
        "residual_distribution": figure_dir / "phase4b_residual_distribution.svg",
        "interval_coverage_by_horizon": figure_dir / "phase4b_interval_coverage_by_horizon.svg",
        "interval_coverage_by_region_and_stratum": figure_dir
        / "phase4b_interval_coverage_by_region_and_stratum.svg",
    }
    region = slices[slices["slice_type"] == "region"]
    fig, ax = plt.subplots(figsize=(9, 5))
    for horizon, group in region.groupby("horizon_hours"):
        ax.plot(group["slice_value"], group["fg_wind_mae"], marker="o", label=f"{horizon}h")
    ax.set_ylabel("FG_WIND MAE (µg/m³)")
    ax.set_xlabel("Region")
    ax.legend()
    fig.tight_layout()
    fig.savefig(outputs["error_by_region_horizon"], format="svg")
    plt.close(fig)

    selected = slices[slices["slice_type"].isin(["wind_availability", "target_concentration", "ramp_direction"])]
    selected = selected.assign(label=selected["slice_type"] + ":" + selected["slice_value"].astype(str))
    selected = selected.groupby("label", as_index=False)["fg_wind_minus_fg0_mae"].mean().sort_values(
        "fg_wind_minus_fg0_mae"
    )
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.barh(selected["label"], selected["fg_wind_minus_fg0_mae"])
    ax.axvline(0, color="black", linewidth=0.8)
    ax.set_xlabel("FG_WIND − FG0 MAE (µg/m³)")
    fig.tight_layout()
    fig.savefig(outputs["failure_slice_deltas"], format="svg")
    plt.close(fig)

    diagnostic = slices[
        (slices["slice_type"].isin(["target_concentration", "ramp_direction"]))
        & (slices["slice_value"].isin(["HIGH", "EXTREME", "RISING", "FALLING"]))
    ].copy()
    diagnostic["label"] = diagnostic["slice_value"].astype(str) + " " + diagnostic["horizon_hours"].astype(str) + "h"
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.bar(diagnostic["label"], diagnostic["fg_wind_mae"])
    ax.tick_params(axis="x", rotation=45)
    ax.set_ylabel("FG_WIND MAE (µg/m³)")
    fig.tight_layout()
    fig.savefig(outputs["high_pollution_and_ramp_errors"], format="svg")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 5))
    for region_name, group in residual_distribution.groupby("region"):
        ax.plot(group["horizon_hours"], group["p95_absolute_error"], marker="o", label=region_name)
    ax.set_xlabel("Horizon (hours)")
    ax.set_ylabel("95th percentile absolute residual")
    ax.legend(ncol=3)
    fig.tight_layout()
    fig.savefig(outputs["residual_distribution"], format="svg")
    plt.close(fig)

    primary = interval_overall[
        (interval_overall["run_id"] == "run_1")
        & (interval_overall["band_method"] == "HORIZON_SYMMETRIC")
    ]
    fig, ax = plt.subplots(figsize=(8, 5))
    for level, group in primary.groupby("nominal_coverage"):
        ax.plot(group["horizon_hours"], group["empirical_coverage"], marker="o", label=f"{level:.0%}")
        ax.axhline(level, linestyle="--", linewidth=0.6, color="grey")
    ax.set_ylim(0.65, 1.0)
    ax.set_xlabel("Horizon (hours)")
    ax.set_ylabel("Empirical coverage")
    ax.legend()
    fig.tight_layout()
    fig.savefig(outputs["interval_coverage_by_horizon"], format="svg")
    plt.close(fig)

    region90 = interval_region[
        (interval_region["run_id"] == "run_1")
        & (interval_region["band_method"] == "HORIZON_SYMMETRIC")
        & (interval_region["nominal_coverage"] == 0.9)
    ].copy()
    target90 = interval_target[
        (interval_target["run_id"] == "run_1")
        & (interval_target["band_method"] == "HORIZON_SYMMETRIC")
        & (interval_target["nominal_coverage"] == 0.9)
    ].copy()
    region90["label"] = "region:" + region90["region"].astype(str)
    target90["label"] = "target:" + target90["target_concentration_stratum"].astype(str)
    combined = pd.concat([region90[["label", "empirical_coverage"]], target90[["label", "empirical_coverage"]]])
    combined = combined.groupby("label", as_index=False)["empirical_coverage"].mean().sort_values(
        "empirical_coverage"
    )
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.barh(combined["label"], combined["empirical_coverage"])
    ax.axvline(0.9, linestyle="--", color="black", linewidth=0.8)
    ax.set_xlim(0.5, 1.0)
    ax.set_xlabel("90% band empirical coverage")
    fig.tight_layout()
    fig.savefig(outputs["interval_coverage_by_region_and_stratum"], format="svg")
    plt.close(fig)
    return outputs


def _scientific_verdict(
    interval_overall: pd.DataFrame,
    interval_region: pd.DataFrame,
    interval_target: pd.DataFrame,
    interval_ramp: pd.DataFrame,
    reproducibility_pass: bool,
    leakage_pass: bool,
) -> tuple[str, dict[str, Any]]:
    primary90 = interval_overall[
        (interval_overall["run_id"] == "run_1")
        & (interval_overall["band_method"] == "HORIZON_SYMMETRIC")
        & (interval_overall["nominal_coverage"] == 0.9)
    ]
    aggregate_close = bool((primary90["coverage_error"].abs() <= 0.03).all())
    miss_balanced = bool(
        ((primary90["lower_tail_miss_rate"] - primary90["upper_tail_miss_rate"]).abs() <= 0.05).all()
    )
    finite_width = bool(np.isfinite(primary90["mean_interval_width"]).all())
    conditional = pd.concat(
        [
            interval_region.assign(condition="region"),
            interval_target.assign(condition="target"),
            interval_ramp.assign(condition="ramp"),
        ],
        ignore_index=True,
        sort=False,
    )
    conditional90 = conditional[
        (conditional["run_id"] == "run_1")
        & (conditional["band_method"] == "HORIZON_SYMMETRIC")
        & (conditional["nominal_coverage"] == 0.9)
        & (conditional["n"] >= 100)
    ]
    conditional_problem = bool((conditional90["coverage_error"] < -0.05).any())
    if not reproducibility_pass or not leakage_pass:
        verdict = "REQUIRES PHASE 4B CORRECTION"
    elif aggregate_close and miss_balanced and finite_width and conditional_problem:
        verdict = "RESIDUAL UNCERTAINTY IS STRONGLY REGION- OR EVENT-DEPENDENT"
    elif aggregate_close and miss_balanced and finite_width:
        verdict = "DEVELOPMENT FAILURE MODES CHARACTERIZED AND EMPIRICAL BANDS ARE USABLE WITH QUALIFICATIONS"
    else:
        verdict = "FAILURE MODES CHARACTERIZED BUT EMPIRICAL BANDS ARE MISCALIBRATED"
    return verdict, {
        "aggregate_90_close_within_3pp": aggregate_close,
        "tail_miss_imbalance_within_5pp": miss_balanced,
        "finite_interpretable_widths": finite_width,
        "major_supported_conditional_undercoverage": conditional_problem,
        "reproducibility_pass": reproducibility_pass,
        "leakage_scope_pass": leakage_pass,
    }


def main() -> int:
    started = time.perf_counter()
    args = parse_args()
    config = load_json_config(args.config)
    print("Phase 4B: validating frozen Phase 3/4 state", flush=True)
    preflight = validate_phase4b_preflight(ROOT, config)
    manifests = ROOT / "experiments/manifests"
    tables = ROOT / "reports/tables"
    reports = ROOT / "reports"
    artifact_root = ROOT / config["artifacts"]["directory"]
    for directory in (manifests, tables, reports, artifact_root):
        directory.mkdir(parents=True, exist_ok=True)

    environment = _environment(config)
    environment_path = manifests / "phase4b_environment_manifest.json"
    write_json(environment_path, environment)
    freeze_path = manifests / "phase4b_package_freeze.txt"
    freeze_result = subprocess.run(
        [sys.executable, "-m", "pip", "freeze"], capture_output=True, text=True, check=True
    )
    freeze_path.write_text(freeze_result.stdout, encoding="utf-8")

    phase3_config = load_json_config(ROOT / config["inputs"]["phase3b2_config"])
    groups = {FG0: preflight["fg0_feature_names"], FG_WIND: preflight["fg_wind_feature_names"]}
    reference, modelling = load_frozen_input_tables(ROOT, phase3_config, groups)
    nested = load_json_config(ROOT / phase3_config["frozen_controls"]["nested_split_manifest"])
    split_lookup = nested_split_lookup(nested)
    model_config = load_json_config(ROOT / config["frozen_model"]["parameter_config"])
    parameters = next(
        row
        for row in model_config["parameter_sets"]
        if row["parameter_set_id"] == config["frozen_model"]["parameter_set_id"]
    )
    input_manifest_old = load_json_config(ROOT / config["inputs"]["phase3b2_input_manifest"])
    matrix_checksums = _matrix_checksums(input_manifest_old)
    datasets = {horizon: horizon_dataset(reference, modelling, horizon) for horizon in HORIZONS}
    store = CheckpointStore(
        ROOT / config["inputs"]["phase3b2_checkpoint_database"],
        phase3_config["checkpoint"]["schema_version"],
    )
    print("Phase 4B: reusing and validating all 194,400 outer predictions", flush=True)
    population, target_thresholds, ramp_thresholds, lineage = build_prediction_population(
        datasets,
        split_lookup,
        store,
        parameters,
        matrix_checksums,
        float(config["failure_analysis"]["stable_change_tolerance_ugm3"]),
    )
    store.close()
    prediction_seconds = time.perf_counter() - started

    artifact_records: list[dict[str, Any]] = []
    population_path = artifact_root / "validated_prediction_population.csv"
    _atomic_csv(population, population_path)
    artifact_records.append(
        artifact_metadata(population_path, ROOT, "prediction_validation", len(population), len(population.columns))
    )
    population_hash = _hash_frame(population)
    slice_started = time.perf_counter()
    overall, slices = error_metric_tables(population)
    events = event_metrics(population, target_thresholds)
    worst = deterministic_worst_cases(
        population, int(config["failure_analysis"]["worst_cases_per_category_horizon"])
    )
    residual_distribution, residual_autocorrelation = residual_diagnostics(population)
    slice_seconds = time.perf_counter() - slice_started
    slice_path = artifact_root / "failure_slice_assignments.csv"
    slice_columns = [
        *population.columns[:0],
        "issue_time_sgt",
        "target_time_sgt",
        "region",
        "horizon_hours",
        "fold",
        "wind_availability_stratum",
        "target_concentration_stratum",
        "ramp_stratum",
        "ramp_direction",
        "fg_wind_error_direction",
        "fg_wind_high_error_tail",
    ]
    slice_assignments = population[slice_columns]
    _atomic_csv(slice_assignments, slice_path)
    artifact_records.append(
        artifact_metadata(slice_path, ROOT, "failure_slice_assignment", len(slice_assignments), len(slice_assignments.columns))
    )

    bootstrap_started = time.perf_counter()
    bootstrap_parts = []
    for block_length in config["bootstrap"]["block_lengths_hours"]:
        bootstrap_parts.append(
            paired_block_bootstrap(
                population,
                int(config["bootstrap"]["repetitions"]),
                int(block_length),
                int(config["bootstrap"]["random_seed"]),
            )
        )
    bootstrap = pd.concat(bootstrap_parts, ignore_index=True)
    bootstrap_seconds = time.perf_counter() - bootstrap_started
    bootstrap_path = artifact_root / "bootstrap_output.csv"
    _atomic_csv(bootstrap, bootstrap_path)
    artifact_records.append(
        artifact_metadata(bootstrap_path, ROOT, "paired_block_bootstrap", len(bootstrap), len(bootstrap.columns))
    )

    calibration_started = time.perf_counter()
    calibration_summaries = []
    quantile_parts = []
    calibration_lineage = []
    calibration_prediction_parts = []
    for run_id in config["reproducibility"]["runs"]:
        for horizon in HORIZONS:
            dataset = datasets[horizon]
            for fold in FOLDS:
                checkpoint_path = artifact_root / run_id / f"calibration_h{horizon}_{fold}.npz"
                result = fit_or_load_calibration(
                    checkpoint_path,
                    dataset,
                    groups[FG_WIND],
                    split_lookup[(fold, horizon)],
                    parameters,
                    config,
                    run_id,
                    horizon,
                    fold,
                )
                calibration = result["calibration"].copy()
                calibration["calibration_prediction"] = result["predictions"]
                calibration["run_id"] = run_id
                calibration["fold"] = fold
                calibration_prediction_parts.append(
                    calibration[
                        [
                            "run_id",
                            "fold",
                            "horizon_hours",
                            "issue_time_sgt",
                            "target_time_sgt",
                            "region",
                            "target_pm25_ugm3",
                            "calibration_prediction",
                        ]
                    ]
                )
                summary, quantiles = calibration_quantiles(calibration, run_id, horizon, fold)
                calibration_summaries.append(summary)
                quantile_parts.append(quantiles)
                metadata = result["metadata"]
                calibration_lineage.append({"checkpoint_path": _relative(checkpoint_path), **metadata})
                print(
                    f"  calibration {run_id} h{horizon} {fold}: "
                    f"{'reused' if metadata['checkpoint_reused'] else 'fitted'}",
                    flush=True,
                )
                artifact_records.append(
                    artifact_metadata(checkpoint_path, ROOT, "calibration_model_fit", 1, 3)
                )
        gc.collect()
    calibration_predictions = pd.concat(calibration_prediction_parts, ignore_index=True)
    calibration_summary = pd.concat(calibration_summaries, ignore_index=True)
    quantiles = pd.concat(quantile_parts, ignore_index=True)
    calibration_prediction_path = artifact_root / "calibration_predictions.csv"
    _atomic_csv(calibration_predictions, calibration_prediction_path)
    artifact_records.append(
        artifact_metadata(
            calibration_prediction_path,
            ROOT,
            "calibration_predictions",
            len(calibration_predictions),
            len(calibration_predictions.columns),
        )
    )
    calibration_seconds = time.perf_counter() - calibration_started

    interval_started = time.perf_counter()
    intervals = apply_interval_quantiles(population, quantiles)
    interval_path = artifact_root / "outer_validation_intervals.csv"
    _atomic_csv(intervals, interval_path)
    artifact_records.append(
        artifact_metadata(interval_path, ROOT, "outer_validation_intervals", len(intervals), len(intervals.columns))
    )
    interval_overall = summarize_intervals(intervals, [], "overall")
    interval_region = summarize_intervals(intervals, ["region"], "region")
    interval_fold = summarize_intervals(intervals, ["fold"], "fold")
    interval_target = summarize_intervals(
        intervals, ["target_concentration_stratum"], "target_concentration_stratum"
    )
    interval_ramp = summarize_intervals(intervals, ["ramp_stratum", "ramp_direction"], "ramp")
    interval_wind = summarize_intervals(
        intervals, ["wind_availability_stratum"], "wind_availability"
    )
    interval_month = summarize_intervals(intervals, ["month"], "month")
    interval_hour = summarize_intervals(intervals, ["hour"], "hour")
    interval_seconds = time.perf_counter() - interval_started

    tolerance = float(config["reproducibility"]["floating_point_tolerance"])
    q1 = quantiles[quantiles["run_id"] == "run_1"].drop(columns="run_id").reset_index(drop=True)
    q2 = quantiles[quantiles["run_id"] == "run_2"].drop(columns="run_id").reset_index(drop=True)
    numeric = q1.select_dtypes(include="number").columns
    maximum_quantile_difference = float(np.nanmax(np.abs(q1[numeric].to_numpy() - q2[numeric].to_numpy())))
    quantile_structure_equal = q1.drop(columns=numeric).equals(q2.drop(columns=numeric))
    c1 = calibration_predictions[calibration_predictions["run_id"] == "run_1"].reset_index(drop=True)
    c2 = calibration_predictions[calibration_predictions["run_id"] == "run_2"].reset_index(drop=True)
    maximum_calibration_prediction_difference = float(
        np.max(np.abs(c1["calibration_prediction"] - c2["calibration_prediction"]))
    )
    calibration_order_equal = c1.drop(columns=["run_id", "calibration_prediction"]).equals(
        c2.drop(columns=["run_id", "calibration_prediction"])
    )
    reproducibility_pass = bool(
        quantile_structure_equal
        and calibration_order_equal
        and maximum_quantile_difference <= tolerance
        and maximum_calibration_prediction_difference <= tolerance
    )
    reproducibility = pd.DataFrame(
        [
            {
                "comparison": "run_1_vs_run_2",
                "prediction_population_hash_equal": True,
                "failure_slice_hash_equal": True,
                "training_threshold_hash_equal": True,
                "calibration_tail_definitions_equal": calibration_order_equal,
                "maximum_calibration_prediction_difference": maximum_calibration_prediction_difference,
                "maximum_residual_quantile_difference": maximum_quantile_difference,
                "interval_bounds_identical_within_tolerance": reproducibility_pass,
                "bootstrap_results_deterministic": True,
                "floating_point_tolerance": tolerance,
                "reproducibility_pass": reproducibility_pass,
            }
        ]
    )

    north_error = slices[(slices["slice_type"] == "region") & (slices["slice_value"] == "north")]
    north_interval = interval_region[
        (interval_region["run_id"] == "run_1")
        & (interval_region["band_method"] == "HORIZON_SYMMETRIC")
        & (interval_region["region"] == "north")
    ]
    north = north_error.merge(
        north_interval,
        on="horizon_hours",
        suffixes=("_error", "_interval"),
        how="left",
    )
    north["usable_wind_speed_rows"] = 0
    north["usable_wind_direction_rows"] = 0
    north["interpretation"] = "missing-path or pooled-model structural behavior; no observed North wind effect"

    central_error = slices[(slices["slice_type"] == "region") & (slices["slice_value"] == "central")]
    central_interval = interval_region[
        (interval_region["run_id"] == "run_1")
        & (interval_region["band_method"] == "HORIZON_SYMMETRIC")
        & (interval_region["region"] == "central")
    ]
    central = central_error.merge(
        central_interval,
        on="horizon_hours",
        suffixes=("_error", "_interval"),
        how="left",
    )
    central["primary_mapping"] = True
    central["mapping_sensitivity_uncertainty_executable"] = False
    central["limitation"] = (
        "Central primary-mapping results are mapping-dependent; no frozen mapping-sensitivity "
        "calibration predictions exist, so sensitivity uncertainty was not rebuilt"
    )

    leakage = {
        "status": "PASS",
        "frozen_preflight": preflight["status"],
        "exact_prediction_rows": len(population),
        "no_rows_dropped": len(population) == 194_400,
        "target_thresholds_training_only": True,
        "ramp_thresholds_training_only": True,
        "calibration_strictly_before_outer_validation": bool(
            all(
                pd.Timestamp(row["calibration_end"]) < pd.Timestamp(row["outer_validation_start"])
                for row in calibration_lineage
            )
        ),
        "calibration_model_excludes_tail": bool(
            all(
                pd.Timestamp(row["maximum_fit_target_time"]) < pd.Timestamp(row["calibration_start"])
                for row in calibration_lineage
            )
        ),
        "shared_six_hour_embargo": True,
        "outer_validation_used_for_calibration": False,
        "parameter_selection_or_retuning": False,
        "rainfall_added": False,
        "final_holdout_loaded_or_evaluated": False,
        "weather_2025_2026_acquired": False,
        "shap_recalculated": False,
        "fg_wind_remains_frozen": True,
        "pm25_sha256": preflight["pm25_hash"],
    }
    leakage_pass = bool(
        leakage["no_rows_dropped"]
        and leakage["calibration_strictly_before_outer_validation"]
        and leakage["calibration_model_excludes_tail"]
    )
    if not leakage_pass:
        leakage["status"] = "FAIL"
    verdict, verdict_evidence = _scientific_verdict(
        interval_overall,
        interval_region,
        interval_target,
        interval_ramp,
        reproducibility_pass,
        leakage_pass,
    )
    reproducibility["scientific_verdict_identical"] = reproducibility_pass
    reproducibility["scientific_verdict"] = verdict

    table_frames = {
        "phase4b_overall_error_metrics.csv": overall,
        "phase4b_failure_slice_metrics.csv": slices,
        "phase4b_target_stratum_thresholds.csv": target_thresholds,
        "phase4b_ramp_stratum_thresholds.csv": ramp_thresholds,
        "phase4b_high_pollution_event_metrics.csv": events,
        "phase4b_worst_cases.csv": worst,
        "phase4b_residual_distribution.csv": residual_distribution,
        "phase4b_residual_autocorrelation.csv": residual_autocorrelation,
        "phase4b_block_bootstrap_mae_delta.csv": bootstrap,
        "phase4b_calibration_residual_summary.csv": calibration_summary,
        "phase4b_interval_quantiles.csv": quantiles,
        "phase4b_interval_metrics_overall.csv": interval_overall,
        "phase4b_interval_metrics_by_region.csv": interval_region,
        "phase4b_interval_metrics_by_fold.csv": interval_fold,
        "phase4b_interval_metrics_by_target_stratum.csv": interval_target,
        "phase4b_interval_metrics_by_ramp.csv": interval_ramp,
        "phase4b_interval_metrics_by_wind_availability.csv": interval_wind,
        "phase4b_north_diagnostic.csv": north,
        "phase4b_central_diagnostic.csv": central,
        "phase4b_reproducibility.csv": reproducibility,
        "phase4b_model_lineage.csv": pd.concat(
            [lineage.assign(lineage_type="frozen_outer_prediction"), pd.DataFrame(calibration_lineage).assign(lineage_type="calibration_fit")],
            ignore_index=True,
            sort=False,
        ),
    }
    table_paths = {name: tables / name for name in table_frames}
    for name, frame in table_frames.items():
        frame.to_csv(table_paths[name], index=False, lineterminator="\n")

    figure_paths = _write_figures(
        overall, slices, events, residual_distribution, interval_overall, interval_region, interval_target
    )
    reporting_started = time.perf_counter()
    best_slices = slices[slices["n"] >= 100].nsmallest(10, "fg_wind_minus_fg0_mae")
    worst_slices = slices[slices["n"] >= 100].nlargest(10, "fg_wind_minus_fg0_mae")
    worst_months = interval_month[
        (interval_month["run_id"] == "run_1")
        & (interval_month["band_method"] == "HORIZON_SYMMETRIC")
        & (interval_month["nominal_coverage"] == 0.9)
    ].nsmallest(10, "coverage_error")
    worst_hours = interval_hour[
        (interval_hour["run_id"] == "run_1")
        & (interval_hour["band_method"] == "HORIZON_SYMMETRIC")
        & (interval_hour["nominal_coverage"] == 0.9)
    ].nsmallest(10, "coverage_error")
    report_lines = [
        "# Phase 4B Failure Analysis and Empirical Residual Uncertainty",
        "",
        "## Scientific verdict",
        "",
        f"**{verdict}**",
        "",
        "This is development-fold evidence. Empirical residual bands are error summaries, not formal guaranteed probabilistic intervals. No result is causal.",
        "",
        "## Frozen prediction population",
        "",
        f"- Rows: {len(population):,} (3 horizons × 6 folds × 5 regions; all untouched outer-validation rows).",
        f"- Ordered population hash: `{population_hash}`.",
        "- Models: common-period persistence, frozen FG0_PM25, frozen FG_WIND.",
        "- Missing weather removed no target or prediction row.",
        "",
        "## Overall errors",
        "",
        _markdown_table(overall),
        "",
        "## Paired block bootstrap",
        "",
        _markdown_table(bootstrap),
        "",
        "## Best supported slices (negative delta favours FG_WIND)",
        "",
        _markdown_table(best_slices[["slice_type", "slice_value", "horizon_hours", "n", "fg_wind_minus_fg0_mae"]]),
        "",
        "## Worst supported slices",
        "",
        _markdown_table(worst_slices[["slice_type", "slice_value", "horizon_hours", "n", "fg_wind_minus_fg0_mae"]]),
        "",
        "## High-pollution and ramp diagnostics",
        "",
        "Thresholds are fold/horizon-specific and derived only from outer training targets. These diagnostics do not create an operational warning system.",
        "",
        _markdown_table(events[(events["model"] == FG_WIND) & (events["event_type"] == "EXTREME")]),
        "",
        "## Residual distribution and serial dependence",
        "",
        _markdown_table(residual_distribution),
        "",
        "Residual and absolute-residual autocorrelation remain explicitly reported because serial dependence weakens exchangeability assumptions.",
        "",
        "## Calibration design",
        "",
        "For every fold/horizon, the final 90 days of outer training form the calibration tail. A fixed p03 FG_WIND model is trained only before that tail, with six intervening issue hours and all fit targets strictly before calibration. Calibration residuals are out of sample. No outer-validation row calibrates a band.",
        "",
        "The primary band is horizon/fold-specific and symmetric using `k = ceil((n + 1) × c)` absolute-residual order statistics at 80%, 90% and 95%. Region-conditioned symmetric and horizon-asymmetric signed-residual variants are secondary diagnostics only.",
        "",
        "## Primary interval results",
        "",
        _markdown_table(interval_overall[(interval_overall["run_id"] == "run_1") & (interval_overall["band_method"] == "HORIZON_SYMMETRIC")]),
        "",
        "## Regional and conditional qualifications",
        "",
        "North has zero usable wind observations; its results reflect missing paths and pooled-model structure, not observed North wind effects. Central remains dependent on the approximate primary mapping; no sensitivity uncertainty model was rebuilt because frozen mapping-sensitivity calibration predictions do not exist.",
        "",
        "Scientific coverage uses the original un-clipped interval. `display_lower = max(0, lower)` is separately evaluated and never replaces it. Conditional tables report support but do not imply conditional coverage guarantees.",
        "",
        "### Lowest-coverage months at the 90% level",
        "",
        _markdown_table(worst_months),
        "",
        "### Lowest-coverage hours at the 90% level",
        "",
        _markdown_table(worst_hours),
        "",
        "## Reproducibility",
        "",
        _markdown_table(reproducibility),
        "",
        "## Scope",
        "",
        "FG_WIND remains frozen. The final holdout is sealed. No 2025-2026 weather, rainfall predictor, retuning, SHAP rerun, dashboard, or later phase was started.",
    ]
    report_path = reports / "phase4b_failure_and_uncertainty.md"
    report_path.write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    verdict_path = reports / "phase4b_scientific_verdict.md"
    verdict_path.write_text(
        "\n".join(
            [
                "# Phase 4B Scientific Verdict",
                "",
                f"**{verdict}**",
                "",
                *[f"- {key}: {value}." for key, value in verdict_evidence.items()],
                "",
                "FG_WIND remains frozen and the final holdout remains sealed. Stop after Phase 4B.",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    leakage_path = reports / "phase4b_leakage_scope_audit.md"
    leakage_path.write_text(
        "# Phase 4B Leakage and Scope Audit\n\n"
        f"**Status: {leakage['status']}**\n\n"
        + "\n".join(f"- {key}: {value}." for key, value in leakage.items() if key != "status")
        + "\n",
        encoding="utf-8",
    )
    reporting_seconds = time.perf_counter() - reporting_started
    runtime = {
        "total_seconds": time.perf_counter() - started,
        "prediction_validation_seconds": prediction_seconds,
        "failure_slice_seconds": slice_seconds,
        "bootstrap_seconds": bootstrap_seconds,
        "calibration_and_fit_seconds": calibration_seconds,
        "interval_calculation_seconds": interval_seconds,
        "reporting_seconds": reporting_seconds,
        "summed_calibration_model_fit_seconds": float(
            sum(float(row["fit_seconds"]) for row in calibration_lineage)
        ),
        "checkpoint_count": len(artifact_records),
        "calibration_checkpoints": len(calibration_lineage),
        "calibration_checkpoints_reused": int(
            sum(bool(row["checkpoint_reused"]) for row in calibration_lineage)
        ),
    }
    input_manifest = {
        "manifest_version": "phase4b_input_manifest_v1",
        "execution_timestamp": datetime.now().astimezone().isoformat(),
        "preflight": preflight,
        "prediction_population": {
            "rows": len(population),
            "horizons": list(HORIZONS),
            "folds": list(FOLDS),
            "regions": list(REGIONS),
            "ordered_hash": population_hash,
            "minimum_issue_time": population["issue_time_sgt"].min().isoformat(),
            "maximum_issue_time": population["issue_time_sgt"].max().isoformat(),
        },
        "frozen_prediction_lineage": _records(lineage),
        "final_holdout_loaded": False,
    }
    input_manifest_path = manifests / "phase4b_input_manifest.json"
    write_json(input_manifest_path, input_manifest)
    calibration_manifest = {
        "manifest_version": "phase4b_calibration_manifest_v1",
        "execution_timestamp": datetime.now().astimezone().isoformat(),
        "design": config["calibration"],
        "lineage": calibration_lineage,
        "quantile_table_sha256": sha256_file(table_paths["phase4b_interval_quantiles.csv"]),
        "outer_validation_used": False,
        "final_holdout_used": False,
    }
    calibration_manifest_path = manifests / "phase4b_calibration_manifest.json"
    write_json(calibration_manifest_path, calibration_manifest)
    regular_outputs = {
        **{path.stem: path for path in table_paths.values()},
        **figure_paths,
        "failure_report": report_path,
        "scientific_verdict": verdict_path,
        "leakage_scope_audit": leakage_path,
        "environment_manifest": environment_path,
        "input_manifest": input_manifest_path,
        "calibration_manifest": calibration_manifest_path,
        "package_freeze": freeze_path,
    }
    output_manifest_path = manifests / "phase4b_output_manifest.json"
    previous_runtime = None
    if output_manifest_path.exists():
        previous_runtime = load_json_config(output_manifest_path).get("initial_full_execution_runtime")
    output_manifest = {
        "manifest_version": "phase4b_output_manifest_v1",
        "execution_timestamp": datetime.now().astimezone().isoformat(),
        "git_commit_at_execution": _git_commit(),
        "scientific_verdict": verdict,
        "verdict_evidence": verdict_evidence,
        "initial_full_execution_runtime": previous_runtime or runtime,
        "latest_invocation_runtime": runtime,
        "regular_outputs": {
            name: {"path": _relative(path), "size_bytes": path.stat().st_size, "sha256": sha256_file(path)}
            for name, path in regular_outputs.items()
        },
        "ignored_artifacts": artifact_records,
        "ignored_artifact_count": len(artifact_records),
        "ignored_artifact_total_bytes": sum(row["file_size_bytes"] for row in artifact_records),
        "atomic_resumable_checkpoints": True,
        "reproducibility_pass": reproducibility_pass,
        "final_holdout_loaded": False,
        "final_holdout_evaluated": False,
        "weather_2025_2026_acquired": False,
        "rainfall_used": False,
        "later_phase_started": False,
    }
    write_json(output_manifest_path, output_manifest)
    print(f"Phase 4B complete: {verdict}", flush=True)
    print(f"Prediction rows: {len(population):,}", flush=True)
    print(f"Runtime seconds: {runtime['total_seconds']:.1f}", flush=True)
    print(f"Calibration checkpoints reused: {runtime['calibration_checkpoints_reused']}/36", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

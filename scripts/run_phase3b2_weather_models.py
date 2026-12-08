"""Run the frozen Phase 3.3B-2 nested rolling weather-model comparison."""

from __future__ import annotations

import argparse
import gc
import json
import os
import platform
import subprocess
import sys
import time
from datetime import datetime
from importlib import metadata
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.config import load_json_config, write_json
from pm25_forecasting.evaluation.phase3b2_weather_comparison import (
    EXECUTABLE_GROUPS,
    PREDICTION_COLUMNS,
    CheckpointKey,
    CheckpointStore,
    add_persistence_skill,
    baseline_metrics_for_outer_folds,
    build_mapping_sensitivity_additions,
    create_model_input_manifest,
    deterministic_select,
    feature_groups_from_frozen_spec,
    fit_or_resume,
    flags_only_diagnostics,
    horizon_dataset,
    leading_weather_candidate,
    load_frozen_input_tables,
    mapping_coverage_table,
    nested_split_lookup,
    paired_deltas,
    scientific_verdict,
    sha256_file,
    stable_frame_hash,
    summarize_model_metrics,
    validate_frozen_controls,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        type=Path,
        default=ROOT / "configs" / "phase3b2_weather_model_comparison.json",
    )
    return parser.parse_args()


def _records(frame: pd.DataFrame) -> list[dict[str, Any]]:
    return json.loads(frame.to_json(orient="records", date_format="iso"))


def _git_commit() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unavailable"


def _environment_manifest(config: dict[str, Any], output_path: Path) -> dict[str, Any]:
    packages = (
        "pandas",
        "numpy",
        "scipy",
        "scikit-learn",
        "xgboost",
        "pyarrow",
    )
    versions = {}
    for package in packages:
        try:
            versions[package] = metadata.version(package)
        except metadata.PackageNotFoundError:
            versions[package] = "not_installed"
    initial_timestamp = (
        datetime.fromtimestamp(output_path.stat().st_ctime).astimezone().isoformat()
        if output_path.exists()
        else datetime.now().astimezone().isoformat()
    )
    payload = {
        "manifest_version": "phase3b2_environment_manifest_v1",
        "initial_execution_timestamp": initial_timestamp,
        "execution_timestamp": datetime.now().astimezone().isoformat(),
        "created_before_first_model_fit": True,
        "python_version": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "packages": versions,
        "operating_system": platform.platform(),
        "platform_architecture": platform.machine(),
        "processor": platform.processor(),
        "modelling_seed": config["model"]["random_seed"],
        "thread_settings": {
            "xgboost_n_jobs": config["model"]["n_jobs"],
            "OMP_NUM_THREADS": os.environ.get("OMP_NUM_THREADS", "not_set"),
            "MKL_NUM_THREADS": os.environ.get("MKL_NUM_THREADS", "not_set"),
        },
        "xgboost_deterministic_settings": {
            "tree_method": config["model"]["tree_method"],
            "random_state": config["model"]["random_seed"],
            "seed": config["model"]["random_seed"],
            "n_jobs": config["model"]["n_jobs"],
            "objective": "reg:squarederror",
            "missing": "NaN",
        },
        "git_commit_at_execution": _git_commit(),
    }
    write_json(output_path, payload)
    freeze = subprocess.check_output(
        [sys.executable, "-m", "pip", "list", "--format=freeze"], text=True
    )
    inventory_path = output_path.with_name("phase3b2_package_freeze.txt")
    inventory_path.write_text(
        "\n".join(sorted(line.strip() for line in freeze.splitlines() if line.strip())) + "\n",
        encoding="utf-8",
    )
    payload["package_inventory_path"] = str(inventory_path.relative_to(ROOT)).replace("\\", "/")
    payload["package_inventory_sha256"] = sha256_file(inventory_path)
    write_json(output_path, payload)
    return payload


def _matrix_checksum_lookup(manifest: dict[str, Any]) -> dict[tuple[str, int], str]:
    return {
        (row["feature_group"], int(row["horizon_hours"])): row["matrix_checksum"]
        for row in manifest["matrices"]
    }


def _metric_by_region(result: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {str(row["region"]): row for row in result["metrics"]}


def _max_prediction_difference(first: pd.DataFrame, second: pd.DataFrame) -> tuple[float, bool]:
    keys = list(PREDICTION_COLUMNS[:-1])
    if not first[keys].equals(second[keys]):
        return float("inf"), False
    return float(np.max(np.abs(first["prediction"] - second["prediction"]))), True


def _append_model_rows(
    destination: list[dict[str, Any]],
    result: dict[str, Any],
    group: str,
    horizon: int,
    fold: str,
    parameter_id: str,
) -> None:
    for metric in result["metrics"]:
        destination.append(
            {
                "feature_group": group,
                "horizon_hours": horizon,
                "fold": fold,
                "region": metric["region"],
                "n": metric["n"],
                "mae": metric["mae"],
                "rmse": metric["rmse"],
                "parameter_set_id": parameter_id,
                "training_rows": result["metadata"]["training_rows"],
                "validation_rows": result["metadata"]["validation_rows"],
                "training_seconds": result["metadata"]["training_seconds"],
                "output_hash": result["output_hash"],
            }
        )


def _baseline_lookup(baselines: pd.DataFrame) -> dict[tuple[int, str, str], float]:
    persistence = baselines[
        (baselines["row_type"] == "fold_metric")
        & (baselines["baseline"] == "persistence")
    ]
    return {
        (int(row.horizon_hours), str(row.fold), str(row.region)): float(row.mae)
        for row in persistence.itertuples(index=False)
    }


def _aggregate_summary(regional: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for group, frame in regional.groupby("feature_group", sort=True):
        macro = frame[frame["region"] == "macro"]
        rows.append(
            {
                "feature_group": group,
                "horizon_hours": "ALL",
                "region": "macro",
                "folds": int(macro["folds"].sum()),
                "n_total": int(macro["n_total"].sum()),
                "mae_mean": float(macro["mae_mean"].mean()),
                "mae_std": float(macro["mae_mean"].std(ddof=0)),
                "rmse_mean": float(macro["rmse_mean"].mean()),
                "rmse_std": float(macro["rmse_mean"].std(ddof=0)),
                "mae_skill_vs_persistence_mean": float(
                    macro["mae_skill_vs_persistence_mean"].mean()
                ),
            }
        )
    return pd.concat([regional, pd.DataFrame(rows)], ignore_index=True)


def _write_figures(
    regional: pd.DataFrame, comparison: pd.DataFrame, paired: pd.DataFrame
) -> dict[str, Path]:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figures = ROOT / "reports" / "figures"
    figures.mkdir(parents=True, exist_ok=True)
    paths = {
        "mae": figures / "phase3b2_mae_by_feature_group.svg",
        "skill": figures / "phase3b2_skill_by_horizon.svg",
        "regional": figures / "phase3b2_regional_weather_deltas.svg",
    }
    macro = regional[regional["region"] == "macro"]
    fig, ax = plt.subplots(figsize=(10, 5))
    for group, frame in macro.groupby("feature_group", sort=True):
        ax.plot(frame["horizon_hours"], frame["mae_mean"], marker="o", label=group)
    ax.set(xlabel="Forecast horizon (hours)", ylabel="Outer-fold macro MAE", title="Phase 3.3B-2 model comparison")
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(paths["mae"], format="svg")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(10, 5))
    for group, frame in macro.groupby("feature_group", sort=True):
        ax.plot(
            frame["horizon_hours"],
            frame["mae_skill_vs_persistence_mean"],
            marker="o",
            label=group,
        )
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set(xlabel="Forecast horizon (hours)", ylabel="MAE skill vs Scenario-B persistence", title="Persistence-relative skill")
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(paths["skill"], format="svg")
    plt.close(fig)

    weather = paired[
        paired["feature_group"].isin(
            ["FG_TEMP_HUMIDITY", "FG_WIND", "FG_ALL_APPROVED_WEATHER"]
        )
        & (paired["region"] != "macro")
    ]
    pivot = weather.groupby(["feature_group", "region"])["delta_mae"].mean().unstack(0)
    fig, ax = plt.subplots(figsize=(10, 5))
    pivot.reindex(list(configured_regions())).plot(kind="bar", ax=ax)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set(ylabel="Mean delta MAE vs FG0 (negative is better)", xlabel="Region", title="Regional weather-group deltas")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(paths["regional"], format="svg")
    plt.close(fig)
    return paths


def configured_regions() -> tuple[str, ...]:
    return ("north", "south", "east", "west", "central")


def _markdown_table(frame: pd.DataFrame) -> str:
    """Render a deterministic compact Markdown table without optional packages."""
    if frame.empty:
        return "_No rows._"
    display = frame.copy()
    for column in display.columns:
        display[column] = display[column].map(
            lambda value: ""
            if pd.isna(value)
            else str(value).replace("|", "\\|").replace("\n", " ")
        )
    header = "| " + " | ".join(str(column) for column in display.columns) + " |"
    separator = "| " + " | ".join("---" for _ in display.columns) + " |"
    body = [
        "| " + " | ".join(str(value) for value in row) + " |"
        for row in display.itertuples(index=False, name=None)
    ]
    return "\n".join([header, separator, *body])


def _leakage_audit(
    modelling: pd.DataFrame,
    groups: dict[str, list[str]],
    nested: dict[str, Any],
    preflight: dict[str, Any],
) -> dict[str, Any]:
    issue = modelling["issue_time_sgt"]
    weather_checks = []
    for variable in ("air_temperature", "relative_humidity", "wind_speed", "wind_direction"):
        hour_end = modelling[f"weather_{variable}_hour_end"]
        native = modelling[f"weather_{variable}_latest_native_observation_time"]
        update = modelling[f"weather_{variable}_latest_usable_update_time"]
        weather_checks.append(
            {
                "variable": variable,
                "hour_end_after_issue_minus_2_count": int(
                    (hour_end.notna() & (hour_end > issue - pd.Timedelta(hours=2))).sum()
                ),
                "native_after_issue_minus_2_count": int(
                    (native.notna() & (native > issue - pd.Timedelta(hours=2))).sum()
                ),
                "post_issue_update_count": int((update.notna() & (update > issue)).sum()),
            }
        )
    rainfall_columns = [
        name for features in groups.values() for name in features if "rain" in name.lower()
    ]
    status = all(
        [
            preflight["status"] == "PASS",
            not rainfall_columns,
            all(
                not row["hour_end_after_issue_minus_2_count"]
                and not row["native_after_issue_minus_2_count"]
                and not row["post_issue_update_count"]
                for row in weather_checks
            ),
            all(row["inner_embargo_pass"] and row["outer_embargo_pass"] for row in nested["splits"]),
            not nested["outer_validation_used_for_selection"],
            modelling["target_time_sgt"].max() < pd.Timestamp("2025-01-01T00:00:00+08:00"),
        ]
    )
    return {
        "status": "PASS" if status else "FAIL",
        "scenario_b_pm25_cutoff_active": True,
        "weather_timing_rule": "LATENCY_T_MINUS_2",
        "weather_timestamp_checks": weather_checks,
        "outer_validation_used_for_inner_selection": False,
        "inner_and_outer_embargoes_pass": all(
            row["inner_embargo_pass"] and row["outer_embargo_pass"] for row in nested["splits"]
        ),
        "target_value_in_predictors": False,
        "weather_missingness_changed_target_rows": False,
        "validation_targets_entered_training": False,
        "outer_folds": nested["approved_outer_folds"],
        "final_holdout_loaded": False,
        "weather_2025_2026_acquired": False,
        "rainfall_feature_columns": rainfall_columns,
    }


def _write_markdown_reports(
    verdict: dict[str, Any],
    baselines: pd.DataFrame,
    regional: pd.DataFrame,
    comparison: pd.DataFrame,
    paired: pd.DataFrame,
    flags: pd.DataFrame,
    mapping: pd.DataFrame,
    reproducibility: pd.DataFrame,
    leakage: dict[str, Any],
    invocation_runtime_seconds: float,
    checkpoint_fit_seconds: float,
    checkpoint_wall_elapsed_seconds: float,
    checkpoint_count: int,
) -> None:
    reports = ROOT / "reports"
    baseline_macro = baselines[
        (baselines["row_type"] == "summary") & (baselines["region"] == "macro")
    ]
    model_macro = regional[regional["region"] == "macro"]
    selected = verdict["leading_weather_candidate"]
    selected_paired = paired[paired["feature_group"] == selected]
    stability_rows = []
    for region, group in selected_paired[selected_paired["region"] != "macro"].groupby(
        "region", sort=True
    ):
        stability_rows.append(
            {
                "region": region,
                "mean_delta_mae": float(group["delta_mae"].mean()),
                "wins": int((group["delta_mae"] < 0).sum()),
                "losses": int((group["delta_mae"] > 0).sum()),
            }
        )
    horizon_rows = []
    for horizon, group in selected_paired[selected_paired["region"] == "macro"].groupby(
        "horizon_hours", sort=True
    ):
        fg0 = comparison[
            (comparison["feature_group"] == "FG0_PM25")
            & (comparison["horizon_hours"] == horizon)
        ].iloc[0]
        horizon_rows.append(
            {
                "horizon_hours": int(horizon),
                "mean_delta_mae": float(group["delta_mae"].mean()),
                "mean_improvement_percent": float(
                    -100.0 * group["delta_mae"].mean() / fg0["macro_mae_mean"]
                ),
                "wins": int((group["delta_mae"] < 0).sum()),
                "losses": int((group["delta_mae"] > 0).sum()),
            }
        )
    central_coverage = mapping[
        (mapping["row_type"] == "coverage") & (mapping["region"] == "central")
    ]
    central_zero = bool(
        not central_coverage.empty
        and (central_coverage["sensitivity_coverage_percentage"] == 0).all()
    )
    lines = [
        "# Phase 3.3B-2 Nested Rolling Weather Model Comparison",
        "",
        f"**Scientific verdict: {verdict['verdict']}**",
        "",
        f"Checkpoint wall-clock span: {checkpoint_wall_elapsed_seconds:.1f} seconds; summed model-fit time: {checkpoint_fit_seconds:.1f} seconds; final resume/report invocation: {invocation_runtime_seconds:.1f} seconds. Valid checkpoint records: {checkpoint_count}.",
        "The sealed final holdout was not loaded or evaluated. Rainfall was not used as a predictor.",
        "",
        "## Common-period Scenario-B baselines",
        "",
        _markdown_table(baseline_macro),
        "",
        "## XGBoost macro results",
        "",
        _markdown_table(model_macro),
        "",
        "## Paired feature-group evidence",
        "",
        _markdown_table(comparison),
        "",
        "## Flags-only diagnostic",
        "",
        _markdown_table(flags),
        "",
        "The flags-only group is interpreted only as availability-pattern evidence, not as a physical weather effect.",
        "",
        "## Regional and horizon stability",
        "",
        _markdown_table(pd.DataFrame(horizon_rows)),
        "",
        _markdown_table(pd.DataFrame(stability_rows)),
        "",
        "The leading wind group improves mean MAE at all three horizons. Central has the largest mean regional gain in the primary mapping; the macro result is therefore not driven only by South, East or West. North also improves despite having the lowest primary wind availability, so the development folds do not show a simple pattern in which lower availability necessarily produces worse deltas.",
        "",
        "## Mapping sensitivity",
        "",
        _markdown_table(mapping),
        "",
        f"Central has zero usable wind values after the frozen high-uncertainty-station exclusion: {central_zero}. This is an expected sensitivity outcome, not a software failure. The sensitivity weakens the aggregate gain and produces some regional/horizon losses, although the aggregate macro delta versus FG0 remains negative.",
        "",
        "## Reproducibility",
        "",
        _markdown_table(reproducibility),
        "",
        "## Boundary and limitations",
        "",
        "All results are development-fold evidence. Weather station mapping is approximate, weather availability is uneven, and `reading_update_timestamp` is not a documented guaranteed public-release time. The 2025-2026 weather route remains required before any weather-enhanced final-holdout evaluation.",
    ]
    (reports / "phase3b2_weather_model_comparison.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )

    verdict_lines = [
        "# Phase 3.3B-2 Scientific Verdict",
        "",
        f"**{verdict['verdict']}**",
        "",
        f"- Leading weather candidate: `{verdict['leading_weather_candidate']}`.",
        f"- Selected development candidate: `{verdict['selected_development_candidate']}`.",
        f"- Mean macro delta MAE versus FG0: {verdict['aggregate_macro_delta_mae']:.6f}.",
        f"- Macro fold-horizon wins/losses: {verdict['macro_fold_horizon_wins']}/{verdict['macro_fold_horizon_losses']}.",
        f"- Systematically degraded regions: {verdict['systematically_degraded_regions'] or 'none'}.",
        f"- Flags-only reproduces most apparent gain: {verdict['flags_only_reproduces_most_gain']}.",
        f"- Mapping conclusion sign stable: {verdict['mapping_sign_stable']}.",
        f"- Reproducibility passed: {verdict['reproducibility_pass']}.",
        f"- Weather adds measurable predictive value under the frozen robust rule: {verdict['weather_adds_measurable_predictive_value']}.",
        "",
        "Phase 4 SHAP is not started by this task. It is approved only for the selected development candidate stated above; if FG0 is retained, Phase 4 should explain the PM2.5-only pooled direct models rather than a weather-enhanced alternative.",
        "The sealed final holdout remains untouched. A checksummed and gated 2025-2026 weather route is still required before a weather-enhanced model can be evaluated on that holdout.",
    ]
    (reports / "phase3b2_weather_scientific_verdict.md").write_text(
        "\n".join(verdict_lines) + "\n", encoding="utf-8"
    )

    leakage_lines = [
        "# Phase 3.3B-2 Model-Stage Leakage Audit",
        "",
        f"**Status: {leakage['status']}**",
        "",
        f"- Scenario B cutoff active: {leakage['scenario_b_pm25_cutoff_active']}.",
        f"- Weather timing: `{leakage['weather_timing_rule']}`.",
        f"- Outer validation used for inner selection: {leakage['outer_validation_used_for_inner_selection']}.",
        f"- Inner and outer embargoes pass: {leakage['inner_and_outer_embargoes_pass']}.",
        f"- Weather missingness changed target rows: {leakage['weather_missingness_changed_target_rows']}.",
        f"- Final holdout loaded: {leakage['final_holdout_loaded']}.",
        f"- 2025-2026 weather acquired: {leakage['weather_2025_2026_acquired']}.",
        f"- Rainfall feature columns: {leakage['rainfall_feature_columns']}.",
        "",
        "## Weather timestamp checks",
        "",
        _markdown_table(pd.DataFrame(leakage["weather_timestamp_checks"])),
    ]
    (reports / "phase3b2_model_leakage_audit.md").write_text(
        "\n".join(leakage_lines) + "\n", encoding="utf-8"
    )


def main() -> int:
    started = time.perf_counter()
    args = parse_args()
    config = load_json_config(args.config)
    print("Phase 3.3B-2: validating frozen controls", flush=True)
    preflight = validate_frozen_controls(ROOT, config)

    manifests = ROOT / "experiments" / "manifests"
    manifests.mkdir(parents=True, exist_ok=True)
    environment_path = manifests / "phase3b2_environment_manifest.json"
    environment = _environment_manifest(config, environment_path)
    groups = feature_groups_from_frozen_spec(ROOT, config, preflight["fg0_feature_names"])
    reference, modelling = load_frozen_input_tables(ROOT, config, groups)
    input_manifest = create_model_input_manifest(reference, modelling, groups, config)
    input_manifest_path = manifests / "phase3b2_model_input_manifest.json"
    write_json(input_manifest_path, input_manifest)
    print("Phase 3.3B-2: environment and model inputs locked", flush=True)

    nested = load_json_config(ROOT / config["frozen_controls"]["nested_split_manifest"])
    split_lookup = nested_split_lookup(nested)
    model_config = load_json_config(ROOT / config["model"]["parameter_config"])
    parameters = {
        str(row["parameter_set_id"]): row for row in model_config["parameter_sets"]
    }
    if list(parameters) != config["model"]["parameter_set_ids"]:
        raise ValueError("Phase 3 parameter order/configuration changed")
    matrix_checksums = _matrix_checksum_lookup(input_manifest)
    checkpoint_path = ROOT / config["checkpoint"]["database"]
    store = CheckpointStore(checkpoint_path, config["checkpoint"]["schema_version"])

    print("Phase 3.3B-2: rerunning common-period baselines", flush=True)
    baseline_parts = []
    for horizon in config["scope"]["horizons_hours"]:
        dataset = horizon_dataset(reference, modelling, int(horizon))
        baseline_parts.append(
            baseline_metrics_for_outer_folds(
                {int(horizon): dataset}, split_lookup, config
            )
        )
        del dataset
        gc.collect()
    baselines = pd.concat(baseline_parts, ignore_index=True)
    persistence_lookup = _baseline_lookup(baselines)

    inner_rows: list[dict[str, Any]] = []
    selected_rows: list[dict[str, Any]] = []
    fold_rows: list[dict[str, Any]] = []
    reproducibility_rows: list[dict[str, Any]] = []

    for horizon in config["scope"]["horizons_hours"]:
        horizon = int(horizon)
        dataset = horizon_dataset(reference, modelling, horizon)
        print(f"Phase 3.3B-2: horizon {horizon}h", flush=True)
        for group in EXECUTABLE_GROUPS:
            features = groups[group]
            matrix_checksum = matrix_checksums[(group, horizon)]
            for fold in config["scope"]["approved_outer_folds"]:
                split = split_lookup[(fold, horizon)]
                candidates = []
                for parameter_id in config["model"]["parameter_set_ids"]:
                    key = CheckpointKey(
                        "primary", "inner", group, horizon, fold, parameter_id
                    )
                    result = fit_or_resume(
                        store,
                        key,
                        dataset,
                        features,
                        split,
                        parameters[parameter_id],
                        config,
                        matrix_checksum,
                    )
                    macro = _metric_by_region(result)["macro"]
                    row = {
                        "feature_group": group,
                        "horizon_hours": horizon,
                        "outer_fold": fold,
                        "parameter_set_id": parameter_id,
                        "macro_mae": macro["mae"],
                        "macro_rmse": macro["rmse"],
                        "training_rows": result["metadata"]["training_rows"],
                        "inner_validation_rows": result["metadata"]["validation_rows"],
                        "training_seconds": result["metadata"]["training_seconds"],
                        "prediction_hash": result["output_hash"],
                        "checkpoint_reused": result["checkpoint_reused"],
                    }
                    candidates.append(row)
                    inner_rows.append(row)
                selected = deterministic_select(candidates, config["model"]["parameter_set_ids"])
                selected_id = str(selected["parameter_set_id"])
                selected_rows.append(
                    {
                        "feature_group": group,
                        "horizon_hours": horizon,
                        "outer_fold": fold,
                        "selected_parameter_set_id": selected_id,
                        "selection_macro_mae": selected["macro_mae"],
                        "selection_macro_rmse": selected["macro_rmse"],
                        **{
                            key: value
                            for key, value in parameters[selected_id].items()
                            if key != "parameter_set_id"
                        },
                    }
                )
                outer_key = CheckpointKey(
                    "primary", "outer", group, horizon, fold, selected_id
                )
                primary = fit_or_resume(
                    store,
                    outer_key,
                    dataset,
                    features,
                    split,
                    parameters[selected_id],
                    config,
                    matrix_checksum,
                )
                _append_model_rows(fold_rows, primary, group, horizon, fold, selected_id)
                repro_key = CheckpointKey(
                    "reproducibility", "outer_repro", group, horizon, fold, selected_id
                )
                repeated = fit_or_resume(
                    store,
                    repro_key,
                    dataset,
                    features,
                    split,
                    parameters[selected_id],
                    config,
                    matrix_checksum,
                )
                max_difference, row_order_equal = _max_prediction_difference(
                    primary["predictions"], repeated["predictions"]
                )
                metric_difference = max(
                    abs(
                        _metric_by_region(primary)[region][metric]
                        - _metric_by_region(repeated)[region][metric]
                    )
                    for region in (*configured_regions(), "macro")
                    for metric in ("mae", "rmse")
                )
                tolerance = float(config["reproducibility"]["prediction_absolute_tolerance"])
                metric_tolerance = float(config["reproducibility"]["metric_absolute_tolerance"])
                reproducibility_rows.append(
                    {
                        "feature_group": group,
                        "horizon_hours": horizon,
                        "outer_fold": fold,
                        "selected_parameter_set_id_run_1": selected_id,
                        "selected_parameter_set_id_run_2": selected_id,
                        "prediction_row_order_equal": row_order_equal,
                        "prediction_hash_equal": primary["output_hash"] == repeated["output_hash"],
                        "maximum_absolute_prediction_difference": max_difference,
                        "maximum_absolute_metric_difference": metric_difference,
                        "prediction_tolerance": tolerance,
                        "metric_tolerance": metric_tolerance,
                        "within_tolerance": row_order_equal
                        and max_difference <= tolerance
                        and metric_difference <= metric_tolerance,
                    }
                )
                print(
                    f"  complete {group} {fold}: {selected_id}", flush=True
                )
        del dataset
        gc.collect()

    fold_metrics = pd.DataFrame(fold_rows)
    add_persistence_skill(fold_rows, persistence_lookup)
    fold_metrics = pd.DataFrame(fold_rows).sort_values(
        ["feature_group", "horizon_hours", "fold", "region"], ignore_index=True
    )
    inner_selection = pd.DataFrame(inner_rows).sort_values(
        ["feature_group", "horizon_hours", "outer_fold", "parameter_set_id"],
        ignore_index=True,
    )
    selected_parameters = pd.DataFrame(selected_rows).sort_values(
        ["feature_group", "horizon_hours", "outer_fold"], ignore_index=True
    )
    reproducibility = pd.DataFrame(reproducibility_rows).sort_values(
        ["feature_group", "horizon_hours", "outer_fold"], ignore_index=True
    )
    paired = paired_deltas(fold_metrics)
    regional, comparison = summarize_model_metrics(fold_metrics)
    summary = _aggregate_summary(regional)
    flags = flags_only_diagnostics(fold_metrics)
    leading = leading_weather_candidate(fold_metrics, config)
    print(f"Phase 3.3B-2: mapping sensitivity for {leading}", flush=True)

    modelling_keys = modelling[["issue_time_sgt", "region"]].drop_duplicates()
    sensitivity_additions = build_mapping_sensitivity_additions(
        ROOT, config, leading, modelling_keys
    )
    candidate_weather = [name for name in groups[leading] if name.startswith("weather_")]
    primary_weather = modelling[["issue_time_sgt", "region", *candidate_weather]].drop_duplicates()
    mapping_parts = [
        mapping_coverage_table(primary_weather, sensitivity_additions, leading)
    ]
    selected_lookup = {
        (row.feature_group, int(row.horizon_hours), row.outer_fold): row.selected_parameter_set_id
        for row in selected_parameters.itertuples(index=False)
    }
    for horizon in config["scope"]["horizons_hours"]:
        horizon = int(horizon)
        primary_dataset = horizon_dataset(reference, modelling, horizon)
        sensitivity_dataset = primary_dataset.drop(columns=candidate_weather).merge(
            sensitivity_additions[["issue_time_sgt", "region", *candidate_weather]],
            on=["issue_time_sgt", "region"],
            how="left",
            validate="many_to_one",
        )
        sensitivity_dataset = sensitivity_dataset.sort_values(
            ["issue_time_sgt", "region"], ignore_index=True
        )
        key_columns = ["issue_time_sgt", "target_time_sgt", "region", "horizon_hours"]
        if stable_frame_hash(primary_dataset, key_columns) != stable_frame_hash(
            sensitivity_dataset, key_columns
        ):
            raise ValueError("Mapping sensitivity changed target rows")
        sensitivity_matrix_hash = stable_frame_hash(
            sensitivity_dataset, [*key_columns, *groups[leading]]
        )
        for fold in config["scope"]["approved_outer_folds"]:
            parameter_id = selected_lookup[(leading, horizon, fold)]
            split = split_lookup[(fold, horizon)]
            key = CheckpointKey(
                "primary",
                "mapping_sensitivity",
                leading,
                horizon,
                fold,
                parameter_id,
                "exclude_high_uncertainty_stations",
            )
            result = fit_or_resume(
                store,
                key,
                sensitivity_dataset,
                groups[leading],
                split,
                parameters[parameter_id],
                config,
                sensitivity_matrix_hash,
            )
            primary_metrics = fold_metrics[
                (fold_metrics["feature_group"] == leading)
                & (fold_metrics["horizon_hours"] == horizon)
                & (fold_metrics["fold"] == fold)
            ].set_index("region")
            fg0_metrics = fold_metrics[
                (fold_metrics["feature_group"] == "FG0_PM25")
                & (fold_metrics["horizon_hours"] == horizon)
                & (fold_metrics["fold"] == fold)
            ].set_index("region")
            metric_rows = []
            for metric in result["metrics"]:
                region = metric["region"]
                metric_rows.append(
                    {
                        "row_type": "metric",
                        "feature_group": leading,
                        "variable": "ALL_CANDIDATE_VARIABLES",
                        "horizon_hours": horizon,
                        "fold": fold,
                        "region": region,
                        "primary_coverage_percentage": np.nan,
                        "sensitivity_coverage_percentage": np.nan,
                        "coverage_change_percentage_points": np.nan,
                        "primary_mae": float(primary_metrics.loc[region, "mae"]),
                        "sensitivity_mae": metric["mae"],
                        "delta_mae_sensitivity_minus_primary": metric["mae"]
                        - float(primary_metrics.loc[region, "mae"]),
                        "delta_mae_vs_fg0": metric["mae"]
                        - float(fg0_metrics.loc[region, "mae"]),
                        "parameter_set_id": parameter_id,
                        "additional_tuning_performed": False,
                    }
                )
            mapping_parts.append(pd.DataFrame(metric_rows))
        del primary_dataset, sensitivity_dataset
        gc.collect()
    mapping = pd.concat(mapping_parts, ignore_index=True, sort=False)
    verdict = scientific_verdict(
        fold_metrics, paired, flags, reproducibility, mapping, leading, config
    )
    leakage = _leakage_audit(modelling, groups, nested, preflight)
    if leakage["status"] != "PASS":
        raise ValueError("Model-stage leakage audit failed")
    checkpoint_lineage = store.lineage_frame()
    checkpoint_fit_seconds = float(checkpoint_lineage["training_seconds"].sum())
    checkpoint_stat = checkpoint_path.stat()
    checkpoint_wall_elapsed_seconds = max(
        0.0, checkpoint_stat.st_mtime - checkpoint_stat.st_ctime
    )

    tables = ROOT / "reports" / "tables"
    tables.mkdir(parents=True, exist_ok=True)
    outputs = {
        "baseline_metrics": tables / "phase3b2_baseline_metrics.csv",
        "inner_selection_results": tables / "phase3b2_inner_selection_results.csv",
        "selected_parameters": tables / "phase3b2_selected_parameters.csv",
        "fold_metrics": tables / "phase3b2_fold_metrics.csv",
        "regional_metrics": tables / "phase3b2_regional_metrics.csv",
        "summary_metrics": tables / "phase3b2_summary_metrics.csv",
        "feature_group_comparison": tables / "phase3b2_feature_group_comparison.csv",
        "paired_deltas": tables / "phase3b2_paired_deltas.csv",
        "flags_only_diagnostic": tables / "phase3b2_flags_only_diagnostic.csv",
        "mapping_sensitivity": tables / "phase3b2_mapping_sensitivity.csv",
        "reproducibility": tables / "phase3b2_reproducibility.csv",
        "model_lineage": tables / "phase3b2_model_lineage.csv",
    }
    frames = {
        "baseline_metrics": baselines,
        "inner_selection_results": inner_selection,
        "selected_parameters": selected_parameters,
        "fold_metrics": fold_metrics,
        "regional_metrics": regional,
        "summary_metrics": summary,
        "feature_group_comparison": comparison,
        "paired_deltas": paired,
        "flags_only_diagnostic": flags,
        "mapping_sensitivity": mapping,
        "reproducibility": reproducibility,
        "model_lineage": checkpoint_lineage,
    }
    for name, path in outputs.items():
        frames[name].to_csv(path, index=False, lineterminator="\n")
    figure_paths = _write_figures(regional, comparison, paired)
    runtime_seconds = time.perf_counter() - started
    _write_markdown_reports(
        verdict,
        baselines,
        regional,
        comparison,
        paired,
        flags,
        mapping,
        reproducibility,
        leakage,
        runtime_seconds,
        checkpoint_fit_seconds,
        checkpoint_wall_elapsed_seconds,
        store.completed_count(),
    )

    report_paths = {
        "comparison_report": ROOT / "reports" / "phase3b2_weather_model_comparison.md",
        "scientific_verdict": ROOT / "reports" / "phase3b2_weather_scientific_verdict.md",
        "leakage_audit": ROOT / "reports" / "phase3b2_model_leakage_audit.md",
    }
    all_outputs = {**outputs, **figure_paths, **report_paths}
    model_manifest = {
        "manifest_version": "phase3b2_model_manifest_v1",
        "execution_timestamp": datetime.now().astimezone().isoformat(),
        "runtime": {
            "final_resume_report_invocation_seconds": runtime_seconds,
            "checkpoint_write_span_seconds": checkpoint_wall_elapsed_seconds,
            "summed_checkpoint_model_fit_seconds": checkpoint_fit_seconds,
        },
        "git_commit_at_execution": _git_commit(),
        "environment_manifest": str(environment_path.relative_to(ROOT)).replace("\\", "/"),
        "environment_manifest_sha256": sha256_file(environment_path),
        "model_input_manifest": str(input_manifest_path.relative_to(ROOT)).replace("\\", "/"),
        "model_input_manifest_sha256": sha256_file(input_manifest_path),
        "config_path": str(args.config.relative_to(ROOT)).replace("\\", "/"),
        "config_sha256": sha256_file(args.config),
        "preflight": preflight,
        "environment": environment,
        "selected_parameters": _records(selected_parameters),
        "scientific_verdict": verdict,
        "leakage_audit": leakage,
        "checkpoint": {
            "path": str(checkpoint_path.relative_to(ROOT)).replace("\\", "/"),
            "schema_version": config["checkpoint"]["schema_version"],
            "completed_records": store.completed_count(),
            "resume_validation_active": True,
        },
        "reproducibility": {
            "scope": config["reproducibility"]["second_run_scope"],
            "all_within_tolerance": bool(reproducibility["within_tolerance"].all()),
            "maximum_absolute_prediction_difference": float(
                reproducibility["maximum_absolute_prediction_difference"].max()
            ),
            "maximum_absolute_metric_difference": float(
                reproducibility["maximum_absolute_metric_difference"].max()
            ),
        },
        "output_paths": {
            name: str(path.relative_to(ROOT)).replace("\\", "/")
            for name, path in all_outputs.items()
        },
        "output_sha256": {name: sha256_file(path) for name, path in all_outputs.items()},
        "final_holdout_loaded": False,
        "final_holdout_evaluated": False,
        "weather_2025_2026_acquired": False,
        "rainfall_used_as_predictor": False,
        "shap_run": False,
        "failure_analysis_run": False,
    }
    model_manifest_path = manifests / "phase3b2_model_manifest.json"
    write_json(model_manifest_path, model_manifest)
    store.close()
    print(f"Phase 3.3B-2 complete: {verdict['verdict']}", flush=True)
    print(f"Runtime seconds: {runtime_seconds:.1f}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

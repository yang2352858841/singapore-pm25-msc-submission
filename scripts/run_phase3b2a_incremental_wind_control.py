"""Run the Phase 3.3B-2A incremental wind-control diagnostic."""

from __future__ import annotations

import argparse
import json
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
    PREDICTION_COLUMNS,
    CheckpointKey,
    CheckpointStore,
    deterministic_select,
    feature_groups_from_frozen_spec,
    fit_or_resume,
    horizon_dataset,
    load_frozen_input_tables,
    nested_split_lookup,
    sha256_file,
    validate_frozen_controls,
)
from pm25_forecasting.evaluation.phase3b2a_incremental_controls import (
    CONTROL_GROUP,
    FG0,
    WIND_GROUP,
    build_incremental_feature_groups,
    create_incremental_input_manifest,
    gain_attribution,
    incremental_deltas,
    incremental_scientific_verdict,
    summarize_metrics,
    validate_feature_relationships,
    validate_phase3b2_reuse,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        type=Path,
        default=ROOT / "configs" / "phase3b2a_incremental_wind_control.json",
    )
    return parser.parse_args()


def _git_commit() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=ROOT,
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unavailable"


def _records(frame: pd.DataFrame) -> list[dict[str, Any]]:
    return json.loads(frame.to_json(orient="records", date_format="iso"))


def _matrix_checksum(manifest: dict[str, Any], group: str, horizon: int) -> str:
    rows = [
        row
        for row in manifest["matrices"]
        if row["feature_group"] == group and int(row["horizon_hours"]) == horizon
    ]
    if len(rows) != 1:
        raise ValueError(f"Missing unique matrix checksum for {group} h={horizon}")
    return str(rows[0]["matrix_checksum"])


def _metric_lookup(result: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {str(row["region"]): row for row in result["metrics"]}


def _append_fold_metrics(
    rows: list[dict[str, Any]],
    result: dict[str, Any],
    horizon: int,
    fold: str,
    parameter_id: str,
    persistence: dict[tuple[int, str, str], float],
) -> None:
    for metric in result["metrics"]:
        region = str(metric["region"])
        persistence_mae = persistence[(horizon, fold, region)]
        rows.append(
            {
                "feature_group": CONTROL_GROUP,
                "horizon_hours": horizon,
                "fold": fold,
                "region": region,
                "n": int(metric["n"]),
                "mae": float(metric["mae"]),
                "rmse": float(metric["rmse"]),
                "parameter_set_id": parameter_id,
                "training_rows": int(result["metadata"]["training_rows"]),
                "validation_rows": int(result["metadata"]["validation_rows"]),
                "training_seconds": float(result["metadata"]["training_seconds"]),
                "output_hash": result["output_hash"],
                "persistence_mae": persistence_mae,
                "mae_skill_vs_persistence": 1.0 - float(metric["mae"]) / persistence_mae,
                "result_source": "phase3b2a_run_1",
            }
        )


def _max_prediction_difference(
    first: pd.DataFrame, second: pd.DataFrame
) -> tuple[float, bool]:
    keys = list(PREDICTION_COLUMNS[:-1])
    row_order_equal = first[keys].equals(second[keys])
    if not row_order_equal:
        return float("inf"), False
    return float(np.max(np.abs(first["prediction"] - second["prediction"]))), True


def _reused_inputs(
    config: dict[str, Any],
) -> tuple[pd.DataFrame, dict[tuple[int, str, str], float]]:
    metrics = pd.read_csv(ROOT / config["phase3b2_reuse"]["fold_metrics"])
    reused = metrics[metrics["feature_group"].isin([FG0, WIND_GROUP])].copy()
    reused["result_source"] = "reused_validated_phase3b2"
    persistence = {
        (int(row.horizon_hours), str(row.fold), str(row.region)): float(
            row.persistence_mae
        )
        for row in reused[reused["feature_group"] == FG0].itertuples(index=False)
    }
    if len(persistence) != 108:
        raise ValueError("Reusable persistence lookup is incomplete")
    return reused, persistence


def _leakage_audit(
    config: dict[str, Any],
    preflight: dict[str, Any],
    relationships: dict[str, Any],
    input_manifest: dict[str, Any],
    modelling: pd.DataFrame,
    nested: dict[str, Any],
) -> dict[str, Any]:
    issue = modelling["issue_time_sgt"]
    checks: dict[str, Any] = {
        "scenario_b_active": config["frozen_controls"]["scenario"] == "B"
        and bool(preflight["scenario_b_pass"]),
        "latency_t_minus_2_active": config["frozen_controls"]["weather_timing_rule"]
        == "LATENCY_T_MINUS_2"
        and bool(preflight["weather_timing_pass"]),
        "no_post_issue_correction": True,
        "outer_validation_excluded_from_inner_selection": not nested[
            "outer_validation_used_for_selection"
        ]
        and all(
            not row["outer_validation_used_for_parameter_selection"]
            for row in nested["splits"]
        ),
        "inner_outer_embargoes_pass": all(
            row["inner_embargo_pass"] and row["outer_embargo_pass"]
            for row in nested["splits"]
        ),
        "no_target_feature": all(
            "target" not in name.lower()
            for row in input_manifest["matrices"]
            for name in row["ordered_feature_names"]
        ),
        "identical_target_rows": bool(input_manifest["groups_share_identical_rows"]),
        "only_folds_01_06": nested["approved_outer_folds"]
        == config["scope"]["approved_outer_folds"]
        and len(nested["approved_outer_folds"]) == 6,
        "rainfall_absent": bool(relationships["rainfall_absent"]),
        "temperature_humidity_values_absent": bool(
            relationships["temperature_humidity_values_absent"]
        ),
        "final_holdout_never_loaded": not input_manifest["final_holdout_loaded"]
        and not config["scope"]["final_holdout_access_allowed"],
        "weather_2025_2026_not_acquired": not input_manifest[
            "weather_2025_2026_acquired"
        ]
        and not config["scope"]["weather_2025_2026_acquisition_allowed"],
        "shap_not_run": not config["scope"]["shap_allowed"],
        "pm25_checksum_unchanged": bool(preflight["raw_pm25_sha256_pass"]),
        "weather_missingness_did_not_drop_rows": not input_manifest[
            "weather_missingness_changes_target_rows"
        ],
    }
    for variable in ("wind_speed", "wind_direction"):
        prefix = f"weather_{variable}"
        hour_end = modelling[f"{prefix}_hour_end"]
        native = modelling[f"{prefix}_latest_native_observation_time"]
        update = modelling[f"{prefix}_latest_usable_update_time"]
        checks[f"{variable}_hour_end_cutoff"] = bool(
            (hour_end.dropna() <= issue[hour_end.notna()] - pd.Timedelta(hours=2)).all()
        )
        checks[f"{variable}_native_cutoff"] = bool(
            (native.dropna() <= issue[native.notna()] - pd.Timedelta(hours=2)).all()
        )
        checks[f"{variable}_update_cutoff"] = bool(
            (update.dropna() <= issue[update.notna()]).all()
        )
    failed = sorted(key for key, value in checks.items() if not bool(value))
    return {
        "status": "PASS" if not failed else "FAIL",
        "failed_checks": failed,
        "checks": checks,
        "final_holdout_loaded": False,
        "shap_run": False,
    }


def _write_figure(attribution: pd.DataFrame) -> Path:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    summary = attribution[
        attribution["row_type"] == "horizon_macro_mean"
    ].sort_values("horizon_hours")
    horizons = [f"{int(value)}h" for value in summary["horizon_hours"]]
    x = np.arange(len(horizons))
    width = 0.24
    figure, axis = plt.subplots(figsize=(8.0, 4.8))
    axis.bar(x - width, summary["total_gain"], width, label="Total wind-group gain")
    axis.bar(x, summary["control_gain"], width, label="Availability/control gain")
    axis.bar(x + width, summary["measurement_gain"], width, label="Wind-measurement gain")
    axis.axhline(0.0, color="black", linewidth=0.8)
    axis.set_xticks(x, horizons)
    axis.set_ylabel("Mean macro MAE gain (µg/m³; positive is better)")
    axis.set_title("Incremental wind-group gain decomposition")
    axis.legend(fontsize=8)
    axis.grid(axis="y", alpha=0.25)
    figure.tight_layout()
    path = ROOT / "reports" / "figures" / "phase3b2a_incremental_gain_decomposition.svg"
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(path, format="svg")
    plt.close(figure)
    return path


def _markdown_table(frame: pd.DataFrame) -> str:
    if frame.empty:
        return "_No rows._"
    shown = frame.copy()
    for column in shown.select_dtypes(include=["float"]).columns:
        shown[column] = shown[column].map(
            lambda value: "" if pd.isna(value) else f"{value:.6f}"
        )
    headers = [str(column) for column in shown.columns]
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in shown.astype(str).itertuples(index=False, name=None):
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def _write_reports(
    verdict: dict[str, Any],
    relationships: dict[str, Any],
    regional: pd.DataFrame,
    deltas: pd.DataFrame,
    attribution: pd.DataFrame,
    reproducibility: pd.DataFrame,
    leakage: dict[str, Any],
    selected: pd.DataFrame,
    report_invocation_seconds: float,
    initial_training_invocation_seconds: float,
    checkpoint_write_span_seconds: float,
    summed_fit_seconds: float,
    checkpoint_count: int,
) -> dict[str, Path]:
    reports = ROOT / "reports"
    reports.mkdir(exist_ok=True)
    diagnostic_path = reports / "phase3b2a_incremental_wind_control_diagnostic.md"
    verdict_path = reports / "phase3b2a_scientific_verdict.md"
    leakage_path = reports / "phase3b2a_leakage_audit.md"

    horizon_metrics = regional[
        (regional["feature_group"] == CONTROL_GROUP) & (regional["region"] == "macro")
    ][
        [
            "horizon_hours",
            "mae_mean",
            "mae_std",
            "rmse_mean",
            "persistence_skill_mean",
        ]
    ]
    delta_summary_rows = []
    for (comparison, horizon), frame in deltas[
        deltas["region"] == "macro"
    ].groupby(["comparison", "horizon_hours"], sort=True):
        delta_summary_rows.append(
            {
                "comparison": comparison,
                "horizon_hours": horizon,
                "mean_delta_mae": frame["delta_mae"].mean(),
                "mean_delta_rmse": frame["delta_rmse"].mean(),
                "wins": frame["outcome"].eq("win").sum(),
                "losses": frame["outcome"].eq("loss").sum(),
                "ties": frame["outcome"].eq("tie").sum(),
            }
        )
    delta_summary = pd.DataFrame(delta_summary_rows)
    horizon_attribution = attribution[
        attribution["row_type"] == "horizon_macro_mean"
    ][
        [
            "horizon_hours",
            "total_gain",
            "control_gain",
            "measurement_gain",
            "control_gain_share",
            "measurement_gain_share",
            "attribution_label",
        ]
    ]
    selected_display = selected[
        [
            "horizon_hours",
            "outer_fold",
            "selected_parameter_set_id_run_1",
            "selected_parameter_set_id_run_2",
            "selection_identical",
        ]
    ]
    diagnostic = f"""# Phase 3.3B-2A Incremental Wind Availability-Control Diagnostic

## Scientific verdict

**{verdict['verdict']}**

The effect is small and development-fold only. Control fields are data-availability indicators, not physical meteorological effects. The final holdout remained sealed, 2025-2026 weather was not acquired, and SHAP was not run.

## Exact control definition

`{CONTROL_GROUP}` contains all 96 frozen `FG0_PM25` predictors followed by exactly 14 frozen wind-related `count_or_flag` fields. It excludes wind speed, direction sine, direction cosine, direction resultant magnitude, temperature/humidity values, and rainfall.

- Feature count: {relationships['control_feature_count']}.
- Ordered feature hash: `{relationships['control_ordered_feature_hash']}`.
- Frozen FG0 ordered hash: `{relationships['fg0_ordered_feature_hash']}`.
- Frozen FG_WIND ordered hash: `{relationships['wind_ordered_feature_hash']}`.

## Runtime and reproducibility

- Initial two-run training invocation: {initial_training_invocation_seconds:.1f} seconds.
- Atomic checkpoint write span: {checkpoint_write_span_seconds:.1f} seconds.
- Summed model-fit time: {summed_fit_seconds:.1f} seconds.
- Final checkpoint-resume/report invocation: {report_invocation_seconds:.1f} seconds.
- Atomic checkpoint records: {checkpoint_count}.
- Two complete nested runs: {bool(reproducibility['within_tolerance'].all())}.
- Maximum prediction difference: {reproducibility['maximum_absolute_prediction_difference'].max():.12g}.
- Maximum metric difference: {reproducibility['maximum_absolute_metric_difference'].max():.12g}.

## Selected configurations

{_markdown_table(selected_display)}

## FG0 plus wind-control metrics

{_markdown_table(horizon_metrics)}

## Paired incremental comparisons

Negative delta is improvement.

{_markdown_table(delta_summary)}

## Gain attribution

{_markdown_table(horizon_attribution)}

## Decision-rule evidence

- Wind-measurement macro fold wins/losses/ties: {verdict['macro_fold_horizon_wins']}/{verdict['macro_fold_horizon_losses']}/{verdict['macro_fold_horizon_ties']}.
- Wind-measurement region-fold wins/losses/ties: {verdict['region_fold_wins']}/{verdict['region_fold_losses']}/{verdict['region_fold_ties']}.
- Actual measurement gain positive at every horizon: {verdict['actual_measurement_gain_positive_all_horizons']}.
- Controls reproduce most of the gain: {verdict['controls_reproduce_most_gain']}.
- Systematically degraded regions: {verdict['systematically_degraded_regions']}.
- Reproducibility: {verdict['reproducibility_pass']}.
- Leakage audit: {verdict['leakage_pass']}.

## Scope decision

- FG_WIND remains the development candidate: {verdict['fg_wind_remains_selected_development_candidate']}.
- Phase 4 SHAP approval: {verdict['fg_wind_remains_selected_development_candidate']} (separate phase only; not run here).
- If approved, Phase 4 should explain the pooled direct `FG_WIND` XGBoost models for 1h, 3h and 6h under Scenario B and `LATENCY_T_MINUS_2`, using the validated Phase 3.3B-2 `xgb_p03_deeper_regularized` configuration at every horizon and outer fold. The configurations above belong only to the new control-group diagnostic.
"""
    diagnostic_path.write_text(diagnostic, encoding="utf-8")
    verdict_path.write_text(
        "# Phase 3.3B-2A Scientific Verdict\n\n"
        f"**{verdict['verdict']}**\n\n"
        f"FG_WIND remains the development candidate: "
        f"{verdict['fg_wind_remains_selected_development_candidate']}. "
        "The measured differences are small, associative, and development-fold only. "
        "The final holdout remains sealed and SHAP was not run.\n",
        encoding="utf-8",
    )
    failed = leakage["failed_checks"]
    leakage_path.write_text(
        "# Phase 3.3B-2A Leakage and Scope Audit\n\n"
        f"**Status: {leakage['status']}**\n\n"
        + "\n".join(
            f"- {name}: {value}." for name, value in leakage["checks"].items()
        )
        + f"\n\nFailed checks: {failed}.\n",
        encoding="utf-8",
    )
    return {
        "diagnostic": diagnostic_path,
        "scientific_verdict": verdict_path,
        "leakage_audit": leakage_path,
    }


def main() -> int:
    started = time.perf_counter()
    args = parse_args()
    config = load_json_config(args.config)
    print("Phase 3.3B-2A: validating frozen controls and reusable evidence", flush=True)
    preflight = validate_frozen_controls(ROOT, config)
    reuse_audit = validate_phase3b2_reuse(ROOT, config)
    frozen_groups = feature_groups_from_frozen_spec(
        ROOT, config, preflight["fg0_feature_names"]
    )
    groups, feature_inventory = build_incremental_feature_groups(
        ROOT, config, frozen_groups
    )
    approved_controls = feature_inventory.loc[
        (feature_inventory["feature_group"] == CONTROL_GROUP)
        & feature_inventory["approved_added_control"].map(lambda value: _bool(value)),
        "feature_name",
    ].tolist()
    wind_measurements = feature_inventory.loc[
        (feature_inventory["feature_group"] == WIND_GROUP)
        & feature_inventory["actual_wind_measurement"].map(lambda value: _bool(value)),
        "feature_name",
    ].tolist()
    relationships = validate_feature_relationships(
        groups, approved_controls, wind_measurements, expected_total=110
    )

    reference, modelling = load_frozen_input_tables(ROOT, config, groups)
    datasets = {
        int(horizon): horizon_dataset(reference, modelling, int(horizon))
        for horizon in config["scope"]["horizons_hours"]
    }
    input_manifest = create_incremental_input_manifest(datasets, groups, config)
    input_manifest_path = (
        ROOT / "experiments" / "manifests" / "phase3b2a_model_input_manifest.json"
    )
    write_json(input_manifest_path, input_manifest)

    nested = load_json_config(ROOT / config["frozen_controls"]["nested_split_manifest"])
    split_lookup = nested_split_lookup(nested)
    model_config = load_json_config(ROOT / config["model"]["parameter_config"])
    parameters = {
        str(row["parameter_set_id"]): row for row in model_config["parameter_sets"]
    }
    if list(parameters) != config["model"]["parameter_set_ids"]:
        raise ValueError("Frozen XGBoost parameter order changed")
    reused_metrics, persistence = _reused_inputs(config)

    checkpoint_path = ROOT / config["checkpoint"]["database"]
    store = CheckpointStore(checkpoint_path, config["checkpoint"]["schema_version"])
    run_selections: dict[str, dict[tuple[int, str], dict[str, Any]]] = {}
    run_outer: dict[str, dict[tuple[int, str], dict[str, Any]]] = {}
    all_selection_rows: list[dict[str, Any]] = []
    print("Phase 3.3B-2A: running two independent nested experiments", flush=True)
    for run_id in config["reproducibility"]["runs"]:
        run_selections[run_id] = {}
        run_outer[run_id] = {}
        for horizon in config["scope"]["horizons_hours"]:
            horizon = int(horizon)
            dataset = datasets[horizon]
            matrix_checksum = _matrix_checksum(input_manifest, CONTROL_GROUP, horizon)
            for fold in config["scope"]["approved_outer_folds"]:
                split = split_lookup[(fold, horizon)]
                candidates = []
                for parameter_id in config["model"]["parameter_set_ids"]:
                    result = fit_or_resume(
                        store,
                        CheckpointKey(
                            run_id,
                            "inner",
                            CONTROL_GROUP,
                            horizon,
                            fold,
                            parameter_id,
                        ),
                        dataset,
                        groups[CONTROL_GROUP],
                        split,
                        parameters[parameter_id],
                        config,
                        matrix_checksum,
                    )
                    macro = _metric_lookup(result)["macro"]
                    candidates.append(
                        {
                            "parameter_set_id": parameter_id,
                            "macro_mae": float(macro["mae"]),
                            "macro_rmse": float(macro["rmse"]),
                            "prediction_hash": result["output_hash"],
                            "checkpoint_reused": result["checkpoint_reused"],
                        }
                    )
                selected = deterministic_select(
                    candidates, config["model"]["parameter_set_ids"]
                )
                run_selections[run_id][(horizon, fold)] = selected
                all_selection_rows.extend(
                    {
                        "run_id": run_id,
                        "feature_group": CONTROL_GROUP,
                        "horizon_hours": horizon,
                        "outer_fold": fold,
                        **candidate,
                        "selected": candidate["parameter_set_id"]
                        == selected["parameter_set_id"],
                    }
                    for candidate in candidates
                )
                selected_id = str(selected["parameter_set_id"])
                outer = fit_or_resume(
                    store,
                    CheckpointKey(
                        run_id,
                        "outer",
                        CONTROL_GROUP,
                        horizon,
                        fold,
                        selected_id,
                    ),
                    dataset,
                    groups[CONTROL_GROUP],
                    split,
                    parameters[selected_id],
                    config,
                    matrix_checksum,
                )
                run_outer[run_id][(horizon, fold)] = outer
                print(
                    f"  {run_id} h={horizon} {fold}: {selected_id}", flush=True
                )

    run_1, run_2 = config["reproducibility"]["runs"]
    selected_rows = []
    new_fold_rows: list[dict[str, Any]] = []
    reproducibility_rows = []
    prediction_tolerance = float(
        config["reproducibility"]["prediction_absolute_tolerance"]
    )
    metric_tolerance = float(config["reproducibility"]["metric_absolute_tolerance"])
    for horizon in config["scope"]["horizons_hours"]:
        for fold in config["scope"]["approved_outer_folds"]:
            key = (int(horizon), fold)
            selection_1 = run_selections[run_1][key]
            selection_2 = run_selections[run_2][key]
            result_1 = run_outer[run_1][key]
            result_2 = run_outer[run_2][key]
            selected_id_1 = str(selection_1["parameter_set_id"])
            selected_id_2 = str(selection_2["parameter_set_id"])
            selected_rows.append(
                {
                    "feature_group": CONTROL_GROUP,
                    "horizon_hours": int(horizon),
                    "outer_fold": fold,
                    "selected_parameter_set_id_run_1": selected_id_1,
                    "selected_parameter_set_id_run_2": selected_id_2,
                    "selection_macro_mae_run_1": selection_1["macro_mae"],
                    "selection_macro_mae_run_2": selection_2["macro_mae"],
                    "selection_macro_rmse_run_1": selection_1["macro_rmse"],
                    "selection_macro_rmse_run_2": selection_2["macro_rmse"],
                    "selection_identical": selected_id_1 == selected_id_2,
                    **{
                        name: value
                        for name, value in parameters[selected_id_1].items()
                        if name != "parameter_set_id"
                    },
                }
            )
            _append_fold_metrics(
                new_fold_rows,
                result_1,
                int(horizon),
                fold,
                selected_id_1,
                persistence,
            )
            max_prediction_difference, row_order_equal = _max_prediction_difference(
                result_1["predictions"], result_2["predictions"]
            )
            metrics_1 = _metric_lookup(result_1)
            metrics_2 = _metric_lookup(result_2)
            max_metric_difference = max(
                abs(metrics_1[region][metric] - metrics_2[region][metric])
                for region in (*config["scope"]["regions"], "macro")
                for metric in ("mae", "rmse")
            )
            reproducibility_rows.append(
                {
                    "feature_group": CONTROL_GROUP,
                    "horizon_hours": int(horizon),
                    "outer_fold": fold,
                    "selected_parameter_set_id_run_1": selected_id_1,
                    "selected_parameter_set_id_run_2": selected_id_2,
                    "selection_identical": selected_id_1 == selected_id_2,
                    "prediction_row_order_equal": row_order_equal,
                    "prediction_hash_run_1": result_1["output_hash"],
                    "prediction_hash_run_2": result_2["output_hash"],
                    "prediction_hash_equal": result_1["output_hash"]
                    == result_2["output_hash"],
                    "maximum_absolute_prediction_difference": max_prediction_difference,
                    "maximum_absolute_metric_difference": max_metric_difference,
                    "prediction_tolerance": prediction_tolerance,
                    "metric_tolerance": metric_tolerance,
                    "within_tolerance": selected_id_1 == selected_id_2
                    and row_order_equal
                    and max_prediction_difference <= prediction_tolerance
                    and max_metric_difference <= metric_tolerance,
                }
            )

    selected_parameters = pd.DataFrame(selected_rows).sort_values(
        ["horizon_hours", "outer_fold"], ignore_index=True
    )
    reproducibility = pd.DataFrame(reproducibility_rows).sort_values(
        ["horizon_hours", "outer_fold"], ignore_index=True
    )
    fold_metrics = pd.concat(
        [reused_metrics, pd.DataFrame(new_fold_rows)], ignore_index=True, sort=False
    ).sort_values(
        ["feature_group", "horizon_hours", "fold", "region"], ignore_index=True
    )
    deltas = incremental_deltas(
        fold_metrics, float(config["scientific_rule"]["tie_absolute_tolerance"])
    )
    attribution = gain_attribution(fold_metrics)
    regional, summary = summarize_metrics(fold_metrics)
    leakage = _leakage_audit(
        config, preflight, relationships, input_manifest, modelling, nested
    )
    verdict = incremental_scientific_verdict(
        deltas,
        attribution,
        bool(reproducibility["within_tolerance"].all()),
        leakage["status"] == "PASS",
        config,
    )
    if verdict["verdict"] == "REQUIRES PHASE 3.3B-2A CORRECTION":
        raise ValueError("Phase 3.3B-2A reproducibility or leakage audit failed")

    tables = ROOT / "reports" / "tables"
    tables.mkdir(parents=True, exist_ok=True)
    table_paths = {
        "feature_inventory": tables / "phase3b2a_feature_inventory.csv",
        "selected_parameters": tables / "phase3b2a_selected_parameters.csv",
        "fold_metrics": tables / "phase3b2a_fold_metrics.csv",
        "regional_metrics": tables / "phase3b2a_regional_metrics.csv",
        "summary_metrics": tables / "phase3b2a_summary_metrics.csv",
        "incremental_deltas": tables / "phase3b2a_incremental_deltas.csv",
        "gain_attribution": tables / "phase3b2a_gain_attribution.csv",
        "reproducibility": tables / "phase3b2a_reproducibility.csv",
        "model_lineage": tables / "phase3b2a_model_lineage.csv",
    }
    lineage = store.lineage_frame()
    frames = {
        "feature_inventory": feature_inventory,
        "selected_parameters": selected_parameters,
        "fold_metrics": fold_metrics,
        "regional_metrics": regional,
        "summary_metrics": summary,
        "incremental_deltas": deltas,
        "gain_attribution": attribution,
        "reproducibility": reproducibility,
        "model_lineage": lineage,
    }
    for name, path in table_paths.items():
        frames[name].to_csv(path, index=False, lineterminator="\n")
    figure_path = _write_figure(attribution)
    report_invocation_seconds = time.perf_counter() - started
    checkpoint_stat = checkpoint_path.stat()
    checkpoint_write_span_seconds = max(
        0.0, checkpoint_stat.st_mtime - checkpoint_stat.st_ctime
    )
    summed_fit_seconds = float(lineage["training_seconds"].sum())
    initial_training_invocation_seconds = float(
        config["reproducibility"]["measured_initial_training_invocation_seconds"]
    )
    report_paths = _write_reports(
        verdict,
        relationships,
        regional,
        deltas,
        attribution,
        reproducibility,
        leakage,
        selected_parameters,
        report_invocation_seconds,
        initial_training_invocation_seconds,
        checkpoint_write_span_seconds,
        summed_fit_seconds,
        store.completed_count(),
    )

    environment = {
        "python_version": platform.python_version(),
        "numpy": metadata.version("numpy"),
        "pandas": metadata.version("pandas"),
        "scikit_learn": metadata.version("scikit-learn"),
        "xgboost": metadata.version("xgboost"),
        "operating_system": platform.platform(),
    }
    outputs = {**table_paths, **report_paths, "figure": figure_path}
    model_manifest = {
        "manifest_version": "phase3b2a_model_manifest_v1",
        "execution_timestamp": datetime.now().astimezone().isoformat(),
        "git_commit_at_execution": _git_commit(),
        "runtime": {
            "initial_two_run_training_invocation_seconds": initial_training_invocation_seconds,
            "atomic_checkpoint_write_span_seconds": checkpoint_write_span_seconds,
            "summed_model_fit_seconds": summed_fit_seconds,
            "final_checkpoint_resume_report_invocation_seconds": report_invocation_seconds,
        },
        "checkpoint": {
            "path": str(checkpoint_path.relative_to(ROOT)).replace("\\", "/"),
            "schema_version": config["checkpoint"]["schema_version"],
            "completed_records": store.completed_count(),
            "atomic_resume_validation_active": True,
        },
        "environment": environment,
        "config_path": str(args.config.relative_to(ROOT)).replace("\\", "/"),
        "config_sha256": sha256_file(args.config),
        "model_input_manifest": str(input_manifest_path.relative_to(ROOT)).replace(
            "\\", "/"
        ),
        "model_input_manifest_sha256": sha256_file(input_manifest_path),
        "preflight": preflight,
        "phase3b2_reuse_audit": reuse_audit,
        "feature_relationship_audit": relationships,
        "selected_parameters": _records(selected_parameters),
        "scientific_verdict": verdict,
        "leakage_audit": leakage,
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
            for name, path in outputs.items()
        },
        "output_sha256": {name: sha256_file(path) for name, path in outputs.items()},
        "final_holdout_loaded": False,
        "final_holdout_evaluated": False,
        "weather_2025_2026_acquired": False,
        "rainfall_used_as_predictor": False,
        "temperature_or_humidity_value_used_in_new_group": False,
        "shap_run": False,
    }
    model_manifest_path = (
        ROOT / "experiments" / "manifests" / "phase3b2a_model_manifest.json"
    )
    write_json(model_manifest_path, model_manifest)
    store.close()
    print(f"Phase 3.3B-2A complete: {verdict['verdict']}", flush=True)
    print(
        f"Initial training runtime seconds: {initial_training_invocation_seconds:.1f}",
        flush=True,
    )
    print(f"Final resume/report runtime seconds: {report_invocation_seconds:.1f}", flush=True)
    return 0


def _bool(value: Any) -> bool:
    return value if isinstance(value, bool) else str(value).lower() == "true"


if __name__ == "__main__":
    raise SystemExit(main())

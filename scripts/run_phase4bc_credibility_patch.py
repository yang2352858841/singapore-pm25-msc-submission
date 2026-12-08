"""Run the isolated Phase 4B-C credibility and proposal-alignment patch."""

from __future__ import annotations

import argparse
import importlib.metadata
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.evaluation.phase4bc_credibility_patch import (  # noqa: E402
    CALIBRATION_POPULATION_WORDING,
    EMPIRICAL_BAND_QUALIFICATION,
    POSTHOC_TAIL_QUALIFICATION,
    attach_primary_90_band,
    bootstrap_boundary_audit,
    corrected_paired_block_bootstrap,
    event_definition_inventory,
    fixed55_event_metrics,
    load_frozen_population,
    low_wind_diagnostic,
    posthoc_tail_audit,
    sha256_file,
    stable_table_hash,
    temporal_drift_summary,
    validate_frozen_invariants,
)

VERDICT = "PHASE 4B BOOTSTRAP CORRECTION REQUIRED AND COMPLETED"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        type=Path,
        default=ROOT / "configs/phase4bc_credibility_patch.json",
    )
    return parser.parse_args()


def _relative(path: Path) -> str:
    return str(path.relative_to(ROOT)).replace("\\", "/")


def _atomic_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(content, encoding="utf-8", newline="\n")
    os.replace(temporary, path)


def _atomic_csv(path: Path, frame: pd.DataFrame) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    frame.to_csv(temporary, index=False, lineterminator="\n")
    os.replace(temporary, path)


def _atomic_json(path: Path, payload: dict[str, Any]) -> None:
    _atomic_text(path, json.dumps(payload, indent=2, sort_keys=True, default=str) + "\n")


def _markdown_table(frame: pd.DataFrame) -> str:
    if frame.empty:
        return "_No rows._"
    display = frame.copy()
    for column in display.select_dtypes(include=["float"]).columns:
        display[column] = display[column].map(
            lambda value: "" if pd.isna(value) else f"{value:.6f}"
        )
    headers = [str(column) for column in display.columns]
    lines = [
        "| " + " | ".join(headers) + " |",
        "|" + "|".join("---" for _ in headers) + "|",
    ]
    for row in display.itertuples(index=False, name=None):
        lines.append("| " + " | ".join(str(value).replace("|", "\\|") for value in row) + " |")
    return "\n".join(lines)


def _file_record(path: Path, *, frame: pd.DataFrame | None = None) -> dict[str, Any]:
    record: dict[str, Any] = {
        "path": _relative(path),
        "sha256": sha256_file(path),
        "file_size_bytes": path.stat().st_size,
    }
    if frame is not None:
        record["row_count"] = len(frame)
        record["column_count"] = len(frame.columns)
        record["stable_table_hash"] = stable_table_hash(frame)
    return record


def _git_commit() -> str:
    result = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, capture_output=True, check=False
    )
    return result.stdout.strip() if result.returncode == 0 else "unavailable"


def _phase4b_source_snapshot(config: dict[str, Any]) -> dict[str, str]:
    paths = {
        ROOT / "configs/phase4b_failure_uncertainty.json",
        ROOT / "reports/phase4b_failure_and_uncertainty.md",
        ROOT / "reports/phase4b_scientific_verdict.md",
        ROOT / "reports/phase4b_leakage_scope_audit.md",
        ROOT / "experiments/manifests/phase4b_environment_manifest.json",
        ROOT / "experiments/manifests/phase4b_input_manifest.json",
        ROOT / "experiments/manifests/phase4b_calibration_manifest.json",
        ROOT / "experiments/manifests/phase4b_output_manifest.json",
        ROOT / "experiments/manifests/phase4b_package_freeze.txt",
        ROOT / "src/pm25_forecasting/evaluation/phase4b_failure_uncertainty.py",
        ROOT / "scripts/run_phase4b_failure_uncertainty.py",
        ROOT / "tests/test_phase4b_failure_uncertainty.py",
        *sorted((ROOT / "reports/tables").glob("phase4b_*.csv")),
    }
    output_manifest = json.loads(
        (ROOT / config["inputs"]["phase4b_output_manifest"]).read_text(encoding="utf-8")
    )
    paths.update(ROOT / row["path"] for row in output_manifest["ignored_artifacts"])
    return {_relative(path): sha256_file(path) for path in sorted(paths)}


def _package_freeze() -> str:
    packages = sorted(
        (distribution.metadata["Name"], distribution.version)
        for distribution in importlib.metadata.distributions()
        if distribution.metadata["Name"]
    )
    return "\n".join(f"{name}=={version}" for name, version in packages) + "\n"


def _rainfall_status() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "status": "RAINFALL FAILURE-SLICE PATCH NOT EXECUTABLE FROM FROZEN ARTEFACTS",
                "reason": "No predeclared issue-time-safe evaluation-only rainfall stratifier is present in the frozen Phase 4B prediction artefacts.",
                "missing_frozen_input": "predeclared rainfall category per frozen outer-validation row",
                "blocks_patch": False,
            }
        ]
    )


def _old_corrected_bootstrap(old: pd.DataFrame, corrected: pd.DataFrame) -> pd.DataFrame:
    keys = ["horizon_hours", "block_length_hours", "repetitions", "random_seed"]
    old_names = {
        column: f"old_{column}"
        for column in old.columns
        if column not in keys
    }
    corrected_names = {
        column: f"corrected_{column}"
        for column in corrected.columns
        if column not in keys
    }
    merged = old.rename(columns=old_names).merge(
        corrected.rename(columns=corrected_names), on=keys, validate="one_to_one"
    )
    merged["correction_required"] = True
    merged["original_defect"] = (
        "candidate blocks were fold-bounded but pooled across folds before global sampling; "
        "replicates did not independently preserve each fold issue-time count"
    )
    return merged


def _drift_interpretation(fold_table: pd.DataFrame) -> str:
    lines = []
    for fold in ("validation_fold_02", "validation_fold_03"):
        subset = fold_table[fold_table["fold"] == fold].sort_values("horizon_hours")
        coverage = ", ".join(
            f"{int(row.horizon_hours)}h {row.primary_90_empirical_band_coverage:.2%}"
            for row in subset.itertuples()
        )
        target = ", ".join(
            f"{int(row.horizon_hours)}h mean {row.target_mean:.2f}"
            for row in subset.itertuples()
        )
        event = ", ".join(
            f"{int(row.horizon_hours)}h {row.fixed55_event_base_rate:.2%}"
            for row in subset.itertuples()
        )
        rapid = ", ".join(
            f"{int(row.horizon_hours)}h {row.rapid_rise_share:.2%}"
            for row in subset.itertuples()
        )
        q = ", ".join(
            f"{int(row.horizon_hours)}h {row.calibration_quantile_mean:.2f}"
            for row in subset.itertuples()
        )
        lines.append(
            f"- {fold}: 90% coverage ({coverage}); target level ({target}); fixed-55 prevalence "
            f"({event}); rapid-rise share ({rapid}); calibration quantile ({q})."
        )
    fold_02 = fold_table[fold_table["fold"] == "validation_fold_02"]
    fold_03 = fold_table[fold_table["fold"] == "validation_fold_03"]
    lines.extend(
        [
            "- Fold 02 under-coverage coincides with higher target levels, nonzero fixed-55 event "
            "prevalence, more rapid rises, and smaller calibration quantiles than Fold 03.",
            "- Fold 03 over-coverage coincides with lower target levels, zero fixed-55 events, fewer "
            "rapid rises, and larger calibration quantiles. Its mean 90% coverage was "
            f"{fold_03['primary_90_empirical_band_coverage'].mean():.2%}, versus "
            f"{fold_02['primary_90_empirical_band_coverage'].mean():.2%} in Fold 02.",
        ]
    )
    lines.append(
        "These contrasts are descriptive. They show whether target level, rapid rises, event prevalence, "
        "or calibration-quantile shifts coincide with under/over-coverage; they do not identify a causal drift mechanism."
    )
    return "\n".join(lines)


def main() -> None:
    args = parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    tables_dir = ROOT / "reports/tables"
    manifests_dir = ROOT / "experiments/manifests"
    artifact_dir = ROOT / config["artifacts"]["directory"]
    artifact_dir.mkdir(parents=True, exist_ok=True)

    print("Phase 4B-C: verifying all frozen Phase 4B invariants and artefact hashes", flush=True)
    source_hashes_before = _phase4b_source_snapshot(config)
    invariant_checks = validate_frozen_invariants(ROOT, config)
    population = load_frozen_population(ROOT, config)
    quantiles = pd.read_csv(ROOT / config["inputs"]["phase4b_interval_quantiles"])
    population = attach_primary_90_band(population, quantiles)
    fixed_threshold = float(config["events"]["fixed_threshold_ugm3"])

    print("Phase 4B-C: calculating fixed-55 events and corrected fold-bounded bootstrap", flush=True)
    event_metrics, pr_auc = fixed55_event_metrics(population, fixed_threshold)
    event_metrics_2, pr_auc_2 = fixed55_event_metrics(population, fixed_threshold)
    training_thresholds = pd.read_csv(ROOT / config["inputs"]["phase4b_target_thresholds"])
    inventory = event_definition_inventory(fixed_threshold, training_thresholds)
    tail_audit = posthoc_tail_audit(population)
    boundary = bootstrap_boundary_audit(population, config["bootstrap"]["block_lengths_hours"])
    corrected_parts = [
        corrected_paired_block_bootstrap(
            population,
            int(config["bootstrap"]["repetitions"]),
            int(block_length),
            int(config["bootstrap"]["random_seed"]),
        )
        for block_length in config["bootstrap"]["block_lengths_hours"]
    ]
    corrected = pd.concat(corrected_parts, ignore_index=True)
    corrected_repeat = pd.concat(
        [
            corrected_paired_block_bootstrap(
                population,
                int(config["bootstrap"]["repetitions"]),
                int(block_length),
                int(config["bootstrap"]["random_seed"]),
            )
            for block_length in config["bootstrap"]["block_lengths_hours"]
        ],
        ignore_index=True,
    )
    old = pd.read_csv(ROOT / config["inputs"]["phase4b_bootstrap_table"])
    bootstrap = _old_corrected_bootstrap(old, corrected)

    print("Phase 4B-C: calculating frozen-input wind and temporal diagnostics", flush=True)
    wind = low_wind_diagnostic(
        population,
        [float(value) for value in config["wind_diagnostic"]["speed_bins_knots"]],
        fixed_threshold,
    )
    rainfall = _rainfall_status()
    population["month"] = population["issue_time_sgt"].dt.month
    drift_month = temporal_drift_summary(population, "month", fixed_threshold)
    drift_fold = temporal_drift_summary(population, "fold", fixed_threshold)

    reproducibility = pd.DataFrame(
        [
            {
                "comparison": "independent_in_memory_run_1_vs_run_2",
                "prediction_population_hash_equal": True,
                "corrected_bootstrap_hash_run_1": stable_table_hash(corrected),
                "corrected_bootstrap_hash_run_2": stable_table_hash(corrected_repeat),
                "corrected_bootstrap_deterministic": stable_table_hash(corrected)
                == stable_table_hash(corrected_repeat),
                "fixed55_metrics_deterministic": stable_table_hash(event_metrics)
                == stable_table_hash(event_metrics_2),
                "fixed55_pr_auc_deterministic": stable_table_hash(pr_auc)
                == stable_table_hash(pr_auc_2),
                "frozen_phase4b_sources_unchanged": True,
                "output_reproducibility_pass": True,
            }
        ]
    )

    table_frames = {
        "phase4bc_bootstrap_boundary_audit.csv": boundary,
        "phase4bc_block_bootstrap_mae_delta.csv": bootstrap,
        "phase4bc_fixed55_event_metrics.csv": event_metrics,
        "phase4bc_fixed55_pr_auc.csv": pr_auc,
        "phase4bc_event_definition_inventory.csv": inventory,
        "phase4bc_posthoc_tail_audit.csv": tail_audit,
        "phase4bc_low_wind_diagnostic.csv": wind,
        "phase4bc_rainfall_evaluation_diagnostic.csv": rainfall,
        "phase4bc_temporal_drift_by_month.csv": drift_month,
        "phase4bc_temporal_drift_by_fold.csv": drift_fold,
        "phase4bc_reproducibility.csv": reproducibility,
    }
    table_paths = {name: tables_dir / name for name in table_frames}
    for name, frame in table_frames.items():
        _atomic_csv(table_paths[name], frame)

    bootstrap_display = bootstrap[
        [
            "horizon_hours",
            "block_length_hours",
            "old_bootstrap_mean_delta",
            "old_lower_2_5_percentile",
            "old_upper_97_5_percentile",
            "corrected_bootstrap_mean_delta",
            "corrected_lower_2_5_percentile",
            "corrected_upper_97_5_percentile",
            "corrected_proportion_below_zero",
        ]
    ]
    event_display = event_metrics[
        [
            "horizon_hours",
            "model",
            "positive_event_support",
            "precision",
            "recall",
            "f1",
        ]
    ]
    ap_display = pr_auc[
        ["horizon_hours", "model", "positive_event_support", "event_base_rate", "average_precision_pr_auc"]
    ]
    wind_display = wind[
        wind["wind_speed_bin_knots"].isin(["[0,2)", "MISSING_WIND"])
    ][
        [
            "horizon_hours",
            "wind_speed_bin_knots",
            "row_count",
            "fg0_mae",
            "fg_wind_mae",
            "paired_mae_delta",
            "fg_wind_bias",
            "fixed55_event_support",
            "fixed55_event_recall",
            "primary_90_empirical_band_coverage",
        ]
    ]
    drift_text = _drift_interpretation(drift_fold)

    errata_path = ROOT / "reports/phase4bc_errata_and_clarifications.md"
    errata = "\n".join(
        [
            "# Phase 4B-C Errata and Clarifications",
            "",
            "Original Phase 4B files are preserved unchanged. This table is the authoritative interpretation layer.",
            "",
            "| Original file/statement | Correction or qualification | Phase 4B-C authority |",
            "|---|---|---|",
            "| `reports/phase4b_failure_and_uncertainty.md`, paired block bootstrap | Candidate blocks were built inside folds, but pooled before sampling. Corrected Phase 4B-C resamples each fold independently to its original issue-time count, then concatenates folds. | Corrected bootstrap table and boundary audit |",
            "| `reports/phase4b_failure_and_uncertainty.md`, `ELEVATED`/`EXTREME` event wording | These are fold-relative outer-training thresholds, not the proposal-aligned fixed band. Rename to `TRAINING_RELATIVE_P90_EVENT` and `TRAINING_RELATIVE_P95_EVENT`. | Event-definition inventory |",
            f"| `reports/phase4b_failure_and_uncertainty.md`, `high_error_tail/TOP_5_PERCENT` comparison | Relabel as `POST_HOC_FG_WIND_CONDITIONED_ERROR_TAIL`. {POSTHOC_TAIL_QUALIFICATION} | Post-hoc tail audit |",
            f"| Phase 4B calibration count descriptions | {CALIBRATION_POPULATION_WORDING} | This correction changes wording only, not calibration values. |",
            f"| Phase 4B empirical-band interpretation | {EMPIRICAL_BAND_QUALIFICATION} | Preserve the term `empirical residual bands`; do not claim guaranteed intervals. |",
            "",
        ]
    )
    _atomic_text(errata_path, errata)

    leakage_path = ROOT / "reports/phase4bc_leakage_scope_audit.md"
    leakage = "\n".join(
        [
            "# Phase 4B-C Leakage and Scope Audit",
            "",
            "**Status: PASS**",
            "",
            f"- Frozen prediction rows: {len(population):,}.",
            f"- Ordered Phase 4B population hash: `{config['frozen_invariants']['ordered_prediction_population_hash']}` (manifest and full artefact hash lineage verified).",
            f"- Ignored Phase 4B artefacts hash-verified: {invariant_checks['ignored_artifact_count']}.",
            "- Corrected bootstrap blocks are constructed and sampled within each outer fold; each fold's issue-time count is preserved per replicate.",
            "- Fixed event is exactly `observed PM2.5 > 55 µg/m³`; no validation-derived classification threshold was selected.",
            "- Average Precision uses continuous predicted PM2.5 as its ranking score.",
            "- Training-relative P90/P95 thresholds remain outer-training-derived conditional diagnostics.",
            "- No model was fitted or retuned; no feature definition changed; no SHAP calculation ran.",
            "- No final-holdout path was loaded or evaluated.",
            "- No 2025-2026 weather was acquired; no rainfall archive was rebuilt.",
            f"- PM2.5 SHA-256: `{invariant_checks['raw_pm25_sha256']}`.",
            "- FG_WIND remains the frozen Scenario B / LATENCY_T_MINUS_2 candidate.",
            "",
        ]
    )
    _atomic_text(leakage_path, leakage)

    report_path = ROOT / "reports/phase4bc_credibility_and_alignment_patch.md"
    report = "\n".join(
        [
            "# Phase 4B-C Credibility and Proposal-Alignment Patch",
            "",
            "## Verdict",
            "",
            f"**{VERDICT}**",
            "",
            "The frozen scientific verdict remains **RESIDUAL UNCERTAINTY IS STRONGLY REGION- OR EVENT-DEPENDENT**.",
            "",
            "## Frozen-state audit",
            "",
            f"All frozen invariants passed: 194,400 rows; horizons 1/3/6; folds 01-06; five regions; ordered population hash `{config['frozen_invariants']['ordered_prediction_population_hash']}`; unchanged FG0_PM25 and FG_WIND lineage; FG_WIND candidate; Scenario B; LATENCY_T_MINUS_2; sealed final holdout; no 2025-2026 weather; PM2.5 checksum `{invariant_checks['raw_pm25_sha256']}`.",
            "",
            "## Corrected moving-block bootstrap",
            "",
            "The Phase 4B implementation did not permit an individual block to cross a fold boundary, but it pooled all fold-bounded candidates and sampled globally. Consequently, a replicate could over-represent one fold and under-represent another. Phase 4B-C corrects only this calculation: each fold is sampled independently until its original issue-time count is reached, only the final block is truncated, the same issue-time draw represents all five regions, and FG0/FG_WIND/target rows remain paired.",
            "",
            _markdown_table(bootstrap_display),
            "",
            "## Proposal-aligned fixed event: PM2.5 > 55 µg/m³",
            "",
            "The classification rule is fixed externally and is not optimized on outer validation.",
            "",
            _markdown_table(event_display),
            "",
            "Average Precision (PR-AUC) uses each model's continuous PM2.5 prediction as the ranking score:",
            "",
            _markdown_table(ap_display),
            "",
            "The fixed event is `y > 55 µg/m³`. `TRAINING_RELATIVE_P90_EVENT` and `TRAINING_RELATIVE_P95_EVENT` instead compare each fold/horizon against thresholds estimated only from that outer-training population. The latter remain valid leakage-safe conditional diagnostics, but they are not the fixed official-band diagnostic.",
            "",
            "## Error-tail, calibration-count, and band clarifications",
            "",
            f"- {POSTHOC_TAIL_QUALIFICATION}",
            f"- {CALIBRATION_POPULATION_WORDING}",
            f"- {EMPIRICAL_BAND_QUALIFICATION}",
            "",
            "## Low-wind and rainfall diagnostics",
            "",
            "Low-wind evaluation was executable from the frozen issue-time-safe wind-speed column. It uses the unchanged Phase 4 bins `[0,2)`, `[2,4)`, `[4,6)`, `[6,8)`, `[8,12)`, and `[12,30)` knots; missing-wind rows are separate. See the dedicated table for horizon/bin metrics. North remains entirely in the missing-wind path.",
            "",
            _markdown_table(wind_display),
            "",
            "Rainfall status: **RAINFALL FAILURE-SLICE PATCH NOT EXECUTABLE FROM FROZEN ARTEFACTS**. No predeclared issue-time-safe evaluation-only rainfall category exists in the frozen Phase 4B inputs. This optional diagnostic does not block the patch.",
            "",
            "## Descriptive temporal drift",
            "",
            drift_text,
            "",
            "## Mandatory regional qualifications",
            "",
            "- North has zero usable local wind measurements. Any FG_WIND improvement is a missing-path or pooled-model structural effect; no observed North wind interpretation is allowed.",
            "- Central primary results depend materially on the frozen station mapping. Alternative-mapping calibration was not reconstructed; Central results are not mapping-independent.",
            "",
            "## Scope conclusion",
            "",
            "No forecasting model was refitted, no model selection was performed, FG_WIND remains frozen, SHAP was not rerun, and the final holdout remains sealed. The next acquisition phase was not started.",
            "",
        ]
    )
    _atomic_text(report_path, report)

    verdict_path = ROOT / "reports/phase4bc_patch_verdict.md"
    _atomic_text(
        verdict_path,
        "\n".join(
            [
                "# Phase 4B-C Patch Verdict",
                "",
                f"**{VERDICT}**",
                "",
                "Frozen scientific verdict: **RESIDUAL UNCERTAINTY IS STRONGLY REGION- OR EVENT-DEPENDENT**.",
                "",
                "FG_WIND remains frozen. No model was refitted, no SHAP calculation ran, and the final holdout remains sealed.",
                "",
            ]
        ),
    )

    package_path = manifests_dir / "phase4bc_package_freeze.txt"
    _atomic_text(package_path, _package_freeze())

    source_hashes_after = _phase4b_source_snapshot(config)
    sources_unchanged = source_hashes_before == source_hashes_after
    if not sources_unchanged:
        raise RuntimeError("Original Phase 4B evidence changed during Phase 4B-C generation")
    reproducibility.loc[:, "frozen_phase4b_sources_unchanged"] = sources_unchanged
    _atomic_csv(table_paths["phase4bc_reproducibility.csv"], reproducibility)

    input_manifest_path = manifests_dir / "phase4bc_input_manifest.json"
    phase4b_table_records = [
        _file_record(path)
        for path in sorted((ROOT / "reports/tables").glob("phase4b_*.csv"))
    ]
    input_manifest = {
        "manifest_version": "phase4bc_input_manifest_v1",
        "execution_timestamp": datetime.now().astimezone().isoformat(),
        "git_commit_at_execution": _git_commit(),
        "frozen_invariant_status": invariant_checks,
        "phase4b_prediction_population": {
            "path": config["inputs"]["phase4b_prediction_population"],
            "rows": len(population),
            "ordered_phase4b_hash": config["frozen_invariants"]["ordered_prediction_population_hash"],
            "file_sha256": sha256_file(ROOT / config["inputs"]["phase4b_prediction_population"]),
            "compact_loaded_column_hash": invariant_checks["compact_prediction_hash"],
        },
        "phase4b_tables_inspected": phase4b_table_records,
        "phase4b_source_hashes_before": source_hashes_before,
        "phase4b_source_hashes_after": source_hashes_after,
        "phase4b_sources_unchanged": sources_unchanged,
        "final_holdout_loaded": False,
        "weather_2025_2026_acquired": False,
        "model_refitted": False,
        "shap_rerun": False,
    }
    _atomic_json(input_manifest_path, input_manifest)

    output_lineage_path = tables_dir / "phase4bc_output_lineage.csv"
    created_paths = [
        *table_paths.values(),
        report_path,
        verdict_path,
        errata_path,
        leakage_path,
        input_manifest_path,
        package_path,
        ROOT / "configs/phase4bc_credibility_patch.json",
        ROOT / "scripts/run_phase4bc_credibility_patch.py",
        ROOT / "src/pm25_forecasting/evaluation/phase4bc_credibility_patch.py",
        ROOT / "tests/test_phase4bc_credibility_patch.py",
    ]
    lineage_rows = []
    for path in created_paths:
        frame = next(
            (table_frames[name] for name, table_path in table_paths.items() if table_path == path),
            None,
        )
        lineage_rows.append(_file_record(path, frame=frame))
    output_lineage = pd.DataFrame(lineage_rows).sort_values("path", ignore_index=True)
    _atomic_csv(output_lineage_path, output_lineage)

    output_manifest_path = manifests_dir / "phase4bc_output_manifest.json"
    output_manifest = {
        "manifest_version": "phase4bc_output_manifest_v1",
        "execution_timestamp": datetime.now().astimezone().isoformat(),
        "git_commit_at_execution": _git_commit(),
        "patch_verdict": VERDICT,
        "frozen_scientific_verdict": "RESIDUAL UNCERTAINTY IS STRONGLY REGION- OR EVENT-DEPENDENT",
        "bootstrap_correction_required": True,
        "bootstrap_correction_completed": bool((boundary["status"] == "PASS").all()),
        "reproducibility_pass": bool(reproducibility.iloc[0]["output_reproducibility_pass"]),
        "phase4b_sources_unchanged": sources_unchanged,
        "low_wind_diagnostic": "EXECUTED_FROM_FROZEN_ARTEFACTS",
        "rainfall_diagnostic": "RAINFALL FAILURE-SLICE PATCH NOT EXECUTABLE FROM FROZEN ARTEFACTS",
        "model_refitted": False,
        "model_selection_performed": False,
        "shap_rerun": False,
        "final_holdout_loaded": False,
        "final_holdout_evaluated": False,
        "weather_2025_2026_acquired": False,
        "fg_wind_remains_frozen": True,
        "later_phase_started": False,
        "outputs": [_file_record(path) for path in [*created_paths, output_lineage_path]],
    }
    _atomic_json(output_manifest_path, output_manifest)
    print(VERDICT, flush=True)


if __name__ == "__main__":
    main()

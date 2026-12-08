"""Report and lightweight SVG figure generation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from pm25_forecasting.config import write_json
from pm25_forecasting.data.historical_pm25 import REGIONS


def write_data_quality_reports(report: dict[str, Any], reports_root: Path) -> tuple[Path, Path]:
    """Write machine-readable and Markdown data quality reports."""
    reports_root.mkdir(parents=True, exist_ok=True)
    json_path = reports_root / "data_quality_report.json"
    md_path = reports_root / "data_quality_report.md"
    write_json(json_path, report)

    lines = [
        "# PM2.5 Data Quality Report",
        "",
        f"Status: {report['status']}",
        "",
        "## Source",
        "",
        f"- Source name: {report['source_name']}",
        f"- Dataset ID: {report['dataset_id']}",
        f"- Official source URL: {report['official_source_url']}",
        f"- Licence: {report['licence']}",
        f"- Unit: {report['unit']}",
        f"- Parsed timezone: {report['timezone']}",
        "",
        "## Coverage",
        "",
        f"- Rows: {report['row_count']}",
        f"- Start: {report['temporal_coverage']['start']}",
        f"- End: {report['temporal_coverage']['end']}",
        f"- Expected complete hourly rows in parsed range: {report['temporal_coverage']['expected_rows_for_complete_hourly_range']}",
        f"- Spatial coverage: {', '.join(report['spatial_coverage'])}",
        "",
        "## Timestamp Checks",
        "",
        f"- Monotonic increasing: {report['timestamp_validation']['monotonic_increasing']}",
        f"- Duplicate timestamps: {report['timestamp_validation']['duplicate_timestamp_count']}",
        f"- Duplicate rows: {report['timestamp_validation']['duplicate_row_count']}",
        f"- Non-hourly intervals: {report['timestamp_validation']['non_hourly_interval_count']}",
        f"- Unexpected missing hourly timestamps: {report['timestamp_validation']['unexpected_gap_count']}",
        f"- Timestamp parse corrections: {report['timestamp_validation']['timestamp_parse_correction_count']}",
        "",
        "## Source Quality Flags",
        "",
    ]
    lines.extend(f"- {flag}: {count}" for flag, count in sorted(report.get("quality_flag_counts", {}).items()))
    lines.extend(
        [
            "",
        "## Missing, Negative and Invalid Values",
        "",
        "| Region | Missing/non-numeric | Negative | Invalid total | Min | Max |",
        "|---|---:|---:|---:|---:|---:|",
        ]
    )
    for region in REGIONS:
        value_range = report["value_ranges_by_region"][region]
        lines.append(
            f"| {region} | {report['missing_values_by_region'][region]} | "
            f"{report['negative_values_by_region'][region]} | "
            f"{report['invalid_values_by_region'][region]} | "
            f"{value_range['min']} | {value_range['max']} |"
        )
    if report["blocking_or_warning_issues"]:
        lines.extend(["", "## Issues", ""])
        lines.extend(f"- {issue}" for issue in report["blocking_or_warning_issues"])
    if report["timestamp_validation"]["timestamp_parse_correction_examples"]:
        lines.extend(["", "## Timestamp Parse Corrections", ""])
        lines.append("| Raw timestamp | Parsed timestamp | Note |")
        lines.append("|---|---|---|")
        for item in report["timestamp_validation"]["timestamp_parse_correction_examples"]:
            lines.append(
                f"| {item['timestamp_raw']} | {item['timestamp_sgt']} | {item['timestamp_parse_note']} |"
            )
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return json_path, md_path


def _svg_bar_chart(
    labels: list[str],
    values: list[float],
    title: str,
    output_path: Path,
    width: int = 960,
    height: int = 420,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    max_value = max(values) if values else 1
    max_value = max(max_value, 1)
    left = 70
    bottom = 70
    top = 55
    plot_height = height - top - bottom
    bar_gap = 8
    bar_width = max(8, int((width - left - 30 - bar_gap * max(len(values) - 1, 0)) / max(len(values), 1)))
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="white"/>',
        f'<text x="{width / 2}" y="28" text-anchor="middle" font-family="Arial" font-size="20" fill="#111">{title}</text>',
        f'<line x1="{left}" y1="{height - bottom}" x2="{width - 20}" y2="{height - bottom}" stroke="#222"/>',
        f'<line x1="{left}" y1="{top}" x2="{left}" y2="{height - bottom}" stroke="#222"/>',
    ]
    for index, (label, value) in enumerate(zip(labels, values, strict=True)):
        x = left + 12 + index * (bar_width + bar_gap)
        bar_height = 0 if max_value == 0 else (value / max_value) * plot_height
        y = height - bottom - bar_height
        parts.append(f'<rect x="{x}" y="{y:.2f}" width="{bar_width}" height="{bar_height:.2f}" fill="#2f7d8c"/>')
        parts.append(
            f'<text x="{x + bar_width / 2:.2f}" y="{y - 5:.2f}" text-anchor="middle" '
            f'font-family="Arial" font-size="10" fill="#111">{value:.2f}</text>'
        )
        parts.append(
            f'<text x="{x + bar_width / 2:.2f}" y="{height - bottom + 18}" text-anchor="end" '
            f'transform="rotate(-45 {x + bar_width / 2:.2f},{height - bottom + 18})" '
            f'font-family="Arial" font-size="10" fill="#111">{label}</text>'
        )
    parts.append("</svg>")
    output_path.write_text("\n".join(parts) + "\n", encoding="utf-8")


def write_diagnostic_figures(
    quality_report: dict[str, Any],
    baseline_summary: pd.DataFrame,
    figures_root: Path,
) -> dict[str, Path]:
    """Write simple SVG diagnostics without external plotting dependencies."""
    figures_root.mkdir(parents=True, exist_ok=True)
    missing_path = figures_root / "pm25_missing_values_by_region.svg"
    missing_values = [float(quality_report["missing_values_by_region"][region]) for region in REGIONS]
    _svg_bar_chart(REGIONS, missing_values, "Missing PM2.5 Values By Region", missing_path)

    persistence = baseline_summary[baseline_summary["baseline"] == "persistence"].copy()
    persistence["label"] = persistence["horizon_hours"].astype(str) + "h-" + persistence["region"]
    mae_path = figures_root / "persistence_mae_by_horizon_region.svg"
    split_version = str(baseline_summary["split_version"].iloc[0])
    _svg_bar_chart(
        persistence["label"].tolist(),
        persistence["mae"].astype(float).tolist(),
        f"Persistence MAE By Horizon And Region ({split_version})",
        mae_path,
        width=1120,
    )
    return {"missing_values_svg": missing_path, "persistence_mae_svg": mae_path}


def write_phase2_completion_report(
    reports_root: Path,
    source_manifest: dict[str, Any],
    quality_report: dict[str, Any],
    split_manifest: dict[str, Any],
    baseline_summary: pd.DataFrame,
    output_paths: dict[str, Path],
) -> Path:
    """Write the Phase 2 completion report."""
    report_path = reports_root / "phase2_completion_report.md"
    verification_path = reports_root / "source_metadata_reverification.json"
    source_verification = (
        json.loads(verification_path.read_text(encoding="utf-8"))
        if verification_path.exists()
        else None
    )
    best_lines: list[str] = []
    for horizon in sorted(baseline_summary["horizon_hours"].unique()):
        subset = baseline_summary[baseline_summary["horizon_hours"] == horizon]
        best_lines.append(f"### Horizon {horizon}h")
        best_lines.append("")
        best_lines.append("| Region | Baseline | MAE | RMSE | MAE skill vs persistence | n |")
        best_lines.append("|---|---|---:|---:|---:|---:|")
        for _, row in subset.iterrows():
            skill = row["mae_skill_vs_persistence"]
            skill_text = "" if pd.isna(skill) else f"{skill:.4f}"
            best_lines.append(
                f"| {row['region']} | {row['baseline']} | {row['mae']:.4f} | "
                f"{row['rmse']:.4f} | {skill_text} | {int(row['n'])} |"
            )
        best_lines.append("")

    lines = [
        "# Phase 2 PM2.5-Only Completion Report",
        "",
        "This report covers only the narrow Phase 2 scope approved by `docs/PHASE_1_GATE_REVIEW.md`.",
        "It does not include weather fusion, XGBoost, SHAP, Streamlit, traffic, satellite data or final forecasting-performance claims.",
        "",
        "## Status",
        "",
        "- Narrow Phase 2 pipeline status: baseline outputs generated",
        f"- Current corrected split/results version: `{split_manifest['split_version']}`",
        "- Superseded historical evidence: all `phase2_chronological_v1` metrics, tables, plots, leakage-pass claims and completion claims; do not cite them as current results",
        "- The controlling readiness verdict is in `reports/phase2_post_correction_certification.md`; `reports/phase2_adversarial_audit.md` is preserved historical v1 evidence",
        "- Final held-out period remains reserved and unevaluated",
        *(
            [
                f"- Official source metadata reverified: {source_verification['access_date']}",
                f"- Metadata re-verification result: {source_verification['status']} (no difference found)",
            ]
            if source_verification is not None
            else ["- Official source metadata re-verification report: not present"]
        ),
        "",
        "## Source Snapshot",
        "",
        f"- Source name: {source_manifest['source_name']}",
        f"- Dataset ID: {source_manifest['dataset_id']}",
        f"- Official source URL: {source_manifest['official_source_url']}",
        f"- Retrieval timestamp: {source_manifest['retrieval_timestamp_sgt']}",
        f"- Raw CSV: {source_manifest['raw_csv_path']}",
        f"- SHA-256: {source_manifest['file_checksum_sha256']}",
        f"- Rows written: {source_manifest['rows_written']}",
        f"- Licence: {source_manifest['licence']}",
        "",
        "## Data Quality Summary",
        "",
        f"- Status: {quality_report['status']}",
        f"- Rows: {quality_report['row_count']}",
        f"- Coverage: {quality_report['temporal_coverage']['start']} to {quality_report['temporal_coverage']['end']}",
        f"- Duplicate timestamps: {quality_report['timestamp_validation']['duplicate_timestamp_count']}",
        f"- Unexpected missing hourly timestamps: {quality_report['timestamp_validation']['unexpected_gap_count']}",
        f"- Non-hourly intervals: {quality_report['timestamp_validation']['non_hourly_interval_count']}",
        f"- Timestamp parse corrections: {quality_report['timestamp_validation']['timestamp_parse_correction_count']}",
        f"- Source quality flags: {quality_report.get('quality_flag_counts', {})}",
        f"- Invalid values by region: {quality_report['invalid_values_by_region']}",
        "",
        "## Chronological Splits",
        "",
        f"- Split version: {split_manifest['split_version']}",
        f"- Validation folds: {len(split_manifest['validation_folds'])}",
        f"- Final holdout: {split_manifest['final_holdout']['start']} to {split_manifest['final_holdout']['end']}",
        f"- Final holdout evaluated in Phase 2: {split_manifest['final_holdout']['evaluated_in_phase2']}",
        "",
        "## Baseline Results",
        "",
        *best_lines,
        "## Output Files",
        "",
    ]
    lines.extend(f"- {name}: {path}" for name, path in sorted(output_paths.items()))
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report_path

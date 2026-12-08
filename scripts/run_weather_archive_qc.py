"""Run archive-scale streaming QC without producing modelling features."""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.data.weather_archive_qc import (
    build_lifecycle,
    build_mapping_review,
    read_manifest,
    scan_archive,
    validate_download_manifest_files,
)
from pm25_forecasting.data.weather_ingestion import (
    load_json,
    now_sgt,
    verify_pm25_controls,
    write_json_atomic,
)

TABLES = ROOT / "reports/tables"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        type=Path,
        default=ROOT / "configs/weather_bulk_ingestion.json",
    )
    return parser.parse_args()


def write_rows(path: Path, rows: list[dict[str, Any]], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n", extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    args = parse_args()
    config_path = args.config if args.config.is_absolute() else ROOT / args.config
    config = load_json(config_path)
    source_config = load_json(ROOT / config["source_config"])
    pm25_before = verify_pm25_controls(ROOT, source_config)
    manifest_path = ROOT / config["download_manifest"]
    manifest = read_manifest(manifest_path)
    completed = validate_download_manifest_files(manifest)

    missingness: list[dict[str, Any]] = []
    gaps: list[dict[str, Any]] = []
    latency: list[dict[str, Any]] = []
    metadata_versions = []
    qc_files: list[dict[str, Any]] = []
    for index, row in enumerate(completed, start=1):
        variable = row["variable"]
        variable_config = source_config["variables"][variable]
        print(
            f"Streaming QC {index}/{len(completed)}: {variable} {row['year']}",
            flush=True,
        )
        result = scan_archive(
            Path(row["raw_path"]),
            variable,
            int(row["year"]),
            int(variable_config["native_interval_minutes"]),
            str(variable_config["expected_unit"]),
            config["required_columns"],
        )
        missingness.extend(result["summary_rows"])
        gaps.extend(result["gap_rows"])
        latency.extend(result["latency_rows"])
        metadata_versions.extend(result["metadata_versions"])
        qc_files.append(
            {
                "variable": variable,
                "year": row["year"],
                "dataset_id": row["dataset_id"],
                "row_count": result["row_count"],
                "station_count": result["station_count"],
                "missing_station_id_count": result["missing_station_id_count"],
                "wrong_unit_count": result["wrong_unit_count"],
                "out_of_order_count": sum(item["out_of_order_count"] for item in result["summary_rows"]),
                "qc_status": (
                    "failed"
                    if result["wrong_unit_count"]
                    else (
                        "passed_with_unsorted_source_rows"
                        if any(item["out_of_order_count"] for item in result["summary_rows"])
                        else "passed"
                    )
                ),
            }
        )

    lifecycle, conflicts = build_lifecycle(metadata_versions)
    mapping = build_mapping_review(lifecycle, conflicts, source_config) if lifecycle else []
    write_rows(
        TABLES / "weather_archive_missingness.csv",
        missingness,
        [
            "variable", "year", "station_id", "record_count", "unique_timestamps",
            "duplicate_count", "conflicting_duplicate_count", "source_null_count",
            "missing_record_count", "missing_timestamp_count", "aggregation_gap_count",
            "insufficient_station_coverage_count", "invalid_value_count", "first_timestamp",
            "last_timestamp", "station_count_in_variable_year", "station_coordinate_versions",
            "station_name_versions", "out_of_order_count",
        ],
    )
    write_rows(
        TABLES / "weather_archive_gaps.csv",
        gaps,
        ["variable", "year", "station_id", "number_of_detected_gaps", "missing_record_count", "longest_observed_gap_minutes", "native_interval_minutes"],
    )
    write_rows(
        TABLES / "weather_station_lifecycle.csv",
        lifecycle,
        ["station_id", "first_observed_timestamp", "last_observed_timestamp", "variables_observed", "variable_membership_count", "station_name_versions", "station_names", "coordinate_versions", "coordinates", "activation_observed", "retirement_or_archive_end"],
    )
    write_rows(
        TABLES / "weather_station_metadata_conflicts.csv",
        conflicts,
        ["station_id", "variable", "station_name", "latitude", "longitude", "first_timestamp", "last_timestamp", "record_count", "multiple_names_for_station", "multiple_coordinates_for_station", "manual_review_reason"],
    )
    write_rows(
        TABLES / "weather_update_latency_distribution.csv",
        latency,
        ["variable", "year", "delay_bin_minutes", "record_count", "fraction", "delay_min_minutes", "delay_mean_minutes", "delay_max_minutes", "publication_latency_documented"],
    )
    write_rows(
        TABLES / "weather_mapping_review.csv",
        mapping,
        ["station_id", "latest_station_name", "latest_latitude", "latest_longitude", "assigned_region", "mapping_method", "distance_to_region_reference_km", "distance_margin_km", "boundary_uncertainty", "boundary_uncertainty_reason", "additional_manual_review", "additional_manual_review_reason", "manual_review", "exact_manual_review_reason", "mapping_selected_from_model_performance"],
    )

    all_files = len(manifest.get("files", []))
    complete = len(completed) == 40 and all_files == 40
    boundary = [row for row in mapping if row["boundary_uncertainty"]]
    additional = [row for row in mapping if row["additional_manual_review"]]
    multiple_coordinates = [row for row in lifecycle if int(row["coordinate_versions"]) > 1]
    multiple_names = [row for row in lifecycle if int(row["station_name_versions"]) > 1]
    with (TABLES / "weather_mapping_uncertainty.csv").open(
        "r", encoding="utf-8", newline=""
    ) as handle:
        original_boundary_ids = {
            row["station_id"] for row in csv.DictReader(handle)
        }
    archive_boundary_ids = {row["station_id"] for row in boundary}
    retained_boundary_ids = sorted(original_boundary_ids & archive_boundary_ids)
    added_boundary_ids = sorted(archive_boundary_ids - original_boundary_ids)
    additional_ids = sorted(row["station_id"] for row in additional)
    overlapping_review_ids = sorted(
        row["station_id"] for row in additional if row["boundary_uncertainty"]
    )
    membership: dict[tuple[str, int], set[str]] = {}
    for row in missingness:
        membership.setdefault((row["variable"], int(row["year"])), set()).add(
            row["station_id"]
        )
    membership_ranges = {
        variable: (
            min(len(stations) for (name, _), stations in membership.items() if name == variable),
            max(len(stations) for (name, _), stations in membership.items() if name == variable),
        )
        for variable in config["variable_order"]
    }
    latency_records = sum(int(row["record_count"]) for row in latency)
    negative_latency = sum(
        int(row["record_count"])
        for row in latency
        if row["delay_bin_minutes"] == "negative"
    )
    invalid_by_variable = {
        variable: sum(
            int(row["invalid_value_count"])
            for row in missingness
            if row["variable"] == variable
        )
        for variable in config["variable_order"]
    }
    report = [
        "# Phase 3.3A Weather Archive QC Report",
        "",
        f"Updated: {now_sgt()}",
        "",
        "## Scope and verdict",
        "",
        f"- Checksummed files scanned: {len(completed)}/40",
        f"- Archive-scale QC complete: {complete}",
        f"- Repeated weather gate ready for review: {complete}",
        "- Weather modelling/features/SHAP/Streamlit/final-holdout evaluation: not performed",
        "- Primary timing assumption: W2, observations through t-2, additionally requiring `reading_update_timestamp <= issue_time`.",
        "- **WEATHER PUBLICATION LATENCY NOT DOCUMENTED.** W2 is a conservative project assumption, not an official latency rule.",
        "",
        "## Streaming QC findings",
        "",
        f"- Station-variable-year rows: {len(missingness)}",
        f"- Source nulls: {sum(int(row['source_null_count']) for row in missingness)}",
        f"- Missing records inferred from native cadence gaps: {sum(int(row['missing_record_count']) for row in missingness)}",
        f"- Missing timestamps: {sum(int(row['missing_timestamp_count']) for row in missingness)}",
        f"- Duplicate rows: {sum(int(row['duplicate_count']) for row in missingness)}",
        f"- Conflicting duplicates: {sum(int(row['conflicting_duplicate_count']) for row in missingness)}",
        f"- Invalid values: {sum(int(row['invalid_value_count']) for row in missingness)}",
        f"- Out-of-order source rows: {sum(int(row['out_of_order_count']) for row in missingness)}; duplicate and gap counts use order-independent bounded cadence arrays.",
        f"- Update-latency distribution coverage: {latency_records}/{sum(int(row['record_count']) for row in missingness)} records; {negative_latency} negative delays remain flagged rather than corrected.",
        f"- Invalid values by variable: {invalid_by_variable}.",
        f"- Total detected gap runs: {sum(int(row['number_of_detected_gaps']) for row in gaps)}; longest observed endpoint-to-endpoint gap: {max(float(row['longest_observed_gap_minutes']) for row in gaps) if gaps else 0} minutes.",
        "- Aggregation gaps and insufficient-station coverage remain zero/not-applicable because no hourly regional features were generated.",
        "- Observed zero rainfall remains valid and is not counted as missing.",
        "",
        "## Station lifecycle and mapping review",
        "",
        f"- Distinct station IDs: {len(lifecycle)}",
        f"- Stations with multiple coordinate versions: {len(multiple_coordinates)}",
        f"- Stations with multiple name versions: {len(multiple_names)}",
        f"- Boundary-uncertainty stations under the frozen rule: {len(boundary)}",
        f"- Additional metadata/manual-review stations: {len(additional)}",
        "- Every review row and exact reason is recorded in `reports/tables/weather_mapping_review.csv`.",
        "- Assignments are deterministic nearest-centroid approximations and were not changed from model performance.",
        "",
        "### Boundary-uncertainty review",
        "",
        f"- Original Phase 3.2 sampled flags retained ({len(retained_boundary_ids)}): `{', '.join(retained_boundary_ids)}`.",
        f"- Full-archive additions ({len(added_boundary_ids)}): `{', '.join(added_boundary_ids) or 'none'}`.",
        "",
        "### Additional manual-review flags",
        "",
        f"- Additional metadata flags ({len(additional_ids)}): `{', '.join(additional_ids)}`.",
        f"- Additional flags overlapping boundary uncertainty ({len(overlapping_review_ids)}): `{', '.join(overlapping_review_ids)}`.",
        f"- Multiple-coordinate stations: `{', '.join(sorted(row['station_id'] for row in multiple_coordinates))}`.",
        f"- Multiple-name stations: `{', '.join(sorted(row['station_id'] for row in multiple_names))}`.",
        "- Exact names, coordinates, effective ranges and reasons are retained in the metadata-conflict and mapping-review tables.",
        "",
        "### Lifecycle and variable membership",
        "",
        f"- Per-year station-count ranges: {membership_ranges}.",
        "- First/last observations, activation evidence, variable memberships and archive-end/last-observation status are retained in the lifecycle table.",
        "",
        "## Missingness category boundary",
        "",
        "`source_null`, `missing_record`, `missing_timestamp`, `aggregation_gap`, and `insufficient_station_coverage` remain separate columns. No missing value is converted to zero.",
    ]
    (ROOT / "reports/weather_archive_qc_report.md").write_text(
        "\n".join(report) + "\n", encoding="utf-8"
    )
    pm25_after = verify_pm25_controls(ROOT, source_config)
    manifest["updated_at_sgt"] = now_sgt()
    manifest["raw_pm25_sha256_after"] = pm25_after
    manifest["archive_qc"] = {
        "completed": complete,
        "files_scanned": len(completed),
        "qc_record_count": sum(int(row["record_count"]) for row in missingness),
        "unique_timestamp_count": sum(int(row["unique_timestamps"]) for row in missingness),
        "duplicate_count": sum(int(row["duplicate_count"]) for row in missingness),
        "conflicting_duplicate_count": sum(
            int(row["conflicting_duplicate_count"]) for row in missingness
        ),
        "source_null_count": sum(int(row["source_null_count"]) for row in missingness),
        "missing_record_count": sum(int(row["missing_record_count"]) for row in missingness),
        "missing_timestamp_count": sum(
            int(row["missing_timestamp_count"]) for row in missingness
        ),
        "invalid_value_count": sum(int(row["invalid_value_count"]) for row in missingness),
        "out_of_order_source_row_count": sum(
            int(row["out_of_order_count"]) for row in missingness
        ),
        "negative_update_latency_count": sum(
            int(row["record_count"])
            for row in latency
            if row["delay_bin_minutes"] == "negative"
        ),
        "station_count": len(lifecycle),
        "boundary_uncertainty_station_count": len(boundary),
        "additional_manual_review_station_count": len(additional),
        "repeated_weather_gate_ready": complete,
        "weather_scenario": "W2",
        "publication_latency_status": "WEATHER PUBLICATION LATENCY NOT DOCUMENTED",
        "final_holdout_evaluated": False,
        "final_holdout_pm25_values_requested": False,
    }
    if pm25_before != pm25_after:
        raise ValueError("Immutable PM2.5 checksum changed during archive QC")
    write_json_atomic(manifest_path, manifest)
    print(f"Archive QC complete: {complete}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

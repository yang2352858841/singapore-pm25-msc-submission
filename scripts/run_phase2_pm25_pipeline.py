"""Run the approved narrow Phase 2 PM2.5-only pipeline."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.config import load_json_config, write_json
from pm25_forecasting.data.historical_pm25 import (
    build_auditable_hourly_pm25_table,
    download_historical_pm25_snapshot,
    load_processed_wide,
    parse_pm25_csv,
    print_expected_source_metadata,
    validate_pm25_wide,
    write_processed_tables,
)
from pm25_forecasting.evaluation.baselines import (
    evaluate_validation_baselines,
    write_baseline_outputs,
)
from pm25_forecasting.evaluation.splits import (
    assert_split_integrity,
    create_chronological_splits,
    write_split_manifest,
)
from pm25_forecasting.reports import (
    write_data_quality_reports,
    write_diagnostic_figures,
    write_phase2_completion_report,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-config", type=Path, default=ROOT / "configs" / "data_sources.json")
    parser.add_argument("--baseline-config", type=Path, default=ROOT / "configs" / "phase2_baselines.json")
    parser.add_argument("--raw-root", type=Path, default=ROOT / "data" / "raw" / "pm25")
    parser.add_argument("--processed-root", type=Path, default=ROOT / "data" / "processed" / "pm25")
    parser.add_argument("--interim-root", type=Path, default=ROOT / "data" / "interim" / "pm25")
    parser.add_argument("--reports-root", type=Path, default=ROOT / "reports")
    parser.add_argument("--page-size", type=int, default=5000)
    parser.add_argument(
        "--raw-csv",
        type=Path,
        default=None,
        help="Use an existing raw CSV instead of downloading. This is for parser debugging only.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    source_config = load_json_config(args.source_config)["historical_pm25"]
    baseline_config = load_json_config(args.baseline_config)

    print(print_expected_source_metadata(source_config))
    if args.raw_csv is None:
        snapshot = download_historical_pm25_snapshot(
            source_config=source_config,
            raw_root=args.raw_root,
            page_size=args.page_size,
        )
        source_manifest = json.loads(snapshot.manifest_path.read_text(encoding="utf-8"))
        raw_csv_path = snapshot.raw_csv_path
        snapshot_id = snapshot.snapshot_id
        retrieved_at_sgt = snapshot.retrieved_at_sgt
    else:
        raw_csv_path = args.raw_csv
        sibling_manifest = raw_csv_path.parent / "source_manifest.json"
        if sibling_manifest.exists():
            source_manifest = json.loads(sibling_manifest.read_text(encoding="utf-8"))
            snapshot_id = source_manifest["snapshot_id"]
            retrieved_at_sgt = source_manifest["retrieval_timestamp_sgt"]
        else:
            snapshot_id = "manual_existing_raw_csv"
            retrieved_at_sgt = "manual_existing_raw_csv"
            source_manifest = {
                "source_name": source_config["source_name"],
                "agency": source_config["agency"],
                "dataset_id": source_config["dataset_id"],
                "official_source_url": source_config["official_source_url"],
                "raw_csv_path": str(raw_csv_path),
                "retrieval_timestamp_sgt": retrieved_at_sgt,
                "snapshot_id": snapshot_id,
                "file_checksum_sha256": "not_computed_for_manual_existing_raw_csv",
                "rows_written": "not_downloaded_in_this_run",
                "licence": source_config["licence"],
            }

    parsed = parse_pm25_csv(
        raw_csv_path,
        dataset_id=source_config["dataset_id"],
        snapshot_id=snapshot_id,
        retrieved_at_sgt=retrieved_at_sgt,
    )
    wide = build_auditable_hourly_pm25_table(parsed)
    quality_report = validate_pm25_wide(wide, source_config)
    if quality_report["status"] == "fail":
        write_data_quality_reports(quality_report, args.reports_root)
        raise SystemExit("Blocking PM2.5 data quality issue found; stopping before modelling.")

    wide_path, long_path = write_processed_tables(wide, args.processed_root)
    write_data_quality_reports(quality_report, args.reports_root)
    write_json(ROOT / "data" / "source_manifest.json", source_manifest)

    processed_wide = load_processed_wide(wide_path)
    split_manifest = create_chronological_splits(
        processed_wide["timestamp_sgt"],
        baseline_config["evaluation_policy"],
        max_horizon_hours=max(baseline_config["horizons_hours"]),
    )
    assert_split_integrity(split_manifest)
    split_path = ROOT / "experiments" / "manifests" / "phase2_chronological_splits.json"
    write_split_manifest(split_manifest, split_path)

    predictions, by_split, summary, leakage_audit = evaluate_validation_baselines(
        processed_wide,
        split_manifest,
        horizons_hours=baseline_config["horizons_hours"],
        rolling_window_hours=int(baseline_config["rolling_median_window_hours"]),
    )
    baseline_paths = write_baseline_outputs(
        predictions,
        by_split,
        summary,
        leakage_audit,
        interim_root=args.interim_root,
        reports_root=args.reports_root,
    )
    figure_paths = write_diagnostic_figures(
        quality_report,
        summary,
        figures_root=args.reports_root / "figures",
    )
    output_paths = {
        "processed_wide_table": wide_path,
        "processed_long_table": long_path,
        "split_manifest": split_path,
        **baseline_paths,
        **figure_paths,
    }
    completion_path = write_phase2_completion_report(
        reports_root=args.reports_root,
        source_manifest=source_manifest,
        quality_report=quality_report,
        split_manifest=split_manifest,
        baseline_summary=summary,
        output_paths=output_paths,
    )
    print(f"Phase 2 PM2.5-only pipeline complete: {completion_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

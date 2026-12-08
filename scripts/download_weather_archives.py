"""Plan and sequentially acquire approved 2017-2024 official weather archives."""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.data.weather_ingestion import (
    build_archive_plan,
    download_one,
    git_ignore_check,
    initial_manifest,
    load_json,
    merge_manifest,
    now_sgt,
    resolve_data_root,
    storage_preflight,
    validate_scope_controls,
    verify_pm25_controls,
    write_json_atomic,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        type=Path,
        default=ROOT / "configs/weather_bulk_ingestion.json",
    )
    parser.add_argument("--plan-only", action="store_true")
    parser.add_argument("--variable")
    parser.add_argument("--year", type=int)
    parser.add_argument("--limit", type=int)
    return parser.parse_args()


def _display_gib(value: int | None) -> str:
    return "" if value is None else f"{value / 2**30:.2f}"


def write_inventory(path: Path, manifest: dict) -> None:
    fields = [
        "variable",
        "year",
        "dataset_id",
        "official_source_url",
        "expected_size_bytes",
        "expected_size_gib",
        "expected_record_count",
        "actual_size_bytes",
        "actual_size_gib",
        "actual_record_count",
        "expected_size_match",
        "retrieval_start_time_sgt",
        "retrieval_completion_time_sgt",
        "sha256",
        "download_status",
        "retry_count",
        "validation_status",
        "raw_path",
        "error",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for source in manifest["files"]:
            row = {key: source.get(key) for key in fields}
            row["expected_size_gib"] = _display_gib(source.get("expected_size_bytes"))
            row["actual_size_gib"] = _display_gib(source.get("actual_size_bytes"))
            writer.writerow(row)


def write_status(path: Path, manifest: dict) -> None:
    storage = manifest["storage_preflight"]
    completed = [row for row in manifest["files"] if row["download_status"] in {"completed", "skipped_validated"}]
    failed = [row for row in manifest["files"] if row["download_status"] == "failed"]
    remaining = len(manifest["files"]) - len(completed)
    actual_bytes = sum(int(row.get("actual_size_bytes") or 0) for row in completed)
    actual_records = sum(int(row.get("actual_record_count") or 0) for row in completed)
    retried = [row for row in manifest["files"] if int(row.get("retry_count") or 0) > 0]
    metadata_size_differences = [
        row for row in completed if row.get("expected_size_match") is False
    ]
    lines = [
        "# Phase 3.3A Weather Bulk Ingestion Status",
        "",
        f"Updated: {manifest['updated_at_sgt']}",
        "",
        "## Safety preflight",
        "",
        f"- Selected data directory: `{storage['data_root']}`",
        f"- Available storage: {storage['available_gib']:.2f} GiB",
        f"- Expected source downloads: {storage['expected_source_gib']:.2f} GiB",
        f"- Expected temporary processing: {storage['expected_temporary_gib']:.2f} GiB",
        f"- Expected processed/audit outputs allowance: {storage['expected_processed_gib']:.2f} GiB",
        f"- Safety margin: {storage['safety_margin_gib']:.2f} GiB",
        f"- Estimated peak requirement: {storage['estimated_required_gib']:.2f} GiB",
        f"- Storage check passed: {storage['sufficient']}",
        f"- Git ignore protection passed: {manifest['git_ignore_protection_passed']}",
        f"- Final PM2.5 holdout evaluated: {manifest['final_holdout_evaluated']}",
        f"- Immutable PM2.5 SHA-256: `{manifest['raw_pm25_sha256_after']}`",
        "",
        "## Acquisition state",
        "",
        f"- Approved files: {len(manifest['files'])}",
        f"- Completed/checksummed: {len(completed)}",
        f"- Remaining: {remaining}",
        f"- Failed: {len(failed)}",
        f"- Delivered CSV size: {actual_bytes / 2**30:.2f} GiB",
        f"- Official records acquired: {actual_records:,}",
        f"- SHA-256 checksums produced: {sum(bool(row.get('sha256')) for row in completed)}",
        f"- Files with catalogue/delivered byte-size differences: {len(metadata_size_differences)}; completeness is controlled by official datastore record count, schema/readability and SHA-256.",
        f"- Files retried: {len(retried)}; total retries: {sum(int(row.get('retry_count') or 0) for row in manifest['files'])}",
        f"- Resume strategy: {manifest['resume_strategy']}",
        "",
        "Weather modelling, weather feature generation, SHAP, Streamlit and final-holdout evaluation were not performed.",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    config_path = args.config if args.config.is_absolute() else ROOT / args.config
    local_path = ROOT / "configs/weather_bulk_ingestion.local.json"
    if args.config == ROOT / "configs/weather_bulk_ingestion.json" and local_path.exists():
        config_path = local_path
    config = load_json(config_path)
    validate_scope_controls(config)
    source_config = load_json(ROOT / config["source_config"])
    pm25_sha256 = verify_pm25_controls(ROOT, source_config)
    plan = build_archive_plan(ROOT, config, source_config)
    data_root = resolve_data_root(ROOT, config)
    preflight = storage_preflight(data_root, plan, config)
    ignored = git_ignore_check(ROOT, data_root)
    if not ignored:
        raise RuntimeError("Git ignore protection failed; refusing bulk download")
    if not preflight["sufficient"]:
        raise RuntimeError(
            f"Insufficient storage: {preflight['available_gib']:.2f} GiB available, "
            f"{preflight['estimated_required_gib']:.2f} GiB plus reserved free space required"
        )

    manifest_path = ROOT / config["download_manifest"]
    fresh = initial_manifest(plan, preflight, pm25_sha256)
    fresh["git_ignore_protection_passed"] = ignored
    if manifest_path.exists():
        manifest = merge_manifest(load_json(manifest_path), fresh)
    else:
        manifest = fresh
    manifest["updated_at_sgt"] = now_sgt()
    write_json_atomic(manifest_path, manifest)
    inventory_path = ROOT / config["file_inventory"]
    write_inventory(inventory_path, manifest)
    write_status(ROOT / "reports/weather_bulk_ingestion_status.md", manifest)

    first = manifest["files"][0]
    print(f"Selected data location: {data_root}", flush=True)
    print(f"Available storage: {preflight['available_gib']:.2f} GiB", flush=True)
    print(f"Estimated required storage: {preflight['estimated_required_gib']:.2f} GiB", flush=True)
    print(f"Git ignore protection passed: {ignored}", flush=True)
    print(
        f"First file: {first['variable']} {first['year']} {first['dataset_id']} "
        f"({first['expected_size_bytes']} bytes)",
        flush=True,
    )
    print(f"Resume strategy: {manifest['resume_strategy']}", flush=True)
    if args.plan_only:
        print("Plan-only run complete; no bulk archive bytes downloaded.", flush=True)
        return 0

    selected = manifest["files"]
    if args.variable:
        selected = [row for row in selected if row["variable"] == args.variable]
    if args.year:
        selected = [row for row in selected if int(row["year"]) == args.year]
    if args.limit is not None:
        selected = selected[: args.limit]
    if not selected:
        raise ValueError("No files matched the requested variable/year selection")

    for row in selected:
        print(f"Processing {row['variable']} {row['year']} ({row['dataset_id']})", flush=True)
        try:
            download_one(row, config)
        except Exception:
            manifest["updated_at_sgt"] = now_sgt()
            manifest["raw_pm25_sha256_after"] = verify_pm25_controls(ROOT, source_config)
            write_json_atomic(manifest_path, manifest)
            write_inventory(inventory_path, manifest)
            write_status(ROOT / "reports/weather_bulk_ingestion_status.md", manifest)
            raise
        manifest["updated_at_sgt"] = now_sgt()
        manifest["raw_pm25_sha256_after"] = verify_pm25_controls(ROOT, source_config)
        write_json_atomic(manifest_path, manifest)
        write_inventory(inventory_path, manifest)
        write_status(ROOT / "reports/weather_bulk_ingestion_status.md", manifest)
        print(f"Validated SHA-256: {row['sha256']}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Historical five-region PM2.5 ingestion and validation."""

from __future__ import annotations

import csv
import hashlib
import json
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pandas as pd

REGIONS = ["north", "south", "east", "west", "central"]
EXPECTED_COLUMNS = ["1hr_pm25", *REGIONS]
SGT = ZoneInfo("Asia/Singapore")


@dataclass(frozen=True)
class SnapshotPaths:
    """Paths produced by a raw source snapshot download."""

    snapshot_id: str
    snapshot_dir: Path
    raw_csv_path: Path
    raw_pages_path: Path
    manifest_path: Path
    checksum_sha256: str
    retrieved_at_sgt: str


def now_sgt() -> datetime:
    """Return the current Singapore-local time."""
    return datetime.now(tz=SGT)


def sha256_file(path: Path) -> str:
    """Compute a SHA-256 checksum for a local file."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def print_expected_source_metadata(source_config: dict[str, Any]) -> str:
    """Build a human-readable metadata pre-download summary."""
    lines = [
        "Official historical PM2.5 source metadata before download:",
        f"- Dataset: {source_config['source_name']}",
        f"- Agency: {source_config['agency']}",
        f"- Dataset ID: {source_config['dataset_id']}",
        f"- Source URL: {source_config['official_source_url']}",
        f"- Expected format: {source_config['expected_format']}",
        f"- Expected size: {source_config['expected_size']}",
        f"- Expected rows: {source_config['expected_rows']}",
        f"- Expected coverage: {source_config['expected_temporal_coverage']}",
        f"- Expected schema: {', '.join(source_config['expected_schema'])}",
        f"- Unit: {source_config['unit']}",
        f"- Licence: {source_config['licence']}",
    ]
    return "\n".join(lines)


def download_historical_pm25_snapshot(
    source_config: dict[str, Any],
    raw_root: Path,
    page_size: int = 5000,
    retrieved_at: datetime | None = None,
) -> SnapshotPaths:
    """Download the official historical PM2.5 datastore into an immutable snapshot.

    The data.gov.sg page identifies this dataset as CSV. The datastore API returns
    records as paginated JSON; this function preserves each JSON response and writes
    the records to the configured CSV filename without mutating existing snapshots.
    """
    retrieved_at = retrieved_at or now_sgt()
    retrieved_at_sgt = retrieved_at.isoformat(timespec="seconds")
    snapshot_id = retrieved_at.strftime("%Y%m%dT%H%M%S%z")
    snapshot_dir = raw_root / snapshot_id
    if snapshot_dir.exists():
        raise FileExistsError(f"Raw snapshot already exists and will not be overwritten: {snapshot_dir}")
    snapshot_dir.mkdir(parents=True, exist_ok=False)

    raw_csv_path = snapshot_dir / source_config["expected_file_name"]
    raw_pages_path = snapshot_dir / "datastore_pages.jsonl"
    metadata_path = snapshot_dir / "datastore_metadata.json"
    manifest_path = snapshot_dir / "source_manifest.json"

    endpoint = source_config["datastore_api_url"]
    dataset_id = source_config["dataset_id"]
    field_order: list[str] | None = None
    total_records: int | None = None
    offset = 0
    rows_written = 0
    page_count = 0

    with raw_pages_path.open("w", encoding="utf-8") as pages_handle, raw_csv_path.open(
        "w", newline="", encoding="utf-8"
    ) as csv_handle:
        writer: csv.DictWriter[str] | None = None
        while True:
            query = urllib.parse.urlencode(
                {"resource_id": dataset_id, "limit": page_size, "offset": offset}
            )
            url = f"{endpoint}?{query}"
            with urllib.request.urlopen(url, timeout=90) as response:
                payload = json.loads(response.read().decode("utf-8"))
            pages_handle.write(json.dumps(payload, ensure_ascii=False, sort_keys=True))
            pages_handle.write("\n")
            page_count += 1

            if not payload.get("success", False):
                raise RuntimeError(f"data.gov.sg datastore API returned success=false at offset {offset}")
            result = payload.get("result", {})
            records = result.get("records", [])
            if total_records is None:
                total_records = int(result.get("total") or result.get("count") or len(records))
            if field_order is None:
                api_fields = [field.get("id") for field in result.get("fields", []) if field.get("id")]
                field_order = [field for field in api_fields if field != "_id"]
                if not field_order:
                    field_order = [field for field in EXPECTED_COLUMNS if records and field in records[0]]
                missing = [field for field in EXPECTED_COLUMNS if field not in field_order]
                if missing:
                    raise ValueError(f"Downloaded schema is missing expected fields: {missing}")
                writer = csv.DictWriter(csv_handle, fieldnames=field_order, extrasaction="ignore")
                writer.writeheader()
                metadata = {
                    "api_fields": api_fields,
                    "csv_field_order": field_order,
                    "first_page_url": url,
                    "reported_total_records": total_records,
                }
                metadata_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")

            if not records:
                break
            assert writer is not None
            for record in records:
                writer.writerow(record)
            rows_written += len(records)
            offset += len(records)
            if total_records is not None and offset >= total_records:
                break

    checksum = sha256_file(raw_csv_path)
    manifest = {
        "source_name": source_config["source_name"],
        "agency": source_config["agency"],
        "dataset_id": dataset_id,
        "official_source_url": source_config["official_source_url"],
        "datastore_api_url": endpoint,
        "retrieval_timestamp_sgt": retrieved_at_sgt,
        "snapshot_id": snapshot_id,
        "raw_csv_path": str(raw_csv_path),
        "raw_pages_path": str(raw_pages_path),
        "file_name": raw_csv_path.name,
        "file_checksum_sha256": checksum,
        "licence": source_config["licence"],
        "licence_url": source_config["licence_url"],
        "expected_temporal_coverage": source_config["expected_temporal_coverage"],
        "spatial_coverage": source_config["spatial_coverage"],
        "units": source_config["unit"],
        "schema": field_order or [],
        "reported_total_records": total_records,
        "rows_written": rows_written,
        "api_pages_downloaded": page_count,
        "immutability_note": "This timestamped raw snapshot directory is not overwritten by the ingestion code.",
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False, sort_keys=True), encoding="utf-8")

    return SnapshotPaths(
        snapshot_id=snapshot_id,
        snapshot_dir=snapshot_dir,
        raw_csv_path=raw_csv_path,
        raw_pages_path=raw_pages_path,
        manifest_path=manifest_path,
        checksum_sha256=checksum,
        retrieved_at_sgt=retrieved_at_sgt,
    )


def canonicalize_columns(columns: list[str]) -> list[str]:
    """Convert source columns to stable lower snake-case names."""
    return [column.strip().lower().replace(" ", "_") for column in columns]


def parse_pm25_csv(
    csv_path: Path,
    dataset_id: str,
    snapshot_id: str,
    retrieved_at_sgt: str,
) -> pd.DataFrame:
    """Parse the raw historical PM2.5 CSV into a typed wide hourly table."""
    if not csv_path.exists():
        raise FileNotFoundError(f"Raw PM2.5 CSV not found: {csv_path}")
    raw = pd.read_csv(csv_path, dtype=str)
    raw.columns = canonicalize_columns(list(raw.columns))
    missing = [column for column in EXPECTED_COLUMNS if column not in raw.columns]
    if missing:
        raise ValueError(f"Raw PM2.5 CSV missing expected columns: {missing}")

    parsed = raw[EXPECTED_COLUMNS].copy()
    parsed["timestamp_raw"] = parsed["1hr_pm25"]
    timestamps = pd.to_datetime(parsed["1hr_pm25"], dayfirst=True, errors="coerce")
    timestamp_notes = pd.Series("", index=parsed.index, dtype="string")
    if timestamps.isna().any():
        timestamps, timestamp_notes = infer_unparsed_hourly_timestamps(timestamps, timestamp_notes)
    if timestamps.isna().any():
        bad_examples = parsed.loc[timestamps.isna(), "1hr_pm25"].head(5).tolist()
        raise ValueError(f"Could not reliably parse timestamp values, examples: {bad_examples}")
    parsed.insert(0, "timestamp_sgt", timestamps.dt.tz_localize(SGT))
    parsed["timestamp_parse_note"] = timestamp_notes.fillna("")
    parsed = parsed.drop(columns=["1hr_pm25"])

    for region in REGIONS:
        parsed[region] = pd.to_numeric(parsed[region], errors="coerce")

    parsed["source_dataset_id"] = dataset_id
    parsed["source_snapshot_id"] = snapshot_id
    parsed["retrieved_at_sgt"] = retrieved_at_sgt
    parsed = parsed.sort_values("timestamp_sgt").reset_index(drop=True)
    return parsed


def build_auditable_hourly_pm25_table(parsed: pd.DataFrame) -> pd.DataFrame:
    """Create a unique hourly table without inventing values.

    Conflicting duplicate source timestamps are represented as a single hourly
    row with missing PM2.5 values and an `ambiguous_duplicate_timestamp` flag.
    Missing hourly timestamps are inserted with missing PM2.5 values and a
    `missing_source_timestamp` flag. No interpolation or averaging is applied.
    """
    if parsed.empty:
        raise ValueError("Cannot build an hourly PM2.5 table from an empty parsed dataframe")

    parsed = parsed.sort_values("timestamp_sgt").reset_index(drop=True)
    duplicate_mask = parsed["timestamp_sgt"].duplicated(keep=False)
    unique_rows = parsed.loc[~duplicate_mask].copy()
    unique_rows["source_record_count"] = 1
    unique_rows["quality_flag"] = "ok"
    corrected_mask = unique_rows["timestamp_parse_note"].fillna("") != ""
    unique_rows.loc[corrected_mask, "quality_flag"] = "timestamp_parse_corrected"

    duplicate_rows: list[dict[str, Any]] = []
    for timestamp, group in parsed.loc[duplicate_mask].groupby("timestamp_sgt", sort=True):
        row: dict[str, Any] = {
            "timestamp_sgt": timestamp,
            "timestamp_raw": " | ".join(group["timestamp_raw"].astype(str).tolist()),
            "timestamp_parse_note": "ambiguous_duplicate_timestamp",
            "source_dataset_id": group["source_dataset_id"].iloc[0],
            "source_snapshot_id": group["source_snapshot_id"].iloc[0],
            "retrieved_at_sgt": group["retrieved_at_sgt"].iloc[0],
            "source_record_count": int(len(group)),
            "quality_flag": "ambiguous_duplicate_timestamp",
        }
        for region in REGIONS:
            row[region] = pd.NA
        duplicate_rows.append(row)

    duplicate_frame = pd.DataFrame(duplicate_rows)
    combined = pd.concat([unique_rows, duplicate_frame], ignore_index=True, sort=False)
    combined = combined.sort_values("timestamp_sgt").reset_index(drop=True)

    full_index = pd.date_range(
        combined["timestamp_sgt"].iloc[0],
        combined["timestamp_sgt"].iloc[-1],
        freq="h",
        tz=combined["timestamp_sgt"].dt.tz,
    )
    hourly = combined.set_index("timestamp_sgt").reindex(full_index)
    hourly.index.name = "timestamp_sgt"

    inserted_mask = hourly["source_record_count"].isna()
    if inserted_mask.any():
        first = parsed.iloc[0]
        hourly.loc[inserted_mask, "timestamp_raw"] = ""
        hourly.loc[inserted_mask, "timestamp_parse_note"] = "missing_source_timestamp"
        hourly.loc[inserted_mask, "source_dataset_id"] = first["source_dataset_id"]
        hourly.loc[inserted_mask, "source_snapshot_id"] = first["source_snapshot_id"]
        hourly.loc[inserted_mask, "retrieved_at_sgt"] = first["retrieved_at_sgt"]
        hourly.loc[inserted_mask, "source_record_count"] = 0
        hourly.loc[inserted_mask, "quality_flag"] = "missing_source_timestamp"

    hourly["timestamp_parse_note"] = hourly["timestamp_parse_note"].fillna("")
    hourly["quality_flag"] = hourly["quality_flag"].fillna("ok")
    hourly["source_record_count"] = hourly["source_record_count"].astype(int)
    hourly = hourly.reset_index()
    for region in REGIONS:
        hourly[region] = pd.to_numeric(hourly[region], errors="coerce")
    return hourly


def infer_unparsed_hourly_timestamps(
    timestamps: pd.Series,
    timestamp_notes: pd.Series,
) -> tuple[pd.Series, pd.Series]:
    """Infer isolated unparseable timestamps only when neighboring rows prove the hour.

    This handles source-format irregularities such as a single malformed timestamp
    between two otherwise hourly records. It refuses to infer when the surrounding
    parsed rows do not form a two-hour gap.
    """
    corrected = timestamps.copy()
    notes = timestamp_notes.copy()
    missing_positions = list(corrected[corrected.isna()].index)
    for position in missing_positions:
        loc = corrected.index.get_loc(position)
        if isinstance(loc, slice) or isinstance(loc, list):
            continue
        if not isinstance(loc, int) or loc == 0 or loc >= len(corrected) - 1:
            continue
        previous_value = corrected.iloc[loc - 1]
        next_value = corrected.iloc[loc + 1]
        if pd.isna(previous_value) or pd.isna(next_value):
            continue
        expected_value = previous_value + pd.Timedelta(hours=1)
        if next_value - previous_value == pd.Timedelta(hours=2):
            corrected.iloc[loc] = expected_value
            notes.iloc[loc] = "inferred_from_neighboring_hourly_sequence"
    return corrected, notes


def validate_pm25_wide(wide: pd.DataFrame, source_config: dict[str, Any]) -> dict[str, Any]:
    """Validate timestamp, schema, regional values, missingness and gaps."""
    missing_columns = [column for column in ["timestamp_sgt", *REGIONS] if column not in wide.columns]
    if missing_columns:
        raise ValueError(f"Parsed PM2.5 table missing required columns: {missing_columns}")

    timestamp_series = wide["timestamp_sgt"]
    if not pd.api.types.is_datetime64_any_dtype(timestamp_series):
        raise TypeError("timestamp_sgt must be a pandas datetime column")
    timezone = str(timestamp_series.dt.tz)
    is_monotonic = bool(timestamp_series.is_monotonic_increasing)
    duplicate_timestamp_count = int(timestamp_series.duplicated().sum())
    duplicate_row_count = int(wide[["timestamp_sgt", *REGIONS]].duplicated().sum())
    timestamp_parse_correction_count = (
        int((wide["quality_flag"].fillna("") == "timestamp_parse_corrected").sum())
        if "quality_flag" in wide.columns
        else 0
    )
    quality_flag_counts = (
        {str(key): int(value) for key, value in wide["quality_flag"].value_counts(dropna=False).items()}
        if "quality_flag" in wide.columns
        else {}
    )
    diffs = timestamp_series.diff().dropna()
    non_hourly_interval_count = int((diffs != pd.Timedelta(hours=1)).sum())

    if len(timestamp_series) > 0:
        expected_range = pd.date_range(
            timestamp_series.iloc[0],
            timestamp_series.iloc[-1],
            freq="h",
            tz=timestamp_series.dt.tz,
        )
        missing_timestamps = expected_range.difference(pd.DatetimeIndex(timestamp_series))
    else:
        expected_range = pd.DatetimeIndex([])
        missing_timestamps = pd.DatetimeIndex([])

    missing_by_region = {region: int(wide[region].isna().sum()) for region in REGIONS}
    negative_by_region = {region: int((wide[region] < 0).sum()) for region in REGIONS}
    non_numeric_by_region = missing_by_region
    invalid_by_region = {
        region: int(missing_by_region[region] + negative_by_region[region]) for region in REGIONS
    }
    value_ranges = {
        region: {
            "min": None if wide[region].dropna().empty else float(wide[region].min()),
            "max": None if wide[region].dropna().empty else float(wide[region].max()),
        }
        for region in REGIONS
    }

    status = "pass"
    blocking_issues: list[str] = []
    if timezone != source_config["timezone"]:
        status = "fail"
        blocking_issues.append(f"Expected timezone {source_config['timezone']} but parsed {timezone}")
    if not is_monotonic:
        status = "fail"
        blocking_issues.append("Timestamps are not monotonically increasing after parsing")
    if duplicate_timestamp_count:
        status = "fail"
        blocking_issues.append(f"Found {duplicate_timestamp_count} duplicate timestamps")
    if any(negative_by_region.values()):
        status = "fail"
        blocking_issues.append("Found negative PM2.5 values")
    if any(missing_by_region.values()):
        if status == "pass":
            status = "warning"
        blocking_issues.append("Found missing or non-numeric PM2.5 values")
    if non_hourly_interval_count:
        status = "warning" if status == "pass" else status
        blocking_issues.append(f"Found {non_hourly_interval_count} non-hourly timestamp intervals")
    if timestamp_parse_correction_count:
        status = "warning" if status == "pass" else status
        blocking_issues.append(
            f"Inferred {timestamp_parse_correction_count} unparseable timestamp(s) from neighboring hourly rows"
        )
    if quality_flag_counts.get("ambiguous_duplicate_timestamp", 0):
        status = "warning" if status == "pass" else status
        blocking_issues.append(
            f"Represented {quality_flag_counts['ambiguous_duplicate_timestamp']} conflicting duplicate source timestamp(s) as missing values"
        )
    if quality_flag_counts.get("missing_source_timestamp", 0):
        status = "warning" if status == "pass" else status
        blocking_issues.append(
            f"Inserted {quality_flag_counts['missing_source_timestamp']} missing source timestamp row(s) with missing values"
        )

    correction_examples: list[dict[str, str]] = []
    if timestamp_parse_correction_count:
        corrected_rows = wide[wide["quality_flag"].fillna("") == "timestamp_parse_corrected"]
        for _, row in corrected_rows.head(10).iterrows():
            correction_examples.append(
                {
                    "timestamp_raw": str(row.get("timestamp_raw", "")),
                    "timestamp_sgt": row["timestamp_sgt"].isoformat(),
                    "timestamp_parse_note": str(row.get("timestamp_parse_note", "")),
                }
            )

    report = {
        "status": status,
        "blocking_or_warning_issues": blocking_issues,
        "source_name": source_config["source_name"],
        "dataset_id": source_config["dataset_id"],
        "official_source_url": source_config["official_source_url"],
        "licence": source_config["licence"],
        "unit": source_config["unit"],
        "timezone": timezone,
        "row_count": int(len(wide)),
        "temporal_coverage": {
            "start": None if wide.empty else timestamp_series.iloc[0].isoformat(),
            "end": None if wide.empty else timestamp_series.iloc[-1].isoformat(),
            "expected_rows_for_complete_hourly_range": int(len(expected_range)),
        },
        "spatial_coverage": REGIONS,
        "schema": list(wide.columns),
        "timestamp_validation": {
            "monotonic_increasing": is_monotonic,
            "duplicate_timestamp_count": duplicate_timestamp_count,
            "duplicate_row_count": duplicate_row_count,
            "non_hourly_interval_count": non_hourly_interval_count,
            "unexpected_gap_count": int(len(missing_timestamps)),
            "first_missing_timestamps": [item.isoformat() for item in missing_timestamps[:10]],
            "timestamp_parse_correction_count": timestamp_parse_correction_count,
            "timestamp_parse_correction_examples": correction_examples,
        },
        "quality_flag_counts": quality_flag_counts,
        "missing_values_by_region": missing_by_region,
        "non_numeric_values_by_region": non_numeric_by_region,
        "negative_values_by_region": negative_by_region,
        "invalid_values_by_region": invalid_by_region,
        "value_ranges_by_region": value_ranges,
    }
    return report


def _write_csv_if_changed(frame: pd.DataFrame, output_path: Path) -> None:
    """Write through a sibling temporary file and preserve an identical target."""
    temporary_path = output_path.with_name(f".{output_path.name}.tmp")
    if temporary_path.exists():
        raise FileExistsError(
            f"Refusing to overwrite an existing temporary CSV: {temporary_path}"
        )
    try:
        frame.to_csv(temporary_path, index=False)
        if output_path.exists() and sha256_file(temporary_path) == sha256_file(output_path):
            return
        temporary_path.replace(output_path)
    finally:
        temporary_path.unlink(missing_ok=True)


def write_processed_tables(
    wide: pd.DataFrame,
    processed_root: Path,
) -> tuple[Path, Path]:
    """Write auditable wide and long regional-hourly PM2.5 tables."""
    processed_root.mkdir(parents=True, exist_ok=True)
    wide_path = processed_root / "pm25_regional_hourly_wide.csv"
    long_path = processed_root / "pm25_regional_hourly_long.csv"

    wide_out = wide.copy()
    wide_out["timestamp_sgt"] = wide_out["timestamp_sgt"].dt.strftime("%Y-%m-%dT%H:%M:%S%z")
    _write_csv_if_changed(wide_out, wide_path)

    long = wide.melt(
        id_vars=[
            "timestamp_sgt",
            "timestamp_raw",
            "timestamp_parse_note",
            "quality_flag",
            "source_record_count",
            "source_dataset_id",
            "source_snapshot_id",
            "retrieved_at_sgt",
        ],
        value_vars=REGIONS,
        var_name="region",
        value_name="pm25_ugm3",
    )
    long = long.rename(columns={"timestamp_sgt": "source_time_sgt"})
    long["source_time_sgt"] = long["source_time_sgt"].dt.strftime("%Y-%m-%dT%H:%M:%S%z")
    long = long.sort_values(["source_time_sgt", "region"]).reset_index(drop=True)
    _write_csv_if_changed(long, long_path)
    return wide_path, long_path


def load_processed_wide(path: Path) -> pd.DataFrame:
    """Load the processed wide PM2.5 table with Singapore-local timestamps."""
    dtype_map = {
        "timestamp_raw": "string",
        "timestamp_parse_note": "string",
        "quality_flag": "string",
        "source_dataset_id": "string",
        "source_snapshot_id": "string",
        "retrieved_at_sgt": "string",
    }
    wide = pd.read_csv(path, dtype=dtype_map, low_memory=False)
    wide["timestamp_sgt"] = pd.to_datetime(wide["timestamp_sgt"], utc=True).dt.tz_convert(SGT)
    for region in REGIONS:
        wide[region] = pd.to_numeric(wide[region], errors="coerce")
    return wide.sort_values("timestamp_sgt").reset_index(drop=True)

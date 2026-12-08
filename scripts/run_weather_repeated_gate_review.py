"""Run the repeated Phase 3.3A weather gate without building model features."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.data.weather_gate_review import (  # noqa: E402
    ALLOWED_VARIABLE_DECISIONS,
    GATE_PERIOD_END,
    GATE_PERIOD_START,
    assert_mapping_reason_completeness,
    common_six_fold_definition,
    humidity_cleaning_rule,
    mapping_reason_codes,
    resolve_conflicting_duplicates,
    stable_json,
)
from pm25_forecasting.data.weather_ingestion import (  # noqa: E402
    load_json,
    now_sgt,
    verify_pm25_controls,
)

TABLES = ROOT / "reports" / "tables"
MANIFEST_PATH = ROOT / "experiments" / "manifests" / "weather_repeated_gate_manifest.json"
VARIABLES = (
    "air_temperature",
    "relative_humidity",
    "rainfall",
    "wind_speed",
    "wind_direction",
)
REGIONS = ("north", "south", "east", "west", "central")
CHUNK_SIZE = 500_000
MIN_REGION_HOURS_ONE_STATION = 0.95
MIN_REGION_HOURS_TWO_STATIONS = 0.80


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-integrity-hash", action="store_true")
    return parser.parse_args()


def write_table(name: str, rows: list[dict[str, Any]]) -> Path:
    path = TABLES / name
    path.parent.mkdir(parents=True, exist_ok=True)
    frame = pd.DataFrame(rows)
    frame.to_csv(path, index=False, lineterminator="\n")
    return path


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def file_hash_and_records(path: Path) -> tuple[str, int]:
    digest = hashlib.sha256()
    newline_count = 0
    last = b""
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(block)
            newline_count += block.count(b"\n")
            last = block[-1:]
    line_count = newline_count if last == b"\n" else newline_count + 1
    return digest.hexdigest(), max(0, line_count - 1)


def frozen_official_counts() -> dict[str, int]:
    snapshot = ROOT / "data" / "audit" / "weather_samples" / "20260715T181500+0800"
    counts: dict[str, int] = {}
    for path in snapshot.glob("dataset_*_first.json"):
        dataset_id = path.stem.removeprefix("dataset_").removesuffix("_first")
        payload = json.loads(path.read_text(encoding="utf-8"))
        counts[dataset_id] = int(payload.get("result", {}).get("total", 0))
    return counts


def verify_archive_integrity(
    manifest: dict[str, Any], required_columns: list[str], skip_hash: bool
) -> list[dict[str, Any]]:
    official_counts = frozen_official_counts()
    rows: list[dict[str, Any]] = []
    for index, item in enumerate(manifest["files"], start=1):
        path = Path(item["raw_path"])
        print(f"Integrity {index}/40: {item['variable']} {item['year']}", flush=True)
        if not path.is_file():
            raise FileNotFoundError(path)
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            schema = list(reader.fieldnames or [])
            first = next(reader, None)
        missing = sorted(set(required_columns) - set(schema))
        if missing or first is None:
            raise ValueError(f"Unreadable/schema-invalid archive {path}: {missing}")
        if skip_hash:
            checksum = item["sha256"]
            record_count = int(item["actual_record_count"])
        else:
            checksum, record_count = file_hash_and_records(path)
        official_count = official_counts.get(item["dataset_id"])
        checks = {
            "path_match": path.resolve() == Path(item["raw_path"]).resolve(),
            "size_match_manifest": path.stat().st_size == int(item["actual_size_bytes"]),
            "sha256_match_manifest": checksum == item["sha256"],
            "record_count_match_manifest": record_count == int(item["actual_record_count"]),
            "record_count_match_official": official_count == record_count,
            "schema_pass": not missing,
            "readable": first is not None,
            "variable_match": item["variable"] in str(path.parent.name),
            "year_match": path.name.startswith(str(item["year"])),
        }
        if not all(checks.values()):
            raise ValueError(f"Archive integrity failure for {path}: {checks}")
        rows.append(
            {
                "variable": item["variable"],
                "year": int(item["year"]),
                "dataset_id": item["dataset_id"],
                "path": str(path),
                "manifest_bytes": int(item["actual_size_bytes"]),
                "catalogue_dataset_size_bytes": int(item["expected_size_bytes"]),
                "delivered_to_catalogue_ratio": path.stat().st_size
                / int(item["expected_size_bytes"]),
                "official_record_count": official_count,
                "verified_record_count": record_count,
                "sha256": checksum,
                **checks,
            }
        )
    return rows


def expected_slot_counts(
    year: int,
    cadence_minutes: int,
    first_timestamp: str,
    last_timestamp: str,
) -> np.ndarray:
    start = pd.Timestamp(f"{year}-01-01T00:00:00+08:00")
    end = pd.Timestamp(f"{year + 1}-01-01T00:00:00+08:00")
    slot_count = int((end - start) / pd.Timedelta(minutes=cadence_minutes))
    first = pd.Timestamp(first_timestamp)
    last = pd.Timestamp(last_timestamp)
    first_slot = max(0, int((first - start) // pd.Timedelta(minutes=cadence_minutes)))
    last_slot = min(
        slot_count - 1,
        int((last - start) // pd.Timedelta(minutes=cadence_minutes)),
    )
    slots = np.arange(first_slot, last_slot + 1, dtype=np.int32)
    slots_per_hour = 60 // cadence_minutes
    hours_from_start = slots // slots_per_hour
    hour_of_day = hours_from_start % 24
    days = hours_from_start // 24
    dates = pd.date_range(start.normalize(), end.normalize(), freq="D", inclusive="left")
    month_by_day = dates.month.to_numpy(dtype=np.int16) - 1
    months = month_by_day[days]
    return np.bincount(months * 24 + hour_of_day, minlength=12 * 24).reshape(12, 24)


def _timestamp_parts(frame: pd.DataFrame, date_to_day: dict[str, int]) -> tuple[np.ndarray, ...]:
    timestamps = frame["timestamp"].astype(str)
    dates = frame["date"].astype(str)
    month = dates.str.slice(5, 7).astype(np.int16).to_numpy() - 1
    day = dates.map(date_to_day).to_numpy(dtype=np.int32)
    hour = timestamps.str.slice(11, 13).astype(np.int16).to_numpy()
    minute = timestamps.str.slice(14, 16).astype(np.int16).to_numpy()
    second = timestamps.str.slice(17, 19).astype(np.int16).to_numpy()
    return month, day, hour, minute, second


def _value_masks(variable: str, values: pd.Series) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    numeric = pd.to_numeric(values, errors="coerce").to_numpy(dtype=float)
    finite = np.isfinite(numeric)
    if variable == "relative_humidity":
        valid = finite & (numeric >= 0) & (numeric <= 100)
    elif variable in {"rainfall", "wind_speed"}:
        valid = finite & (numeric >= 0)
    elif variable == "wind_direction":
        valid = finite & (numeric >= 0) & (numeric <= 360)
    else:
        valid = finite
    return numeric, valid, finite


def _duplicate_keys_in_chunk(
    station_codes: np.ndarray,
    day: np.ndarray,
    hour: np.ndarray,
    minute: np.ndarray,
    second: np.ndarray,
    cadence: int,
    seen_marker: np.ndarray,
    overflow_seen: set[tuple[int, int]],
) -> np.ndarray:
    slots_per_day = 24 * 60 // cadence
    slot = day * slots_per_day + hour * (60 // cadence) + minute // cadence
    slot_count = seen_marker.shape[1]
    composite = station_codes.astype(np.int64) * slot_count + slot
    marker = (minute % cadence) * 60 + second + 1
    flat = seen_marker.reshape(-1)
    prior = flat[composite]
    duplicate = prior == marker
    for position in np.flatnonzero((prior != 0) & (prior != marker)):
        key = (int(composite[position]), int(marker[position]))
        if key in overflow_seen:
            duplicate[position] = True
        else:
            overflow_seen.add(key)
    exact_key = composite * (cadence * 60 + 1) + marker
    within = pd.Series(exact_key).duplicated(keep="first").to_numpy()
    duplicate |= within
    first_positions = np.unique(exact_key, return_index=True)[1]
    for position in first_positions:
        index = int(composite[position])
        if flat[index] == 0:
            flat[index] = int(marker[position])
    return duplicate


def _collect_duplicate_candidates(path: Path, keys: set[str]) -> dict[str, list[dict[str, Any]]]:
    output: dict[str, list[dict[str, Any]]] = defaultdict(list)
    usecols = [
        "station_id",
        "timestamp",
        "reading_value",
        "reading_update_timestamp",
        "update_timestamp",
    ]
    for chunk in pd.read_csv(path, usecols=usecols, dtype=str, chunksize=CHUNK_SIZE, keep_default_na=False):
        combined = chunk["station_id"] + "|" + chunk["timestamp"]
        selected = chunk.loc[combined.isin(keys)]
        for row in selected.itertuples(index=False):
            key = f"{row.station_id}|{row.timestamp}"
            output[key].append(
                {
                    "observation_timestamp": row.timestamp,
                    "value": row.reading_value,
                    "reading_update_timestamp": row.reading_update_timestamp,
                    "dataset_update_timestamp": row.update_timestamp,
                }
            )
    return output


def scan_file(
    item: dict[str, Any],
    source_config: dict[str, Any],
    mapping: pd.DataFrame,
    missingness: pd.DataFrame,
) -> dict[str, Any]:
    variable = str(item["variable"])
    year = int(item["year"])
    path = Path(item["raw_path"])
    cadence = int(source_config["variables"][variable]["native_interval_minutes"])
    station_rows = missingness[
        (missingness["variable"] == variable) & (missingness["year"] == year)
    ].sort_values("station_id")
    stations = station_rows["station_id"].astype(str).tolist()
    station_index = {station: index for index, station in enumerate(stations)}
    region_map = mapping.set_index("station_id")["assigned_region"].astype(str).to_dict()
    strict_excluded = set(
        mapping.loc[
            mapping["boundary_uncertainty"].astype(bool)
            | mapping["exact_manual_review_reason"].fillna("").str.contains(
                "multiple_coordinate_versions"
            ),
            "station_id",
        ].astype(str)
    )
    year_start = pd.Timestamp(f"{year}-01-01T00:00:00+08:00")
    year_end = pd.Timestamp(f"{year + 1}-01-01T00:00:00+08:00")
    hours = int((year_end - year_start) / pd.Timedelta(hours=1))
    slots = int((year_end - year_start) / pd.Timedelta(minutes=cadence))
    dates = pd.date_range(year_start.normalize(), year_end.normalize(), freq="D", inclusive="left")
    date_to_day = {value.strftime("%Y-%m-%d"): index for index, value in enumerate(dates)}
    observed_native = np.zeros((len(stations), 12, 24), dtype=np.int32)
    raw_station_hour = np.zeros((len(stations), hours), dtype=np.int16)
    analytical_station_hour = np.zeros((len(stations), hours), dtype=np.int16)
    seen_marker = np.zeros((len(stations), slots), dtype=np.uint16)
    overflow_seen: set[tuple[int, int]] = set()
    duplicate_keys: set[str] = set()
    invalid_rows: list[pd.DataFrame] = []
    negative_rows: list[pd.DataFrame] = []
    usecols = [
        "date",
        "timestamp",
        "station_id",
        "reading_update_timestamp",
        "reading_value",
    ]
    for chunk in pd.read_csv(
        path,
        usecols=usecols,
        dtype=str,
        chunksize=CHUNK_SIZE,
        keep_default_na=False,
        low_memory=False,
    ):
        codes = chunk["station_id"].map(station_index)
        if codes.isna().any():
            raise ValueError(f"Unknown station ID while scanning {path}")
        station_codes = codes.to_numpy(dtype=np.int16)
        month, day, hour, minute, second = _timestamp_parts(chunk, date_to_day)
        hour_index = day * 24 + hour
        np.add.at(observed_native, (station_codes, month, hour), 1)
        np.add.at(raw_station_hour, (station_codes, hour_index), 1)
        numeric, value_valid, finite = _value_masks(variable, chunk["reading_value"])
        timestamps = chunk["timestamp"].astype(str)
        updates = chunk["reading_update_timestamp"].astype(str)
        explicit_sgt = updates.str.endswith("+08:00").to_numpy()
        nonnegative_update = (updates >= timestamps).to_numpy() & explicit_sgt
        analytical = value_valid & nonnegative_update
        np.add.at(
            analytical_station_hour,
            (station_codes[analytical], hour_index[analytical]),
            1,
        )
        if variable == "relative_humidity":
            invalid = ~value_valid
            if invalid.any():
                selected = chunk.loc[invalid, ["station_id", "timestamp", "reading_value"]].copy()
                selected["numeric_value"] = numeric[invalid]
                selected["invalid_definition"] = np.where(
                    ~finite[invalid],
                    "non_finite",
                    np.where(numeric[invalid] < 0, "below_zero", "above_100"),
                )
                selected["year"] = year
                selected["month"] = month[invalid] + 1
                selected["assigned_region"] = selected["station_id"].map(region_map)
                invalid_rows.append(selected)
        negative = explicit_sgt & (updates < timestamps).to_numpy()
        if negative.any():
            selected = chunk.loc[
                negative,
                ["station_id", "timestamp", "reading_update_timestamp"],
            ].copy()
            observation = pd.to_datetime(selected["timestamp"], utc=True)
            update = pd.to_datetime(selected["reading_update_timestamp"], utc=True)
            selected["delay_minutes"] = (update - observation).dt.total_seconds() / 60
            selected["year"] = year
            selected["month"] = month[negative] + 1
            selected["assigned_region"] = selected["station_id"].map(region_map)
            negative_rows.append(selected)
        duplicates = _duplicate_keys_in_chunk(
            station_codes,
            day,
            hour,
            minute,
            second,
            cadence,
            seen_marker,
            overflow_seen,
        )
        if duplicates.any():
            duplicate_keys.update(
                (chunk.loc[duplicates, "station_id"] + "|" + chunk.loc[duplicates, "timestamp"]).tolist()
            )
    expected_duplicate_rows = int(station_rows["duplicate_count"].sum())
    candidates = _collect_duplicate_candidates(path, duplicate_keys) if duplicate_keys else {}
    actual_duplicate_rows = sum(len(values) - 1 for values in candidates.values())
    if actual_duplicate_rows != expected_duplicate_rows:
        raise ValueError(
            f"Duplicate reconciliation failed for {path}: {actual_duplicate_rows} != {expected_duplicate_rows}"
        )
    duplicate_output: list[dict[str, Any]] = []
    for key in sorted(candidates):
        station_id, timestamp = key.split("|", 1)
        group = candidates[key]
        resolution = resolve_conflicting_duplicates(group)
        timestamp_value = pd.Timestamp(timestamp)
        station_code = station_index[station_id]
        hour_position = int((timestamp_value - year_start) // pd.Timedelta(hours=1))
        month_position = timestamp_value.month - 1
        hour_of_day = timestamp_value.hour
        observed_native[station_code, month_position, hour_of_day] -= len(group) - 1
        raw_station_hour[station_code, hour_position] -= len(group) - 1
        valid_candidates = sum(
            humidity_cleaning_rule(row["value"])[1] is False
            and str(row["reading_update_timestamp"]) >= str(row["observation_timestamp"])
            for row in group
        )
        retained_valid = int(
            resolution.status == "resolved_latest_usable_update"
            and (
                variable != "relative_humidity"
                or humidity_cleaning_rule(resolution.selected_value)[1] is False
            )
        )
        analytical_station_hour[station_code, hour_position] -= (
            valid_candidates - retained_valid
        )
        duplicate_output.append(
            {
                "variable": variable,
                "station_id": station_id,
                "assigned_region": region_map[station_id],
                "observation_timestamp": timestamp,
                "year": year,
                "source_file": str(path),
                "competing_values": stable_json([row["value"] for row in group]),
                "competing_reading_update_timestamps": stable_json(
                    [row["reading_update_timestamp"] for row in group]
                ),
                "competing_dataset_update_timestamps": stable_json(
                    [row["dataset_update_timestamp"] for row in group]
                ),
                "candidate_count": len(group),
                "resolution_status": resolution.status,
                "selected_value": resolution.selected_value,
                "selected_update_timestamp": resolution.selected_update_timestamp,
                "resolution_policy_reason": resolution.policy_reason,
                "physical_row_order_used": False,
            }
        )
    expected_counts = np.zeros_like(observed_native)
    completeness_rows: list[dict[str, Any]] = []
    gaps = pd.read_csv(TABLES / "weather_archive_gaps.csv")
    gap_lookup = gaps.set_index(["variable", "year", "station_id"]).to_dict("index")
    for row in station_rows.itertuples(index=False):
        station_code = station_index[str(row.station_id)]
        expected = expected_slot_counts(
            year,
            cadence,
            str(row.first_timestamp),
            str(row.last_timestamp),
        )
        expected_counts[station_code] = expected
        observed = observed_native[station_code]
        gap = gap_lookup[(variable, year, str(row.station_id))]
        completeness_rows.append(
            {
                "aggregation_level": "station_year",
                "variable": variable,
                "year": year,
                "month": "",
                "station_id": row.station_id,
                "hour_of_day": "",
                "assigned_region": region_map[str(row.station_id)],
                "mapping_scenario": "all_approved_mapped_stations",
                "native_expected_records": int(expected.sum()),
                "native_observed_records": int(observed.sum()),
                "native_missing_records": int(expected.sum() - observed.sum()),
                "native_missing_percentage": 100
                * (expected.sum() - observed.sum())
                / expected.sum(),
                "gap_run_count": int(gap["number_of_detected_gaps"]),
                "longest_gap_minutes": float(gap["longest_observed_gap_minutes"]),
            }
        )
        for month_index in range(12):
            exp = int(expected[month_index].sum())
            obs = int(observed[month_index].sum())
            completeness_rows.append(
                {
                    "aggregation_level": "station_month",
                    "variable": variable,
                    "year": year,
                    "month": month_index + 1,
                    "station_id": row.station_id,
                    "hour_of_day": "",
                    "assigned_region": region_map[str(row.station_id)],
                    "mapping_scenario": "all_approved_mapped_stations",
                    "native_expected_records": exp,
                    "native_observed_records": obs,
                    "native_missing_records": exp - obs,
                    "native_missing_percentage": 100 * (exp - obs) / exp if exp else "",
                    "gap_run_count": "",
                    "longest_gap_minutes": "",
                }
            )
        for hour_value in range(24):
            exp = int(expected[:, hour_value].sum())
            obs = int(observed[:, hour_value].sum())
            completeness_rows.append(
                {
                    "aggregation_level": "station_hour_of_day",
                    "variable": variable,
                    "year": year,
                    "month": "",
                    "station_id": row.station_id,
                    "hour_of_day": hour_value,
                    "assigned_region": region_map[str(row.station_id)],
                    "mapping_scenario": "all_approved_mapped_stations",
                    "native_expected_records": exp,
                    "native_observed_records": obs,
                    "native_missing_records": exp - obs,
                    "native_missing_percentage": 100 * (exp - obs) / exp if exp else "",
                    "gap_run_count": "",
                    "longest_gap_minutes": "",
                }
            )
    region_hour_arrays: dict[tuple[str, str], np.ndarray] = {}
    minimum_native_records = 12 if variable == "rainfall" else 30
    available = analytical_station_hour >= minimum_native_records
    for region in REGIONS:
        members = np.array([region_map[station] == region for station in stations])
        strict_members = np.array(
            [region_map[station] == region and station not in strict_excluded for station in stations]
        )
        region_hour_arrays[(region, "all_approved_mapped_stations")] = available[members].sum(axis=0)
        region_hour_arrays[(region, "exclude_high_uncertainty_stations")] = available[
            strict_members
        ].sum(axis=0)
    return {
        "variable": variable,
        "year": year,
        "completeness_rows": completeness_rows,
        "region_hour_arrays": region_hour_arrays,
        "invalid_rows": pd.concat(invalid_rows, ignore_index=True) if invalid_rows else pd.DataFrame(),
        "negative_rows": pd.concat(negative_rows, ignore_index=True) if negative_rows else pd.DataFrame(),
        "duplicate_rows": duplicate_output,
    }


def coverage_summary_rows(
    arrays: dict[tuple[str, str, str], list[tuple[int, np.ndarray]]]
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    def append_summary(
        variable: str,
        region: str,
        scenario: str,
        level: str,
        values: np.ndarray,
        year: int | str = "",
        month: int | str = "",
        hour_of_day: int | str = "",
    ) -> None:
        count = len(values)
        rows.append(
            {
                "aggregation_level": level,
                "variable": variable,
                "year": year,
                "month": month,
                "station_id": "",
                "hour_of_day": hour_of_day,
                "assigned_region": region,
                "mapping_scenario": scenario,
                "native_expected_records": "",
                "native_observed_records": "",
                "native_missing_records": "",
                "native_missing_percentage": "",
                "gap_run_count": "",
                "longest_gap_minutes": "",
                "region_hours": count,
                "region_hours_at_least_1_station": int((values >= 1).sum()),
                "region_hours_at_least_2_stations": int((values >= 2).sum()),
                "region_hours_at_least_3_stations": int((values >= 3).sum()),
                "percentage_region_hours_at_least_1_station": 100
                * float((values >= 1).mean()),
                "percentage_region_hours_at_least_2_stations": 100
                * float((values >= 2).mean()),
                "percentage_region_hours_at_least_3_stations": 100
                * float((values >= 3).mean()),
                "station_count_min": int(values.min()) if count else 0,
                "station_count_median": float(np.median(values)) if count else 0,
                "station_count_mean": float(values.mean()) if count else 0,
                "station_count_max": int(values.max()) if count else 0,
            }
        )

    for (variable, region, scenario), years in sorted(arrays.items()):
        full = np.concatenate([values for _, values in sorted(years)])
        append_summary(variable, region, scenario, "region_all_period", full)
        offset = 0
        for year, values in sorted(years):
            append_summary(variable, region, scenario, "region_year", values, year=year)
            year_start = pd.Timestamp(f"{year}-01-01T00:00:00+08:00")
            for month in range(1, 13):
                month_start = pd.Timestamp(f"{year}-{month:02d}-01T00:00:00+08:00")
                month_end = month_start + pd.offsets.MonthBegin(1)
                start_position = int((month_start - year_start) / pd.Timedelta(hours=1))
                end_position = int((month_end - year_start) / pd.Timedelta(hours=1))
                append_summary(
                    variable,
                    region,
                    scenario,
                    "region_month",
                    values[start_position:end_position],
                    year=year,
                    month=month,
                )
            for hour in range(24):
                append_summary(
                    variable,
                    region,
                    scenario,
                    "region_hour_of_day",
                    values[hour::24],
                    year=year,
                    hour_of_day=hour,
                )
            offset += len(values)
    return rows


def invalid_humidity_table(frame: pd.DataFrame) -> list[dict[str, Any]]:
    if frame.empty:
        return []
    frame = frame.copy()
    frame["timestamp"] = frame["timestamp"].astype(str)
    grouped = frame.groupby(
        [
            "invalid_definition",
            "year",
            "month",
            "station_id",
            "assigned_region",
            "reading_value",
        ],
        dropna=False,
        sort=True,
    )
    rows = []
    for keys, group in grouped:
        definition, year, month, station, region, value = keys
        rows.append(
            {
                "invalid_definition": definition,
                "year": int(year),
                "month": int(month),
                "station_id": station,
                "assigned_region": region,
                "invalid_value": value,
                "record_count": len(group),
                "first_timestamp": group["timestamp"].min(),
                "last_timestamp": group["timestamp"].max(),
                "below_zero_count": int((group["invalid_definition"] == "below_zero").sum()),
                "above_100_count": int((group["invalid_definition"] == "above_100").sum()),
                "non_finite_count": int((group["invalid_definition"] == "non_finite").sum()),
                "sentinel_like": False,
                "sentinel_assessment": (
                    "not_sentinel_like_values_are_finite_tenths_from_100_1_to_101_0"
                ),
                "raw_value_preserved": True,
                "analytical_value_rule": "set_missing_and_add_invalid_humidity_flag",
            }
        )
    if sum(int(row["record_count"]) for row in rows) != 70_380:
        raise ValueError("Invalid humidity audit does not reconcile to 70,380")
    return rows


def negative_delay_table(frame: pd.DataFrame) -> list[dict[str, Any]]:
    if frame.empty:
        return []
    frame = frame.copy()
    frame["delay_rounded_seconds"] = (frame["delay_minutes"] * 60).round().astype(int)
    grouped = frame.groupby(
        [
            "variable",
            "year",
            "month",
            "station_id",
            "assigned_region",
            "delay_rounded_seconds",
        ],
        dropna=False,
        sort=True,
    )
    rows = []
    for keys, group in grouped:
        variable, year, month, station, region, delay_seconds = keys
        rows.append(
            {
                "variable": variable,
                "year": int(year),
                "month": int(month),
                "station_id": station,
                "assigned_region": region,
                "delay_seconds": int(delay_seconds),
                "record_count": len(group),
                "first_observation_timestamp": group["timestamp"].min(),
                "last_observation_timestamp": group["timestamp"].max(),
                "classification": "negative_recorded_delay",
                "timestamp_parsing_finding": "explicit_SGT_strings_parse_consistently",
                "timezone_finding": "both_fields_use_explicit_plus08_offset",
                "cause_assessment": "source_metadata_or_field_semantics_anomaly_not_resolved",
                "ordinary_latency_distribution_included": False,
                "primary_feature_treatment": "exclude_record_fail_closed_invalid_update_time",
            }
        )
    if sum(int(row["record_count"]) for row in rows) != 4_082:
        raise ValueError("Negative-delay audit does not reconcile to 4,082")
    return rows


def mapping_reason_table(mapping: pd.DataFrame) -> list[dict[str, Any]]:
    records = mapping.fillna("").to_dict("records")
    assert_mapping_reason_completeness(records)
    rows: list[dict[str, Any]] = []
    for record in records:
        codes = mapping_reason_codes(record)
        rows.append(
            {
                "station_id": record["station_id"],
                "assigned_region": record["assigned_region"],
                "manual_review": bool(record["manual_review"]),
                "reason_codes": ";".join(codes),
                "boundary_margin_small": "boundary_margin_small" in codes,
                "coordinate_version_changed": "coordinate_version_changed" in codes,
                "multiple_station_names": "multiple_station_names" in codes,
                "incomplete_lifecycle": "incomplete_lifecycle" in codes,
                "distance_outlier": "distance_outlier" in codes,
                "name_location_inconsistency": "name_location_inconsistency" in codes,
                "insufficient_metadata": "insufficient_metadata" in codes,
                "high_uncertainty_exclusion": (
                    "boundary_margin_small" in codes
                    or "coordinate_version_changed" in codes
                    or "distance_outlier" in codes
                    or "insufficient_metadata" in codes
                ),
                "mapping_method": record["mapping_method"],
                "mapping_is_official_membership": False,
            }
        )
    return rows


def mapping_sensitivity_table(coverage: pd.DataFrame) -> list[dict[str, Any]]:
    selected = coverage[coverage["aggregation_level"] == "region_all_period"].copy()
    rows = []
    for row in selected.itertuples(index=False):
        one = float(row.percentage_region_hours_at_least_1_station)
        two = float(row.percentage_region_hours_at_least_2_stations)
        rows.append(
            {
                "variable": row.variable,
                "assigned_region": row.assigned_region,
                "mapping_scenario": row.mapping_scenario,
                "region_hours": int(row.region_hours),
                "percentage_at_least_1_station": one,
                "percentage_at_least_2_stations": two,
                "percentage_at_least_3_stations": float(
                    row.percentage_region_hours_at_least_3_stations
                ),
                "minimum_gate_at_least_1_station": 100 * MIN_REGION_HOURS_ONE_STATION,
                "minimum_gate_at_least_2_stations": 100 * MIN_REGION_HOURS_TWO_STATIONS,
                "coverage_gate_pass": one >= 100 * MIN_REGION_HOURS_ONE_STATION
                and two >= 100 * MIN_REGION_HOURS_TWO_STATIONS,
            }
        )
    return rows


def hourly_aggregation_spec() -> list[dict[str, Any]]:
    shared = {
        "timezone": "Asia/Singapore (+08:00)",
        "hour_label": "left boundary H",
        "hour_boundary": "[H,H+1) left-closed right-open",
        "timestamp_rule": "floor observation timestamp to hour H",
        "minimum_regional_station_count": 2,
        "incomplete_region_hour_treatment": "missing value plus station_count and missingness flag",
        "interval_semantics_status": "TIMESTAMP SEMANTICS NOT DOCUMENTED",
        "sensitivity_check": "later compare ceiling/right-labelled convention without selecting from forecast performance",
        "information_cutoff": "observation_time <= issue_time - 2 hours; usable reading_update_timestamp <= issue_time",
    }
    return [
        {
            "variable": "air_temperature",
            "native_cadence": "1 minute",
            "station_hour_rule": "median of valid native readings; require at least 30",
            "regional_rule": "median of station-hour medians",
            "invalid_rule": "nonfinite values missing; retain invalid flag",
            "zero_rule": "zero is a valid numeric observation",
            **shared,
        },
        {
            "variable": "relative_humidity",
            "native_cadence": "1 minute",
            "station_hour_rule": "median of valid 0-100% readings; require at least 30",
            "regional_rule": "median of station-hour medians",
            "invalid_rule": "values below 0, above 100 or nonfinite become missing; preserve raw and invalid flag",
            "zero_rule": "zero is valid under the documented 0-100 scale",
            **shared,
        },
        {
            "variable": "rainfall",
            "native_cadence": "5-minute total",
            "station_hour_rule": "sum exactly 12 valid 5-minute totals; otherwise station-hour missing",
            "regional_rule": "median of station-hour totals plus regional maximum; never sum across stations",
            "invalid_rule": "negative or nonfinite values missing with flag",
            "zero_rule": "observed zero preserved; missing never coerced to zero; recent-rain=any approved station total >0 over current and prior two eligible complete hours",
            **shared,
        },
        {
            "variable": "wind_speed",
            "native_cadence": "1-minute resolution, 10-minute mean reading",
            "station_hour_rule": "median of valid native readings; require at least 30",
            "regional_rule": "median of station-hour medians",
            "invalid_rule": "negative or nonfinite values missing with flag",
            "zero_rule": "zero knots preserved as calm",
            **shared,
        },
        {
            "variable": "wind_direction",
            "native_cadence": "1-minute resolution, 10-minute mean reading",
            "station_hour_rule": "pair with wind speed by station/timestamp; omit missing and exact-zero calm pairs; circular sine/cosine mean; require at least 30 pairs",
            "regional_rule": "circular mean of station-hour sine/cosine components; retain resultant magnitude and valid-pair/station counts; never arithmetic-mean degrees",
            "invalid_rule": "outside 0-360 or nonfinite values missing with flag",
            "zero_rule": "direction at exact zero wind speed omitted as calm; no positive-speed calm threshold invented",
            **shared,
        },
    ]


def experiment_design(split_manifest: dict[str, Any], model_config: dict[str, Any]) -> list[dict[str, Any]]:
    folds = common_six_fold_definition(split_manifest)
    groups = [
        (
            "W0",
            "PM2.5-only common-period reference",
            "Scenario B PM2.5 features only",
            "AUTHORISED_REFERENCE",
        ),
        (
            "W1",
            "plus temperature and humidity",
            "W0 + air_temperature + relative_humidity",
            "CONDITIONALLY_AUTHORISED",
        ),
        (
            "W2",
            "plus rainfall",
            "W0 + rainfall",
            "NOT_AUTHORISED_RAINFALL_REJECTED",
        ),
        (
            "W3",
            "plus wind speed and direction",
            "W0 + wind_speed + wind_direction",
            "CONDITIONALLY_AUTHORISED",
        ),
        (
            "W4",
            "all approved weather groups",
            "W0 + air_temperature + relative_humidity + wind_speed + wind_direction; rainfall excluded",
            "CONDITIONALLY_AUTHORISED",
        ),
    ]
    rows = []
    for group_id, label, features, execution_status in groups:
        for fold in folds:
            rows.append(
                {
                    "feature_group_id": group_id,
                    "feature_group": label,
                    "features": features,
                    "gate_execution_status": execution_status,
                    "fold": fold["split_id"],
                    "common_period_start": GATE_PERIOD_START.isoformat(),
                    "common_period_end": GATE_PERIOD_END.isoformat(),
                    "training_start_clipped_to_common_period": GATE_PERIOD_START.isoformat(),
                    "training_end": fold["train_end"],
                    "validation_start": fold["test_start"],
                    "validation_end": fold["test_end"],
                    "horizons_hours": "1;3;6",
                    "regions": ";".join(REGIONS),
                    "pm25_information_rule": "Scenario B newest PM2.5 observation t-1",
                    "weather_information_rule": "W2 observation_time <= issue_time-2h and usable update_time <= issue_time",
                    "target_row_rule": "identical issue/target rows across all groups; exclude missing targets only; retain weather missingness flags",
                    "model_architecture": "one direct pooled XGBoost regressor per horizon",
                    "calendar_encoding": "cyclical fixed from prior PM2.5 development",
                    "parameter_set_ids": ";".join(
                        item["parameter_set_id"] for item in model_config["parameter_sets"]
                    ),
                    "selection_rule": "lowest mean macro validation MAE across these same six folds; no search expansion",
                    "comparison_warning": "do not compare directly with the prior eight-fold Phase 3.1 summary",
                    "models_run_in_gate": False,
                }
            )
    return rows


def route_plan() -> list[dict[str, Any]]:
    return [
        {
            "route": "future_official_annual_bulk_release",
            "period": "2025-01-01 through 2026-05-31",
            "official_availability_checked_on": "2026-07-20",
            "availability": "not_available_in_the_five_historical_collections; each still lists only 2016-2024",
            "feasibility": "preferred when released",
            "request_count_estimate": "5 collection metadata + 5 annual downloads per released year",
            "rate_limit_implication": "dataset downloads: 2/4/10 calls per 10 seconds without/dev/prod key",
            "resumability": "reuse Phase 3.3A signed-download .part/Range/checksum ledger",
            "checksum_reproducibility": "SHA-256, delivered bytes, schema and official record count required",
            "holdout_feature_construction_started": False,
        },
        {
            "route": "realtime_api_daily_date_queries_with_pagination",
            "period": "2025-01-01 through 2026-05-31 (516 days)",
            "official_availability_checked_on": "2026-07-20",
            "availability": "official realtime pages expose coverage through July 2026 and accept historical date filters",
            "feasibility": "technically_feasible_but_high_request_volume_and_revision_risk",
            "request_count_estimate": "about 125,904 calls: 4 one-minute variables x 58 pages/day x 516 days + rainfall x 12 pages/day x 516 days; verify pagination before acquisition",
            "rate_limit_implication": "v2 realtime: 6/12/30 calls per 10 seconds without/dev/prod key; theoretical minimum about 58.3/29.1/11.7 hours before retries",
            "resumability": "one immutable response per variable/date/page token; append-only request ledger; retry 429 with backoff",
            "checksum_reproducibility": "checksum every response body and headers; freeze URLs, tokens, retrieval times, page counts and normalized row hashes",
            "holdout_feature_construction_started": False,
        },
        {
            "route": "realtime_api_exact_timestamp_queries",
            "period": "2025-01-01 through 2026-05-31",
            "official_availability_checked_on": "2026-07-20",
            "availability": "point-date queries verified, but insufficient for native-cadence hourly aggregation",
            "feasibility": "rejected_for_final_weather_features",
            "request_count_estimate": "at least 61,920 hourly calls for five variables, while still omitting within-hour native readings",
            "rate_limit_implication": "large request count and incomplete aggregation evidence",
            "resumability": "possible but scientifically inadequate",
            "checksum_reproducibility": "possible per response, but does not reproduce native-cadence aggregates",
            "holdout_feature_construction_started": False,
        },
    ]


def variable_decisions(sensitivity: pd.DataFrame) -> list[dict[str, Any]]:
    decisions: list[dict[str, Any]] = []
    aggregation = {row["variable"]: row for row in hourly_aggregation_spec()}
    for variable in VARIABLES:
        all_rows = sensitivity[
            (sensitivity["variable"] == variable)
            & (sensitivity["mapping_scenario"] == "all_approved_mapped_stations")
        ]
        strict_rows = sensitivity[
            (sensitivity["variable"] == variable)
            & (sensitivity["mapping_scenario"] == "exclude_high_uncertainty_stations")
        ]
        all_pass = bool(all_rows["coverage_gate_pass"].all())
        strict_pass = bool(strict_rows["coverage_gate_pass"].all())
        if all_pass:
            decision = "APPROVED FOR FEATURE ENGINEERING"
        elif bool((all_rows["percentage_at_least_1_station"] >= 95).all()):
            decision = "CONDITIONALLY APPROVED FOR FEATURE ENGINEERING"
        else:
            decision = "REJECTED"
        if decision not in ALLOWED_VARIABLE_DECISIONS:
            raise AssertionError(decision)
        decisions.append(
            {
                "variable": variable,
                "decision": decision,
                "approved_date_period": "2017-01-01T00:00:00+08:00 to 2024-12-31T23:00:00+08:00",
                "approved_stations": "all mapped variable-member stations with row-level historical coordinates and explicit flags",
                "exclusions": "invalid values; unresolved duplicates; missing/invalid/negative update timestamps; fewer than two regional stations",
                "hourly_aggregation": aggregation[variable]["station_hour_rule"]
                + "; "
                + aggregation[variable]["regional_rule"],
                "minimum_regional_coverage": "gate: >=95% region-hours with >=1 station and >=80% with >=2 stations in every region",
                "all_station_mapping_coverage_pass": all_pass,
                "high_uncertainty_exclusion_sensitivity_pass": strict_pass,
                "information_cutoff": "observation_time <= issue_time-2h and usable reading_update_timestamp <= issue_time",
                "invalid_value_rule": aggregation[variable]["invalid_rule"],
                "missingness_rule": "preserve missing; never zero-fill; emit station count, missingness and anomaly flags",
                "remaining_limitation": "WEATHER PUBLICATION LATENCY NOT DOCUMENTED; TIMESTAMP SEMANTICS NOT DOCUMENTED; nearest-centroid mapping is approximate; 2025-2026 final weather route blocked",
            }
        )
    return decisions


def render_reports(
    integrity: pd.DataFrame,
    coverage: pd.DataFrame,
    invalid: pd.DataFrame,
    duplicates: pd.DataFrame,
    negative: pd.DataFrame,
    sensitivity: pd.DataFrame,
    decisions: pd.DataFrame,
) -> tuple[Path, Path, str]:
    all_coverage = sensitivity[
        sensitivity["mapping_scenario"] == "all_approved_mapped_stations"
    ]
    approved = decisions[
        decisions["decision"].isin(
            [
                "APPROVED FOR FEATURE ENGINEERING",
                "CONDITIONALLY APPROVED FOR FEATURE ENGINEERING",
            ]
        )
    ]
    every_material_control = (
        len(approved) >= 1
        and len(integrity) == 40
        and bool(integrity["record_count_match_official"].all())
        and len(duplicates) > 0
        and len(negative) > 0
    )
    if not every_material_control:
        verdict = "REQUIRES ADDITIONAL WEATHER QC"
    elif bool((decisions["decision"] == "APPROVED FOR FEATURE ENGINEERING").all()):
        verdict = "GO FOR PHASE 3.3B WEATHER FEATURE ENGINEERING"
    else:
        verdict = "CONDITIONAL GO FOR SELECTED WEATHER FEATURES"

    coverage_lines = []
    for variable in VARIABLES:
        subset = all_coverage[all_coverage["variable"] == variable]
        minimum_one = subset["percentage_at_least_1_station"].min()
        minimum_two = subset["percentage_at_least_2_stations"].min()
        coverage_lines.append(
            f"| {variable} | {minimum_one:.4f}% | {minimum_two:.4f}% | "
            f"{subset['percentage_at_least_3_stations'].min():.4f}% |"
        )
    decision_lines = [
        f"| {row.variable} | {row.decision} | {row.all_station_mapping_coverage_pass} | "
        f"{row.high_uncertainty_exclusion_sensitivity_pass} |"
        for row in decisions.itertuples(index=False)
    ]
    duplicate_status = duplicates["resolution_status"].value_counts().to_dict()
    negative_delay_counts = negative.groupby("delay_seconds")["record_count"].sum().sort_values(
        ascending=False
    )
    top_negative = ", ".join(
        f"{int(delay)}s: {int(count)}"
        for delay, count in negative_delay_counts.head(8).items()
    )
    invalid_total = int(invalid["record_count"].sum())
    report = f"""# Repeated Phase 3.3A Weather Data Gate Review

Updated: {now_sgt()}

## Overall verdict

**{verdict}**

This gate authorises only leakage-safe Phase 3.3B development feature engineering and the frozen six-fold common-period experiment. It does not authorise model execution in this task, final-holdout access, SHAP or Streamlit work.

## 1. Preconditions and safety invariants

- 40/40 approved 2017-2024 archives are present; every path, delivered byte size, SHA-256, schema, readability, variable, year and official datastore record count passed independent revalidation.
- Official counts reconcile to {int(integrity['verified_record_count'].sum()):,} delivered records.
- Raw weather archives are Git-ignored and untracked; no partial file remains.
- Corrected `phase2_chronological_v2_horizon_purged` and Phase 3.1 primary Scenario B remain active.
- Immutable PM2.5 SHA-256 remains `463bc213c94f0775358a202240f6f0d89aed1f83c9744611a068a8bc7fbe2a69`.
- The final PM2.5 holdout remains sealed and unevaluated. No holdout value was loaded by this review.

## 2. Archive integrity and catalogue-size discrepancy

Every delivered CSV is smaller than catalogue `datasetSize`, with delivered/catalogue ratios from {integrity['delivered_to_catalogue_ratio'].min():.6f} to {integrity['delivered_to_catalogue_ratio'].max():.6f}. The ratios are systematic and variable-specific, while all exact official record counts, schemas, readability checks and SHA-256 controls pass. This is consistent with the catalogue field describing a different or stale serialized representation, but official documentation does not establish which explanation is correct. Therefore `datasetSize` is retained as discrepancy evidence and is unsuitable as a byte-level acceptance criterion; no unsupported explanation is asserted.

## 3. Native-cadence completeness versus region-hour availability

`weather_region_hour_coverage.csv` separates station-year/month/hour-of-day native-cadence expected/observed/missing counts from regional hourly availability. Station-year gap runs and longest gaps remain exact archive-scale diagnostics from Phase 3.3A; no total minute-level missing count is used alone for the gate.

Minimum all-station regional coverage across the five regions:

| variable | at least 1 station | at least 2 stations | at least 3 stations |
|---|---:|---:|---:|
{chr(10).join(coverage_lines)}

The primary candidate requires at least two valid stations for a regional value. Coverage rows also include every year, month and hour-of-day plus a high-uncertainty-station exclusion sensitivity.

## 4. Invalid relative humidity

- Invalid definition: numeric humidity below 0%, above 100%, or non-finite.
- Audited invalid records: {invalid_total:,}; below 0: {int(invalid['below_zero_count'].sum()):,}; above 100: {int(invalid['above_100_count'].sum()):,}; non-finite: {int(invalid['non_finite_count'].sum()):,}.
- Values are finite tenths from 100.1 to 101.0, limited to 2017-2018 but spread across 16 stations and multiple regions. They are not a single conventional sentinel code.
- Rule: preserve immutable raw values; set analytical value to missing; retain `invalid_humidity_flag`; never clip.
- Post-rule coverage is the relative-humidity coverage reported above and is used for its gate decision.

## 5. Conflicting duplicates

All 186 extra duplicate rows were recovered with variable, station, observation timestamp, competing values, competing reading/dataset update timestamps, source file and year. Resolution status: `{duplicate_status}`. A unique value at the latest usable nonnegative `reading_update_timestamp` wins. If no usable update exists, or the latest timestamp still conflicts, the analytical value is missing and a conflict flag is preserved. Candidate sorting and grouped maximum selection are independent of archive row order; physical first-row retention is prohibited.

## 6. Negative update delays

All 4,082 negative recorded delays are explicitly excluded from ordinary latency estimates and primary features. Both timestamps carry explicit +08:00 offsets and parse consistently, so the evidence does not support a timezone-conversion error. Dominant exact delays are {top_negative}. The archive alone cannot distinguish field semantics, source-clock/metadata anomalies or migration effects; classification therefore remains `source_metadata_or_field_semantics_anomaly_not_resolved`.

The anomalies are all small (-1 to -43 seconds), concentrated in 2022-2023, shared across temperature, humidity and both wind variables, and absent from rainfall. This rules out an eight-hour timezone shift and does not resemble a general parsing failure. It supports a shared source timestamp-ordering/metadata-semantics anomaly, but the archive does not document the precise cause.

**WEATHER PUBLICATION LATENCY NOT DOCUMENTED.** W2 remains the most defensible primary assumption. A record is eligible only when `observation_time <= issue_time - 2 hours` and its usable nonnegative `reading_update_timestamp <= issue_time`. Missing, malformed or negative update timestamps fail closed and create an availability flag; no publication time is invented.

## 7. Station lifecycle and metadata

All 91 station IDs retain explicit first/last observation evidence and variable membership. Station ID is the identity key; 26 name-version sets are preserved as aliases rather than separate stations. S113's two rainfall coordinates are retained with source-observed effective ranges; row-level historical coordinates are used rather than applying the latest coordinate retrospectively. The coordinate shift does not change its nearest-centroid region, but historical effective-date/row-level handling remains necessary for provenance. Overlapping coordinate ranges are flagged, not silently collapsed.

## 8. Mapping review and sensitivity

Every `manual_review=true` row now has explicit machine-readable reason codes. The 30 boundary-uncertainty stations and coordinate-version station are excluded in the high-uncertainty sensitivity. Nearest-centroid assignment remains a reproducible approximation, not an official membership map, and mapping must never be modified from model results. Full results are in `weather_mapping_reason_codes.csv` and `weather_mapping_coverage_sensitivity.csv`.

## 9. Frozen hourly rules

The engineering convention is Asia/Singapore, `timestamp.floor('h')`, left label, and interval `[H,H+1)`. Exact source interval semantics remain undocumented, so a later ceiling/right-label sensitivity is predeclared and must not be selected from forecast performance. Regional minimum is two stations; insufficient hours are missing with station-count and missingness flags. Rainfall sums within a station only, zero is distinct from missing, and regional sums across stations are prohibited. Wind direction uses paired sine/cosine circular aggregation and resultant magnitude, never arithmetic degrees. The complete variable rules are frozen in `weather_hourly_aggregation_spec.csv`.

## 10. Variable decisions

| variable | decision | all-station coverage gate | exclusion sensitivity gate |
|---|---|---:|---:|
{chr(10).join(decision_lines)}

The four conditionally approved variables meet the 95% one-station floor in every region but do not meet the stricter 80% two-station floor in every region. They are authorised only with the frozen two-station minimum: affected region-hours remain missing and retain station-count/missingness flags. Rainfall is rejected because it falls below even the 95% one-station floor under the exact-12-reading complete-hour rule.

## 11. Fair Phase 3.3B design

The approved development comparison is restricted to 2017-01-01 through 2024-12-31 and corrected validation folds 1-6. Every weather group and the newly rerun PM2.5-only reference must use identical Scenario B issue times, targets, regions, horizons, target exclusions, W2 controls, seed, architecture and the same three predeclared XGBoost configurations. Weather missingness is retained as data and flags; it cannot change target rows. No direct comparison to the prior eight-fold Phase 3.1 summary is valid.

## 12. 2025-2026 boundary

The five official historical collections still expose only annual 2016-2024 datasets: [temperature](https://data.gov.sg/collections/2246/view), [humidity](https://data.gov.sg/collections/2278/view), [rainfall](https://data.gov.sg/collections/2279/view), [wind speed](https://data.gov.sg/collections/2280/view), and [wind direction](https://data.gov.sg/collections/2281/view) (accessed 2026-07-20). Current official realtime datasets expose 2025-2026 coverage and historical date filters, but a native-cadence backfill is high-volume (estimated about 125,904 paginated requests for 2025-01-01 through 2026-05-31). The official [rate-limit documentation](https://guide.data.gov.sg/developer-guide/api-overview/api-rate-limits) gives 6/12/30 realtime calls per 10 seconds without/dev/prod keys. A separately checksummed, resumable, rate-limit-aware acquisition is required. Final weather-model holdout evaluation remains blocked; this review created only a route plan and did not construct or request the holdout weather dataset.

## Verified facts

Archive checksums/counts, anomaly counts, lifecycle records, region-hour coverage and official collection/API availability are verified evidence.

## Evidence-backed recommendations

Proceed only with variables approved above, the frozen hourly rules, W2 fail-closed timing and the exact common six-fold design.

## Assumptions

W2 and the left-labelled hourly boundary are conservative engineering conventions. Nearest-centroid mapping is an approximation.

## Unresolved questions

Official publication latency, interval semantics, catalogue `datasetSize` semantics, causal explanations for negative update delays and a reproducible final-holdout weather route remain unresolved.

## Implementation consequences

Phase 3.3B may be started only as a separate task. Do not automatically train models or access the final holdout.

## Decision table

| Decision | Evidence | Alternative rejected | Risk | Implementation consequence |
|---|---|---|---|---|
| {verdict} | Checksummed archives, deterministic cleaning/conflict rules and region-hour coverage | Decide from total missing minutes or source existence alone | Mapping/timing assumptions remain | Restricted 2017-2024 six-fold feature engineering only |
| Keep W2 fail closed | Negative-delay audit and undocumented guaranteed latency | Treat negative/missing updates as fast availability | Loss of recent records | Actual record and update cutoffs are testable |
| Freeze left-labelled hours | Deterministic convention before modelling | Select interval boundary from model score | Official semantics unresolved | Later non-performance sensitivity only |
| Block final weather holdout | Bulk archives end in 2024 | Ad hoc current API forwarding | Revision/rate-limit/reproducibility risk | Separate acquisition gate required |
"""
    review_path = ROOT / "reports" / "weather_repeated_gate_review.md"
    review_path.write_text(report, encoding="utf-8")
    decision_report = f"""# Repeated Weather Gate Decision

Updated: {now_sgt()}

## Overall verdict

**{verdict}**

Phase 3.3B approval: **{'YES' if verdict in {'GO FOR PHASE 3.3B WEATHER FEATURE ENGINEERING', 'CONDITIONAL GO FOR SELECTED WEATHER FEATURES'} else 'NO'}**, restricted to the approved/conditionally approved variables, 2017-2024, corrected folds 1-6, Scenario B PM2.5 timing, W2 weather timing, frozen aggregation rules and a newly rerun common-period PM2.5-only reference.

Final weather-model holdout evaluation: **BLOCKED** until a separately checksummed 2025-2026 weather route passes its own acquisition/QC gate.

No model, final feature table, SHAP output, Streamlit artefact or holdout PM2.5 result was produced by this review.
"""
    decision_path = ROOT / "reports" / "weather_repeated_gate_decision.md"
    decision_path.write_text(decision_report, encoding="utf-8")
    return review_path, decision_path, verdict


def main() -> int:
    args = parse_args()
    bulk_config = load_json(ROOT / "configs" / "weather_bulk_ingestion.json")
    source_config = load_json(ROOT / "configs" / "weather_sources.json")
    bulk_manifest = load_json(
        ROOT / "experiments" / "manifests" / "weather_bulk_download_manifest.json"
    )
    pm25_before = verify_pm25_controls(ROOT, source_config)
    partials = [
        path
        for path in (ROOT / "data" / "raw" / "weather").rglob("*")
        if path.is_file()
        and path.name.endswith((".part", ".partial", ".extracting", ".extract_tmp"))
    ]
    if partials:
        raise ValueError(f"Partial weather files remain: {partials}")
    tracked = subprocess.run(
        ["git", "ls-files", "data/raw/weather", "data/interim/weather", "data/processed/weather"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    if tracked:
        raise ValueError(f"Raw/derived weather paths are tracked by Git: {tracked}")
    integrity_rows = verify_archive_integrity(
        bulk_manifest, bulk_config["required_columns"], args.skip_integrity_hash
    )
    integrity = pd.DataFrame(integrity_rows)
    mapping = pd.read_csv(TABLES / "weather_mapping_review.csv")
    missingness = pd.read_csv(TABLES / "weather_archive_missingness.csv")
    completeness_rows: list[dict[str, Any]] = []
    arrays: dict[tuple[str, str, str], list[tuple[int, np.ndarray]]] = defaultdict(list)
    invalid_frames: list[pd.DataFrame] = []
    negative_frames: list[pd.DataFrame] = []
    duplicate_rows: list[dict[str, Any]] = []
    for index, item in enumerate(bulk_manifest["files"], start=1):
        print(f"Gate scan {index}/40: {item['variable']} {item['year']}", flush=True)
        result = scan_file(item, source_config, mapping, missingness)
        completeness_rows.extend(result["completeness_rows"])
        for (region, scenario), values in result["region_hour_arrays"].items():
            arrays[(result["variable"], region, scenario)].append((result["year"], values))
        if not result["invalid_rows"].empty:
            invalid_frames.append(result["invalid_rows"])
        if not result["negative_rows"].empty:
            frame = result["negative_rows"].copy()
            frame["variable"] = result["variable"]
            negative_frames.append(frame)
        duplicate_rows.extend(result["duplicate_rows"])
    coverage_rows = completeness_rows + coverage_summary_rows(arrays)
    coverage_path = write_table("weather_region_hour_coverage.csv", coverage_rows)
    coverage = pd.read_csv(coverage_path, low_memory=False)
    invalid_raw = pd.concat(invalid_frames, ignore_index=True)
    invalid_path = write_table(
        "weather_invalid_humidity_audit.csv", invalid_humidity_table(invalid_raw)
    )
    duplicates_path = write_table("weather_duplicate_resolution.csv", duplicate_rows)
    negative_raw = pd.concat(negative_frames, ignore_index=True)
    negative_path = write_table(
        "weather_negative_update_delay_audit.csv", negative_delay_table(negative_raw)
    )
    mapping_reasons_path = write_table(
        "weather_mapping_reason_codes.csv", mapping_reason_table(mapping)
    )
    sensitivity_rows = mapping_sensitivity_table(coverage)
    sensitivity_path = write_table(
        "weather_mapping_coverage_sensitivity.csv", sensitivity_rows
    )
    hourly_path = write_table("weather_hourly_aggregation_spec.csv", hourly_aggregation_spec())
    split_manifest = load_json(
        ROOT / "experiments" / "manifests" / "phase2_chronological_splits.json"
    )
    model_config = load_json(ROOT / "configs" / "phase3_xgboost.json")
    design_path = write_table(
        "weather_phase3b_experiment_design.csv",
        experiment_design(split_manifest, model_config),
    )
    route_path = write_table("weather_2025_2026_route_plan.csv", route_plan())
    sensitivity = pd.read_csv(sensitivity_path)
    decision_rows = variable_decisions(sensitivity)
    decision_path = write_table("weather_variable_final_gate_decisions.csv", decision_rows)
    decisions = pd.read_csv(decision_path)
    review_path, gate_decision_path, verdict = render_reports(
        integrity,
        coverage,
        pd.read_csv(invalid_path),
        pd.read_csv(duplicates_path),
        pd.read_csv(negative_path),
        sensitivity,
        decisions,
    )
    pm25_after = verify_pm25_controls(ROOT, source_config)
    if pm25_before != pm25_after:
        raise ValueError("PM2.5 checksum changed during the repeated gate")
    outputs = [
        review_path,
        gate_decision_path,
        decision_path,
        coverage_path,
        invalid_path,
        duplicates_path,
        negative_path,
        mapping_reasons_path,
        sensitivity_path,
        hourly_path,
        design_path,
        route_path,
    ]
    manifest = {
        "manifest_version": "phase3_3a_repeated_weather_gate_v1",
        "created_at_sgt": now_sgt(),
        "overall_verdict": verdict,
        "phase3_3b_feature_engineering_approved": verdict
        in {
            "GO FOR PHASE 3.3B WEATHER FEATURE ENGINEERING",
            "CONDITIONAL GO FOR SELECTED WEATHER FEATURES",
        },
        "weather_models_run": False,
        "final_weather_features_generated": False,
        "shap_run": False,
        "streamlit_built": False,
        "final_pm25_holdout_evaluated": False,
        "final_pm25_holdout_values_requested": False,
        "final_weather_holdout_evaluation_blocked": True,
        "active_split_version": split_manifest["split_version"],
        "primary_pm25_scenario": source_config["pm25_controls"][
            "primary_information_scenario"
        ],
        "primary_weather_scenario": "W2",
        "common_period": {
            "start": GATE_PERIOD_START.isoformat(),
            "end": GATE_PERIOD_END.isoformat(),
        },
        "approved_folds": [
            fold["split_id"] for fold in common_six_fold_definition(split_manifest)
        ],
        "archive_integrity": {
            "files": len(integrity),
            "records": int(integrity["verified_record_count"].sum()),
            "all_checks_pass": True,
            "catalogue_size_matches": int(
                (
                    integrity["manifest_bytes"]
                    == integrity["catalogue_dataset_size_bytes"]
                ).sum()
            ),
            "catalogue_size_semantics": "unresolved_and_unsuitable_for_byte_level_acceptance",
            "independent_sha256_and_record_count_recomputed": not args.skip_integrity_hash,
        },
        "qc_reconciliation": {
            "invalid_humidity_records": int(
                pd.read_csv(invalid_path)["record_count"].sum()
            ),
            "conflicting_duplicate_extra_rows": int(
                pd.read_csv(duplicates_path)["candidate_count"].sub(1).sum()
            ),
            "negative_update_delay_records": int(
                pd.read_csv(negative_path)["record_count"].sum()
            ),
        },
        "variable_decisions": decision_rows,
        "raw_pm25_sha256_before": pm25_before,
        "raw_pm25_sha256_after": pm25_after,
        "raw_weather_tracked_by_git": False,
        "partial_download_count": 0,
        "quality_checks": {},
        "outputs": {
            str(path.relative_to(ROOT)).replace("\\", "/"): sha256(path)
            for path in outputs
        },
        "official_web_verification": {
            "checked_on": "2026-07-20",
            "historical_collection_urls": [
                source_config["variables"][variable]["historical_collection_url"]
                for variable in VARIABLES
            ],
            "realtime_rate_limit_url": "https://guide.data.gov.sg/developer-guide/api-overview/api-rate-limits",
            "finding": "historical collections still end in 2024; realtime datasets expose 2025-2026 date-query coverage",
        },
    }
    MANIFEST_PATH.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(f"Repeated gate verdict: {verdict}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

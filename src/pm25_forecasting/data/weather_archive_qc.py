"""Streaming quality control for checksummed annual weather archives."""

from __future__ import annotations

import csv
import json
import zlib
from array import array
from collections import Counter, defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import pandas as pd

from pm25_forecasting.data.weather_audit import classify_value, map_to_nearest_region
from pm25_forecasting.data.weather_ingestion import (
    resolve_manifest_weather_path,
    sha256_file,
)


@dataclass
class StationYearStats:
    """Bounded-memory streaming counters for one station-variable-year."""

    variable: str
    year: int
    station_id: str
    record_count: int = 0
    unique_timestamps: int = 0
    duplicate_count: int = 0
    conflicting_duplicate_count: int = 0
    source_null_count: int = 0
    missing_timestamp_count: int = 0
    invalid_value_count: int = 0
    missing_record_count: int = 0
    detected_gap_count: int = 0
    longest_observed_gap_minutes: float = 0.0
    first_timestamp: datetime | None = None
    last_timestamp: datetime | None = None
    coordinate_versions: set[tuple[str, str]] = field(default_factory=set)
    name_versions: set[str] = field(default_factory=set)
    out_of_order_count: int = 0
    last_input_timestamp: datetime | None = None
    min_slot: int | None = None
    max_slot: int | None = None
    timestamp_markers: array | None = None
    signature_hashes: array | None = None
    slot_overflow: dict[tuple[int, int], int] = field(default_factory=dict)


@dataclass
class MetadataVersion:
    """Occurrence range for one station metadata version."""

    variable: str
    station_id: str
    station_name: str
    latitude: str
    longitude: str
    first_timestamp: datetime | None = None
    last_timestamp: datetime | None = None
    record_count: int = 0


LATENCY_LABELS = (
    "negative",
    "0_to_5",
    "5_to_10",
    "10_to_15",
    "15_to_30",
    "30_to_60",
    "60_to_180",
    "180_to_360",
    "360_to_720",
    "720_to_1440",
    "1440_to_10080",
    "over_10080",
)


def _parse_timestamp(value: str) -> datetime | None:
    value = value.strip()
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    if parsed.utcoffset() != timedelta(hours=8):
        return None
    return parsed


def _latency_label(minutes: float) -> str:
    if minutes < 0:
        return "negative"
    bounds = (5, 10, 15, 30, 60, 180, 360, 720, 1440, 10080)
    labels = LATENCY_LABELS[1:-1]
    previous = 0
    for bound, label in zip(bounds, labels, strict=True):
        if previous <= minutes <= bound:
            return label
        previous = bound
    return "over_10080"


def weather_record_available(
    issue_time: pd.Timestamp,
    observation_time: pd.Timestamp,
    reading_update_time: pd.Timestamp,
    minimum_lag_hours: int = 2,
) -> bool:
    """Apply W2 plus the record-level update-time availability rule."""
    if any(value.tzinfo is None for value in (issue_time, observation_time, reading_update_time)):
        raise ValueError("Availability timestamps must be timezone-aware")
    return bool(
        observation_time <= issue_time - pd.Timedelta(hours=minimum_lag_hours)
        and reading_update_time <= issue_time
    )


def _value_signature(row: dict[str, str]) -> tuple[str, ...]:
    return (
        row.get("reading_value", ""),
        row.get("reading_unit", ""),
        row.get("station_name", ""),
        row.get("location_latitude", ""),
        row.get("location_longitude", ""),
        row.get("reading_update_timestamp", ""),
    )


def _slot_layout(year: int, native_interval_minutes: int) -> tuple[datetime, int]:
    start = datetime.fromisoformat(f"{year}-01-01T00:00:00+08:00")
    end = datetime.fromisoformat(f"{year + 1}-01-01T00:00:00+08:00")
    slots = int((end - start).total_seconds() // (native_interval_minutes * 60))
    return start, slots


def _timestamp_slot(
    timestamp: datetime,
    year_start: datetime,
    native_interval_minutes: int,
    slot_count: int,
) -> tuple[int, int] | None:
    elapsed_seconds = int((timestamp - year_start).total_seconds())
    if elapsed_seconds < 0 or timestamp.microsecond or elapsed_seconds >= slot_count * native_interval_minutes * 60:
        return None
    slot_seconds = native_interval_minutes * 60
    return elapsed_seconds // slot_seconds, elapsed_seconds % slot_seconds + 1


def _signature_crc32(row: dict[str, str]) -> int:
    return zlib.crc32("\x1f".join(_value_signature(row)).encode("utf-8"))


def _finalize_gaps(stats: StationYearStats, native_interval_minutes: int) -> None:
    markers = stats.timestamp_markers
    if markers is None or stats.min_slot is None or stats.max_slot is None:
        return
    missing_run = 0
    for slot in range(stats.min_slot, stats.max_slot + 1):
        if markers[slot] == 0:
            missing_run += 1
            stats.missing_record_count += 1
        elif missing_run:
            stats.detected_gap_count += 1
            stats.longest_observed_gap_minutes = max(
                stats.longest_observed_gap_minutes,
                (missing_run + 1) * native_interval_minutes,
            )
            missing_run = 0


def scan_archive(
    path: Path,
    variable: str,
    year: int,
    native_interval_minutes: int,
    expected_unit: str,
    required_columns: Iterable[str],
) -> dict[str, Any]:
    """Scan one CSV row by row; memory grows with station metadata, not file rows."""
    station_stats: dict[str, StationYearStats] = {}
    metadata: dict[tuple[str, str, str, str], MetadataVersion] = {}
    latency = Counter({label: 0 for label in LATENCY_LABELS})
    latency_sum = 0.0
    latency_min: float | None = None
    latency_max: float | None = None
    missing_station_id_count = 0
    wrong_unit_count = 0
    row_count = 0
    year_start, slot_count = _slot_layout(year, native_interval_minutes)
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        fields = set(reader.fieldnames or [])
        missing = sorted(set(required_columns) - fields)
        if missing:
            raise ValueError(f"{path.name} missing required columns: {missing}")
        for row in reader:
            row_count += 1
            station_id = row.get("station_id", "").strip()
            if not station_id:
                missing_station_id_count += 1
                station_id = "__MISSING_STATION_ID__"
            stats = station_stats.setdefault(
                station_id, StationYearStats(variable, year, station_id)
            )
            if stats.timestamp_markers is None:
                stats.timestamp_markers = array("H", [0]) * slot_count
                stats.signature_hashes = array("I", [0]) * slot_count
            stats.record_count += 1
            timestamp = _parse_timestamp(row.get("timestamp", ""))
            if timestamp is None:
                stats.missing_timestamp_count += 1
            else:
                if stats.last_input_timestamp is not None and timestamp < stats.last_input_timestamp:
                    stats.out_of_order_count += 1
                stats.last_input_timestamp = timestamp
                layout = _timestamp_slot(
                    timestamp,
                    year_start,
                    native_interval_minutes,
                    slot_count,
                )
                if layout is None:
                    stats.missing_timestamp_count += 1
                else:
                    slot, marker = layout
                    assert stats.timestamp_markers is not None
                    assert stats.signature_hashes is not None
                    signature = _signature_crc32(row)
                    stored_marker = stats.timestamp_markers[slot]
                    if stored_marker == 0:
                        stats.timestamp_markers[slot] = marker
                        stats.signature_hashes[slot] = signature
                        stats.unique_timestamps += 1
                        stats.min_slot = slot if stats.min_slot is None else min(stats.min_slot, slot)
                        stats.max_slot = slot if stats.max_slot is None else max(stats.max_slot, slot)
                    elif stored_marker == marker:
                        stats.duplicate_count += 1
                        if stats.signature_hashes[slot] != signature:
                            stats.conflicting_duplicate_count += 1
                    else:
                        overflow_key = (slot, marker)
                        if overflow_key in stats.slot_overflow:
                            stats.duplicate_count += 1
                            if stats.slot_overflow[overflow_key] != signature:
                                stats.conflicting_duplicate_count += 1
                        else:
                            stats.slot_overflow[overflow_key] = signature
                            stats.unique_timestamps += 1
                if stats.first_timestamp is None or timestamp < stats.first_timestamp:
                    stats.first_timestamp = timestamp
                if stats.last_timestamp is None or timestamp > stats.last_timestamp:
                    stats.last_timestamp = timestamp

            raw_value = row.get("reading_value")
            classification = classify_value(
                variable, None if raw_value is None or not raw_value.strip() else raw_value
            )
            if classification == "source_null":
                stats.source_null_count += 1
            elif classification != "observed_valid":
                stats.invalid_value_count += 1
            if row.get("reading_unit", "").strip() != expected_unit:
                wrong_unit_count += 1

            name = row.get("station_name", "").strip()
            latitude = row.get("location_latitude", "").strip()
            longitude = row.get("location_longitude", "").strip()
            if name:
                stats.name_versions.add(name)
            if latitude or longitude:
                stats.coordinate_versions.add((latitude, longitude))
            key = (station_id, name, latitude, longitude)
            version = metadata.setdefault(
                key,
                MetadataVersion(variable, station_id, name, latitude, longitude),
            )
            version.record_count += 1
            if timestamp is not None:
                if version.first_timestamp is None or timestamp < version.first_timestamp:
                    version.first_timestamp = timestamp
                if version.last_timestamp is None or timestamp > version.last_timestamp:
                    version.last_timestamp = timestamp

            update = _parse_timestamp(row.get("reading_update_timestamp", ""))
            if timestamp is not None and update is not None:
                delay = (update - timestamp).total_seconds() / 60
                latency[_latency_label(delay)] += 1
                latency_sum += delay
                latency_min = delay if latency_min is None else min(latency_min, delay)
                latency_max = delay if latency_max is None else max(latency_max, delay)

    station_count = len([key for key in station_stats if key != "__MISSING_STATION_ID__"])
    summaries = []
    gaps = []
    for station_id in sorted(station_stats):
        stats = station_stats[station_id]
        _finalize_gaps(stats, native_interval_minutes)
        row = {
            "variable": variable,
            "year": year,
            "station_id": station_id,
            "record_count": stats.record_count,
            "unique_timestamps": stats.unique_timestamps,
            "duplicate_count": stats.duplicate_count,
            "conflicting_duplicate_count": stats.conflicting_duplicate_count,
            "source_null_count": stats.source_null_count,
            "missing_record_count": stats.missing_record_count,
            "missing_timestamp_count": stats.missing_timestamp_count,
            "aggregation_gap_count": 0,
            "insufficient_station_coverage_count": 0,
            "invalid_value_count": stats.invalid_value_count,
            "first_timestamp": stats.first_timestamp.isoformat() if stats.first_timestamp else "",
            "last_timestamp": stats.last_timestamp.isoformat() if stats.last_timestamp else "",
            "station_count_in_variable_year": station_count,
            "station_coordinate_versions": len(stats.coordinate_versions),
            "station_name_versions": len(stats.name_versions),
            "out_of_order_count": stats.out_of_order_count,
        }
        summaries.append(row)
        gaps.append(
            {
                "variable": variable,
                "year": year,
                "station_id": station_id,
                "number_of_detected_gaps": stats.detected_gap_count,
                "missing_record_count": stats.missing_record_count,
                "longest_observed_gap_minutes": stats.longest_observed_gap_minutes,
                "native_interval_minutes": native_interval_minutes,
            }
        )
    latency_total = sum(latency.values())
    latency_rows = [
        {
            "variable": variable,
            "year": year,
            "delay_bin_minutes": label,
            "record_count": latency[label],
            "fraction": latency[label] / latency_total if latency_total else "",
            "delay_min_minutes": latency_min if latency_min is not None else "",
            "delay_mean_minutes": latency_sum / latency_total if latency_total else "",
            "delay_max_minutes": latency_max if latency_max is not None else "",
            "publication_latency_documented": False,
        }
        for label in LATENCY_LABELS
    ]
    return {
        "row_count": row_count,
        "station_count": station_count,
        "missing_station_id_count": missing_station_id_count,
        "wrong_unit_count": wrong_unit_count,
        "summary_rows": summaries,
        "gap_rows": gaps,
        "metadata_versions": list(metadata.values()),
        "latency_rows": latency_rows,
    }


def build_lifecycle(metadata_versions: list[MetadataVersion]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Build full-archive station lifecycle and explicit metadata-version rows."""
    merged: dict[tuple[str, str, str, str, str], MetadataVersion] = {}
    for item in metadata_versions:
        key = (item.variable, item.station_id, item.station_name, item.latitude, item.longitude)
        target = merged.setdefault(
            key,
            MetadataVersion(
                item.variable,
                item.station_id,
                item.station_name,
                item.latitude,
                item.longitude,
            ),
        )
        target.record_count += item.record_count
        if item.first_timestamp is not None:
            target.first_timestamp = (
                item.first_timestamp
                if target.first_timestamp is None
                else min(target.first_timestamp, item.first_timestamp)
            )
        if item.last_timestamp is not None:
            target.last_timestamp = (
                item.last_timestamp
                if target.last_timestamp is None
                else max(target.last_timestamp, item.last_timestamp)
            )
    grouped: dict[str, list[MetadataVersion]] = defaultdict(list)
    for version in merged.values():
        grouped[version.station_id].append(version)
    lifecycle: list[dict[str, Any]] = []
    conflicts: list[dict[str, Any]] = []
    for station_id in sorted(grouped):
        versions = grouped[station_id]
        names = sorted({item.station_name for item in versions if item.station_name})
        coordinates = sorted(
            {(item.latitude, item.longitude) for item in versions if item.latitude or item.longitude}
        )
        variables = sorted({item.variable for item in versions})
        starts = [item.first_timestamp for item in versions if item.first_timestamp]
        ends = [item.last_timestamp for item in versions if item.last_timestamp]
        lifecycle.append(
            {
                "station_id": station_id,
                "first_observed_timestamp": min(starts).isoformat() if starts else "",
                "last_observed_timestamp": max(ends).isoformat() if ends else "",
                "variables_observed": ";".join(variables),
                "variable_membership_count": len(variables),
                "station_name_versions": len(names),
                "station_names": ";".join(names),
                "coordinate_versions": len(coordinates),
                "coordinates": ";".join(f"{lat},{lon}" for lat, lon in coordinates),
                "activation_observed": True,
                "retirement_or_archive_end": "archive_end_or_last_observation",
            }
        )
        has_name_conflict = len(names) > 1
        has_coordinate_conflict = len(coordinates) > 1
        for version in sorted(
            versions,
            key=lambda item: (
                item.variable,
                item.first_timestamp or datetime.min,
                item.station_name,
                item.latitude,
                item.longitude,
            ),
        ):
            conflicts.append(
                {
                    "station_id": station_id,
                    "variable": version.variable,
                    "station_name": version.station_name,
                    "latitude": version.latitude,
                    "longitude": version.longitude,
                    "first_timestamp": version.first_timestamp.isoformat() if version.first_timestamp else "",
                    "last_timestamp": version.last_timestamp.isoformat() if version.last_timestamp else "",
                    "record_count": version.record_count,
                    "multiple_names_for_station": has_name_conflict,
                    "multiple_coordinates_for_station": has_coordinate_conflict,
                    "manual_review_reason": ";".join(
                        reason
                        for condition, reason in (
                            (has_coordinate_conflict, "multiple_coordinate_versions"),
                            (has_name_conflict, "multiple_station_name_versions"),
                        )
                        if condition
                    ),
                }
            )
    return lifecycle, conflicts


def build_mapping_review(
    lifecycle: list[dict[str, Any]],
    conflicts: list[dict[str, Any]],
    source_config: dict[str, Any],
) -> list[dict[str, Any]]:
    """Map latest coordinates deterministically and explain every review flag."""
    by_station: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in conflicts:
        by_station[row["station_id"]].append(row)
    centroids = {
        key: value
        for key, value in source_config["official_pm25_region_centroids"].items()
        if key != "source_url"
    }
    thresholds = source_config["feasibility_thresholds"]["mapping_uncertainty"]
    output: list[dict[str, Any]] = []
    for station in lifecycle:
        station_id = station["station_id"]
        versions = by_station[station_id]
        latest = max(versions, key=lambda row: row["last_timestamp"] or "")
        reasons: list[str] = []
        try:
            latitude = float(latest["latitude"])
            longitude = float(latest["longitude"])
            mapped = map_to_nearest_region(
                latitude,
                longitude,
                centroids,
                float(thresholds["maximum_nearest_centroid_distance_km"]),
                float(thresholds["minimum_first_to_second_centroid_margin_km"]),
            )
            reasons.extend(mapped.reasons)
            region = mapped.region
            distance = mapped.distance_km
            margin = mapped.margin_km
            boundary_uncertainty = mapped.uncertain
        except (TypeError, ValueError):
            latitude = latest["latitude"]
            longitude = latest["longitude"]
            region = ""
            distance = ""
            margin = ""
            boundary_uncertainty = False
            reasons.append("missing_or_invalid_latest_coordinate")
        additional: list[str] = []
        if int(station["coordinate_versions"]) > 1:
            additional.append("multiple_coordinate_versions")
        if int(station["station_name_versions"]) > 1:
            additional.append("multiple_station_name_versions")
        output.append(
            {
                "station_id": station_id,
                "latest_station_name": latest["station_name"],
                "latest_latitude": latitude,
                "latest_longitude": longitude,
                "assigned_region": region,
                "mapping_method": "fixed_nearest_official_pm25_region_label_centroid",
                "distance_to_region_reference_km": distance,
                "distance_margin_km": margin,
                "boundary_uncertainty": boundary_uncertainty,
                "boundary_uncertainty_reason": ";".join(mapped.reasons) if region else "",
                "additional_manual_review": bool(additional or not region),
                "additional_manual_review_reason": ";".join(additional),
                "manual_review": bool(reasons or additional),
                "exact_manual_review_reason": ";".join(dict.fromkeys(reasons + additional)),
                "mapping_selected_from_model_performance": False,
            }
        )
    return output


def validate_download_manifest_files(
    manifest: dict[str, Any], project_root: Path | None = None
) -> list[dict[str, Any]]:
    """Return completed files after rechecking size and SHA-256."""
    completed = []
    for row in manifest.get("files", []):
        if row.get("download_status") not in {"completed", "skipped_validated"}:
            continue
        path = (
            resolve_manifest_weather_path(project_root, row["raw_path"])
            if project_root is not None
            else Path(row["raw_path"])
        )
        if not path.is_file():
            raise FileNotFoundError(f"Manifest-completed archive is missing: {path}")
        if path.stat().st_size != int(row["actual_size_bytes"]):
            raise ValueError(f"Archive size changed: {path}")
        if sha256_file(path) != row["sha256"]:
            raise ValueError(f"Archive checksum changed: {path}")
        completed.append(row)
    return completed


def read_manifest(path: Path) -> dict[str, Any]:
    """Load the bulk-download ledger."""
    return json.loads(path.read_text(encoding="utf-8"))

"""Run the Phase 3.2 official historical-weather feasibility gate.

This script audits metadata and small official samples only. It never trains a
model, loads PM2.5 values, evaluates the final holdout, or writes modelling data.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import urllib.parse
from collections import defaultdict
from pathlib import Path
from typing import Any

import matplotlib
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from pm25_forecasting.config import load_json_config, write_json
from pm25_forecasting.data.weather_audit import (
    WEATHER_VARIABLES,
    acquire_official_weather_samples,
    annual_result,
    assert_weather_config,
    classify_value,
    hourly_overlap_rows,
    load_sample_manifest,
    map_to_nearest_region,
    parse_sgt_timestamp,
    realtime_result,
    sha256_file,
    validate_coordinate,
)

CONFIG_PATH = ROOT / "configs" / "weather_sources.json"
SPLITS_PATH = ROOT / "experiments" / "manifests" / "phase2_chronological_splits.json"
TABLES = ROOT / "reports" / "tables"
FIGURES = ROOT / "reports" / "figures"
REPORTS = ROOT / "reports"
OUTPUT_MANIFEST = ROOT / "experiments" / "manifests" / "weather_source_audit_manifest.json"
RECOMMENDED_COMMON_START = pd.Timestamp("2017-01-01T00:00:00+08:00")
RECOMMENDED_COMMON_END = pd.Timestamp("2024-12-31T23:00:00+08:00")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--acquire",
        action="store_true",
        help="Acquire a new immutable metadata/sample snapshot from official endpoints.",
    )
    parser.add_argument(
        "--sample-manifest",
        type=Path,
        help="Use an existing data/audit/weather_samples/*/sample_manifest.json.",
    )
    parser.add_argument("--snapshot-id", help="Optional explicit new audit snapshot ID.")
    return parser.parse_args()


def read_body(entry: dict[str, Any]) -> dict[str, Any]:
    return json.loads(Path(entry["body_path"]).read_text(encoding="utf-8"))


def build_sample_response_inventory(entries: list[dict[str, Any]]) -> pd.DataFrame:
    """Index every preserved response, request, checksum, count and schema."""
    rows: list[dict[str, Any]] = []
    for entry in entries:
        payload = read_body(entry)
        parsed = urllib.parse.urlparse(entry["url"])
        parameters = urllib.parse.parse_qs(parsed.query, keep_blank_values=True)
        sample_record_count = 0
        source_total_records: int | str = "NOT APPLICABLE"
        schema: set[str] = set(payload)

        if entry["kind"].startswith("annual_dataset_"):
            result = annual_result(payload)
            sample_record_count = len(result["records"])
            source_total_records = result["total"]
            schema.update(f"result.records.{field}" for field in result["fields"])
        elif entry["kind"] == "collection_metadata":
            data = payload.get("data", {})
            datasets = data.get("datasetMetadata", [])
            sample_record_count = len(datasets)
            schema.update(f"data.{field}" for field in data)
            if datasets:
                schema.update(f"data.datasetMetadata.{field}" for field in datasets[0])
        else:
            data = payload.get("data", {})
            if isinstance(data, dict):
                schema.update(f"data.{field}" for field in data)
                stations = data.get("stations", [])
                readings = data.get("readings", [])
                if isinstance(stations, list):
                    schema.update(
                        f"data.stations.{field}"
                        for station in stations[:1]
                        for field in station
                    )
                if isinstance(readings, list):
                    for reading in readings:
                        values = reading.get("data", []) if isinstance(reading, dict) else []
                        sample_record_count += len(values) if isinstance(values, list) else 1
                    if readings and isinstance(readings[0], dict):
                        schema.update(f"data.readings.{field}" for field in readings[0])
                        values = readings[0].get("data", [])
                        if isinstance(values, list) and values:
                            schema.update(f"data.readings.data.{field}" for field in values[0])
                elif isinstance(readings, dict):
                    sample_record_count = sum(
                        len(value) if isinstance(value, dict) else 1
                        for value in readings.values()
                    )
                    schema.update(f"data.readings.{field}" for field in readings)

        headers_path = Path(entry["headers_path"])
        rows.append(
            {
                "kind": entry["kind"],
                "variable": entry.get("variable", "pm25_region_metadata"),
                "dataset_id": entry.get("dataset_id", ""),
                "requested_timestamp_sgt": entry.get("requested_timestamp_sgt", ""),
                "endpoint": f"{parsed.scheme}://{parsed.netloc}{parsed.path}",
                "request_parameters": json.dumps(parameters, sort_keys=True),
                "retrieved_at_sgt": entry["retrieved_at_sgt"],
                "http_status": entry["status"],
                "body_path": str(Path(entry["body_path"]).relative_to(ROOT)),
                "body_bytes": entry["body_bytes"],
                "body_sha256": entry["body_sha256"],
                "headers_path": str(headers_path.relative_to(ROOT)),
                "headers_sha256": sha256_file(headers_path),
                "sample_record_count": sample_record_count,
                "source_total_records": source_total_records,
                "schema": ";".join(sorted(schema)),
            }
        )
    return pd.DataFrame(rows)


def build_audit_file_inventory(sample_manifest_path: Path) -> pd.DataFrame:
    """Inventory all completed and excluded weather-audit evidence files."""
    audit_root = ROOT / "data" / "audit" / "weather_samples"
    active_snapshot = sample_manifest_path.parent.resolve()
    rows = []
    for path in sorted(item for item in audit_root.rglob("*") if item.is_file()):
        rows.append(
            {
                "path": str(path.relative_to(ROOT)),
                "snapshot_id": path.parent.name,
                "bytes": path.stat().st_size,
                "sha256": sha256_file(path),
                "used_in_phase3_2_analysis": path.parent.resolve() == active_snapshot,
                "role": (
                    "sample_manifest"
                    if path.name == "sample_manifest.json"
                    else (
                        "incomplete_capture_notice"
                        if path.name == "INCOMPLETE_CAPTURE.md"
                        else ("response_headers" if path.name.endswith(".headers.json") else "response_body")
                    )
                ),
            }
        )
    return pd.DataFrame(rows)


def latest_sample_manifest() -> Path:
    manifests = sorted((ROOT / "data" / "audit" / "weather_samples").glob("*/sample_manifest.json"))
    if not manifests:
        raise FileNotFoundError("No weather sample manifest exists; run with --acquire")
    return manifests[-1]


def collection_data(entry: dict[str, Any]) -> dict[str, Any]:
    payload = read_body(entry)
    if int(payload.get("code", -1)) != 0:
        raise ValueError(f"Collection metadata request failed: {payload.get('errorMsg')}")
    return payload["data"]


def exact_point_rows(
    point_entries: list[dict[str, Any]],
    config: dict[str, Any],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    station_events: list[dict[str, Any]] = []
    observation_events: list[dict[str, Any]] = []
    bounds = config["feasibility_thresholds"]["coordinate_bounds"]

    for entry in point_entries:
        variable = entry["variable"]
        data = realtime_result(read_body(entry))
        stations = data.get("stations", [])
        readings = data.get("readings", [])
        actual_timestamp = readings[0]["timestamp"] if readings else entry["requested_timestamp_sgt"]
        if "+08:00" in actual_timestamp:
            actual = parse_sgt_timestamp(actual_timestamp)
        else:
            actual = pd.Timestamp(actual_timestamp).tz_localize("Asia/Singapore")

        station_counts: defaultdict[str, int] = defaultdict(int)
        for station in stations:
            station_counts[str(station["id"])] += 1
        values: defaultdict[str, list[Any]] = defaultdict(list)
        for reading in readings:
            for item in reading.get("data", []):
                values[str(item["stationId"])].append(item.get("value"))

        for station in stations:
            station_id = str(station["id"])
            location = station.get("location") or station.get("labelLocation") or {}
            latitude = float(location["latitude"])
            longitude = float(location["longitude"])
            station_events.append(
                {
                    "variable": variable,
                    "station_id": station_id,
                    "station_name": str(station.get("name") or station_id),
                    "station_device_id": str(station.get("deviceId") or station_id),
                    "latitude": latitude,
                    "longitude": longitude,
                    "coordinate_valid": validate_coordinate(latitude, longitude, bounds),
                    "sample_timestamp_sgt": actual.isoformat(),
                    "station_metadata_duplicate_count": max(station_counts[station_id] - 1, 0),
                }
            )
            station_values = values.get(station_id, [])
            if not station_values:
                observation_events.append(
                    {
                        "variable": variable,
                        "station_id": station_id,
                        "sample_timestamp_sgt": actual.isoformat(),
                        "value": None,
                        "value_class": "missing_reading_record",
                        "observed": 0,
                        "duplicate_count": 0,
                    }
                )
            else:
                for index, value in enumerate(station_values):
                    observation_events.append(
                        {
                            "variable": variable,
                            "station_id": station_id,
                            "sample_timestamp_sgt": actual.isoformat(),
                            "value": value,
                            "value_class": classify_value(variable, value),
                            "observed": int(value is not None),
                            "duplicate_count": int(index > 0),
                        }
                    )
    return station_events, observation_events


def build_station_tables(
    station_events: list[dict[str, Any]],
    observation_events: list[dict[str, Any]],
    config: dict[str, Any],
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    station_frame = pd.DataFrame(station_events)
    observation_frame = pd.DataFrame(observation_events)
    if station_frame.empty:
        raise ValueError("No station metadata was returned by the official point samples")

    centroids = {
        key: value
        for key, value in config["official_pm25_region_centroids"].items()
        if key != "source_url"
    }
    uncertainty = config["feasibility_thresholds"]["mapping_uncertainty"]
    mapping_rows: list[dict[str, Any]] = []
    station_inventory_rows: list[dict[str, Any]] = []

    for station_id, group in station_frame.groupby("station_id", sort=True):
        ordered = group.sort_values("sample_timestamp_sgt")
        latest = ordered.iloc[-1]
        mapping = map_to_nearest_region(
            float(latest["latitude"]),
            float(latest["longitude"]),
            centroids,
            float(uncertainty["maximum_nearest_centroid_distance_km"]),
            float(uncertainty["minimum_first_to_second_centroid_margin_km"]),
        )
        names = sorted(group["station_name"].unique())
        coordinates = sorted(
            set(zip(group["latitude"].round(5), group["longitude"].round(5), strict=True))
        )
        variables = sorted(group["variable"].unique())
        observations = observation_frame[observation_frame["station_id"] == station_id]
        expected = int(len(observations))
        observed = int(observations["observed"].sum())
        invalid = int(
            (~observations["value_class"].isin(["observed_valid", "missing_reading_record"])).sum()
        )
        mapping_rows.append(
            {
                "station_id": station_id,
                "station_name": str(latest["station_name"]),
                "latitude": float(latest["latitude"]),
                "longitude": float(latest["longitude"]),
                "assigned_region": mapping.region,
                "mapping_method": "fixed_nearest_official_pm25_region_label_centroid",
                "mapping_source": config["official_pm25_region_centroids"]["source_url"],
                "mapping_version": config["audit_version"],
                "effective_start": ordered["sample_timestamp_sgt"].min(),
                "effective_end": ordered["sample_timestamp_sgt"].max(),
                "distance_to_region_reference_km": mapping.distance_km,
                "second_nearest_distance_km": mapping.second_distance_km,
                "distance_margin_km": mapping.margin_km,
                "boundary_uncertainty": mapping.uncertain,
                "manual_review": bool(mapping.uncertain or len(names) > 1 or len(coordinates) > 1),
                "notes": ";".join(mapping.reasons),
            }
        )
        station_inventory_rows.append(
            {
                "station_id": station_id,
                "station_name": str(latest["station_name"]),
                "latitude": float(latest["latitude"]),
                "longitude": float(latest["longitude"]),
                "elevation": "NOT AVAILABLE IN REVIEWED OFFICIAL SOURCES",
                "source_dataset": "data.gov.sg real-time weather APIs (historical point queries)",
                "variables_observed": ";".join(variables),
                "first_observed_timestamp": ordered["sample_timestamp_sgt"].min(),
                "last_observed_timestamp": ordered["sample_timestamp_sgt"].max(),
                "sample_reading_count": observed,
                "sample_expected_count": expected,
                "sample_missing_count": expected - observed,
                "sample_missing_percentage": 0.0 if expected == 0 else 100 * (expected - observed) / expected,
                "sample_invalid_value_count": invalid,
                "apparent_activation_date": ordered["sample_timestamp_sgt"].min(),
                "apparent_retirement_date": ordered["sample_timestamp_sgt"].max(),
                "coordinate_versions_sampled": len(coordinates),
                "name_versions_sampled": len(names),
                "identifier_changes": "NOT DETERMINABLE FROM POINT SAMPLES",
                "coordinate_valid": bool(group["coordinate_valid"].all()),
                "evidence_scope": "SPARSE MULTI-YEAR POINT SAMPLES; NOT A COMPLETE STATION HISTORY",
            }
        )

    mapping_frame = pd.DataFrame(mapping_rows).sort_values("station_id")
    station_inventory = pd.DataFrame(station_inventory_rows).sort_values("station_id")
    mapping_lookup = mapping_frame.set_index("station_id")["assigned_region"].to_dict()
    observation_frame["region"] = observation_frame["station_id"].map(mapping_lookup)
    observation_frame["timestamp"] = pd.to_datetime(observation_frame["sample_timestamp_sgt"])
    observation_frame["year"] = observation_frame["timestamp"].dt.year
    observation_frame["month"] = observation_frame["timestamp"].dt.month
    observation_frame["hour"] = observation_frame["timestamp"].dt.hour

    missingness_rows: list[dict[str, Any]] = []
    group_columns = ["variable", "station_id", "year", "month", "region", "hour"]
    for keys, group in observation_frame.groupby(group_columns, dropna=False, sort=True):
        expected = int(len(group))
        observed = int(group["observed"].sum())
        missing = expected - observed
        invalid = int(
            (~group["value_class"].isin(["observed_valid", "missing_reading_record"])).sum()
        )
        missingness_rows.append(
            {
                **dict(zip(group_columns, keys, strict=True)),
                "expected_observations": expected,
                "observed_observations": observed,
                "missing_count": missing,
                "missing_percentage": 0.0 if expected == 0 else 100 * missing / expected,
                "longest_missing_run": "NOT ESTIMABLE FROM SPARSE POINT SAMPLES",
                "missing_run_count": "NOT ESTIMABLE FROM SPARSE POINT SAMPLES",
                "duplicate_count": int(group["duplicate_count"].sum()),
                "invalid_value_count": invalid,
                "out_of_range_count": int(
                    group["value_class"].isin(
                        [
                            "outside_official_scale",
                            "physically_unsupported_negative",
                            "outside_degree_scale",
                        ]
                    ).sum()
                ),
                "scope": "SPARSE MULTI-YEAR POINT SAMPLE ONLY",
            }
        )
    missingness = pd.DataFrame(missingness_rows)
    uncertainty_frame = mapping_frame[mapping_frame["boundary_uncertainty"]].copy()
    return station_inventory, mapping_frame, uncertainty_frame, missingness


def build_source_and_coverage_tables(
    config: dict[str, Any],
    collection_entries: dict[str, dict[str, Any]],
    first_entries: dict[tuple[str, str], dict[str, Any]],
    last_entries: dict[str, dict[str, Any]],
    point_entries: list[dict[str, Any]],
    daily_entries: dict[str, dict[str, Any]],
    splits: dict[str, Any],
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, tuple[pd.Timestamp, pd.Timestamp]]]:
    source_rows: list[dict[str, Any]] = []
    variable_rows: list[dict[str, Any]] = []
    coverage_rows: list[dict[str, Any]] = []
    ranges: dict[str, tuple[pd.Timestamp, pd.Timestamp]] = {}
    point_by_variable: defaultdict[str, list[dict[str, Any]]] = defaultdict(list)
    for entry in point_entries:
        point_by_variable[entry["variable"]].append(entry)

    for variable in WEATHER_VARIABLES:
        source = config["variables"][variable]
        collection = collection_data(collection_entries[variable])
        collection_metadata = collection["collectionMetadata"]
        datasets = collection["datasetMetadata"]
        first_dataset_id = str(datasets[0]["datasetId"])
        first_result = annual_result(read_body(first_entries[(variable, first_dataset_id)]))
        last_result = annual_result(read_body(last_entries[variable]))
        first_timestamp = parse_sgt_timestamp(first_result["records"][0]["timestamp"])
        last_timestamp = parse_sgt_timestamp(last_result["records"][0]["timestamp"])
        ranges[variable] = (first_timestamp, last_timestamp)

        total_records = 0
        total_bytes = 0
        fields: set[str] = set()
        latency_update: list[float] = []
        latency_reading: list[float] = []
        for dataset in datasets:
            dataset_id = str(dataset["datasetId"])
            result = annual_result(read_body(first_entries[(variable, dataset_id)]))
            total_records += result["total"]
            total_bytes += int(dataset.get("datasetSize") or 0)
            fields.update(result["fields"])
            record = result["records"][0]
            timestamp = parse_sgt_timestamp(record["timestamp"])
            if record.get("update_timestamp"):
                latency_update.append(
                    float((parse_sgt_timestamp(record["update_timestamp"]) - timestamp) / pd.Timedelta(minutes=1))
                )
            if record.get("reading_update_timestamp"):
                latency_reading.append(
                    float(
                        (parse_sgt_timestamp(record["reading_update_timestamp"]) - timestamp)
                        / pd.Timedelta(minutes=1)
                    )
                )
            coverage_rows.append(
                {
                    "variable": variable,
                    "dataset_id": dataset_id,
                    "dataset_name": dataset["name"],
                    "coverage_start_metadata": dataset.get("coverageStart"),
                    "coverage_end_metadata": dataset.get("coverageEnd"),
                    "record_count": result["total"],
                    "dataset_size_bytes": int(dataset.get("datasetSize") or 0),
                    "dataset_size_gib": int(dataset.get("datasetSize") or 0) / 1024**3,
                    "unique_timestamps": "REQUIRES BULK SCAN",
                    "unique_stations": "REQUIRES BULK SCAN",
                    "temporal_frequency": f"{source['native_interval_minutes']}-minute native readings",
                    "gap_count": "REQUIRES BULK SCAN",
                    "longest_gap": "REQUIRES BULK SCAN",
                    "estimated_datastore_pages_at_default_100": math.ceil(result["total"] / 100),
                }
            )

        station_counts: list[int] = []
        successful_samples = 0
        for entry in point_by_variable[variable]:
            data = realtime_result(read_body(entry))
            if data.get("readings"):
                successful_samples += 1
                station_counts.append(len(data.get("stations", [])))
        daily = realtime_result(read_body(daily_entries[variable]))
        daily_readings = len(daily.get("readings", []))
        has_pagination = bool(daily.get("paginationToken"))
        exact_fields = ";".join(sorted(fields))
        source_rows.extend(
            [
                {
                    "source_id": f"historical_collection_{source['historical_collection_id']}",
                    "variable": variable,
                    "route": "annual_historical_csv",
                    "official_dataset_name": collection_metadata["name"],
                    "responsible_agency": collection_metadata["managedBy"],
                    "dataset_or_collection_id": source["historical_collection_id"],
                    "official_webpage": source["historical_collection_url"],
                    "api_endpoint": config["official_endpoints"]["collection_metadata_template"].format(
                        collection_id=source["historical_collection_id"]
                    ),
                    "download_endpoint": config["official_endpoints"]["dataset_download_poll_template"],
                    "api_version": "collection metadata v2; download v1; datastore legacy action API",
                    "data_format": "CSV",
                    "licence": config["licence"]["name"],
                    "update_frequency": "Annual files published as a 2016-2024 collection in 2025",
                    "historical_coverage": f"{first_timestamp.isoformat()} to {last_timestamp.isoformat()}",
                    "temporal_resolution": f"{source['native_interval_minutes']} minute",
                    "spatial_unit": "weather station",
                    "station_identifier": "station_id; station_device_id",
                    "station_coordinates": "location_latitude; location_longitude",
                    "variable_names": exact_fields,
                    "units": source["expected_unit"],
                    "missing_value_representation": "source null or absent station/timestamp record",
                    "timestamp_fields": "timestamp; update_timestamp; reading_update_timestamp; date",
                    "retrieval_limitations": "Very large annual files; unauthenticated public API rate limits",
                    "pagination_behaviour": "datastore offset/limit; full CSV via initiate/poll download",
                    "bulk_historical_retrieval": True,
                    "current_only_retrieval": False,
                    "revision_history_documented": "No version-level revision policy found; historical files warn of missing records and no climate QC",
                    "record_count": total_records,
                    "data_size_bytes": total_bytes,
                },
                {
                    "source_id": f"realtime_{source['realtime_dataset_id']}",
                    "variable": variable,
                    "route": "real_time_api_with_historical_date_filter",
                    "official_dataset_name": source["display_name"] + " across Singapore",
                    "responsible_agency": "National Environment Agency",
                    "dataset_or_collection_id": source["realtime_dataset_id"],
                    "official_webpage": source["realtime_dataset_url"],
                    "api_endpoint": config["official_endpoints"]["realtime_template"].format(
                        api_path=source["api_path"]
                    ),
                    "download_endpoint": "API date/date-time query only",
                    "api_version": "Real-time API OpenAPI 1.0.11; HTTP path v2",
                    "data_format": "JSON",
                    "licence": config["licence"]["name"],
                    "update_frequency": "Every 5 minutes",
                    "historical_coverage": f"Point queries verified at {successful_samples}/{len(point_by_variable[variable])} sampled dates through 2025-05-31",
                    "temporal_resolution": f"{source['native_interval_minutes']} minute",
                    "spatial_unit": "weather station",
                    "station_identifier": "id; deviceId; stationId",
                    "station_coordinates": "stations.location.latitude/longitude",
                    "variable_names": f"readingType={source['expected_reading_type']}",
                    "units": source["expected_unit"],
                    "missing_value_representation": "station omitted, reading omitted, or null value",
                    "timestamp_fields": "readings.timestamp; HTTP Date header",
                    "retrieval_limitations": "25 readings on sampled first daily page; pagination token present; 6 calls/10 seconds without key",
                    "pagination_behaviour": f"sample daily page readings={daily_readings}; pagination_token_present={has_pagination}",
                    "bulk_historical_retrieval": False,
                    "current_only_retrieval": False,
                    "revision_history_documented": "Dataset states readings may be corrected subsequently; no revision ledger exposed",
                    "record_count": "NOT ENUMERATED FOR REAL-TIME API",
                    "data_size_bytes": "NOT ENUMERATED FOR REAL-TIME API",
                },
            ]
        )
        variable_rows.append(
            {
                "variable": variable,
                "display_name": source["display_name"],
                "official_field_name": "reading_value (historical CSV); data[].value (real-time JSON)",
                "measurement_definition": source["expected_reading_type"],
                "unit": source["expected_unit"],
                "spatial_level": "station",
                "temporal_sampling_interval_minutes": source["native_interval_minutes"],
                "aggregation_interval": (
                    "5-minute total"
                    if variable == "rainfall"
                    else ("10-minute mean published at 1-minute resolution" if variable.startswith("wind_") else "1-minute reading")
                ),
                "historical_start": first_timestamp.isoformat(),
                "historical_bulk_end": last_timestamp.isoformat(),
                "latest_verified_point_query": "2025-05-31T18:00:00+08:00",
                "annual_record_count": total_records,
                "annual_data_size_gib": total_bytes / 1024**3,
                "sampled_station_count_min": min(station_counts),
                "sampled_station_count_max": max(station_counts),
                "metadata_available": True,
                "station_coordinates_available": True,
                "full_missingness": "NOT COMPUTED; REQUIRES BULK SCAN",
                "known_schema_changes": (
                    "Historical humidity schema has no reading_type column; other reviewed historical schemas include it"
                    if variable == "relative_humidity"
                    else "No field-level schema break found in one-row annual samples"
                ),
                "known_station_changes": "Sampled station membership/coordinates vary; see station inventory",
                "hourly_reconstruction": "Feasible in principle after closed-hour aggregation and gap checks",
                "supports_full_pm25_development": False,
                "supports_restricted_common_period": True,
                "historical_update_latency_sample_min_minutes": min(latency_update),
                "historical_update_latency_sample_median_minutes": float(pd.Series(latency_update).median()),
                "historical_update_latency_sample_max_minutes": max(latency_update),
                "reading_update_latency_sample_min_minutes": min(latency_reading),
                "reading_update_latency_sample_median_minutes": float(pd.Series(latency_reading).median()),
                "reading_update_latency_sample_max_minutes": max(latency_reading),
                "latency_scope": "ONE FIRST ROW PER ANNUAL DATASET; NOT A GUARANTEE",
            }
        )

    development_start = parse_sgt_timestamp(config["pm25_controls"]["development_start"])
    development_end = parse_sgt_timestamp(config["pm25_controls"]["development_end"])
    total_pm25_rows = hourly_overlap_rows(development_start, development_end)
    overlap_rows: list[dict[str, Any]] = [
        {
            "comparison": "full_pm25_development_history",
            "variable": "pm25",
            "weather_start": "",
            "weather_end": "",
            "overlap_start": development_start.isoformat(),
            "overlap_end": development_end.isoformat(),
            "pm25_rows_total": total_pm25_rows,
            "rows_retained": total_pm25_rows,
            "rows_lost": 0,
            "percentage_retained": 100.0,
            "years_retained": float((development_end - development_start) / pd.Timedelta(days=365.2425)),
            "fully_supported_existing_rolling_folds": 8,
        }
    ]

    intersections: dict[str, tuple[pd.Timestamp, pd.Timestamp]] = {}
    for variable, (weather_start, weather_end) in ranges.items():
        overlap_start = max(development_start, weather_start.ceil("h"))
        overlap_end = min(development_end, weather_end.floor("h"))
        intersections[variable] = (overlap_start, overlap_end)
        rows = hourly_overlap_rows(overlap_start, overlap_end)
        feasible = sum(
            parse_sgt_timestamp(fold["test_start"]) >= overlap_start
            and parse_sgt_timestamp(fold["test_end"]) <= overlap_end
            for fold in splits["validation_folds"]
        )
        overlap_rows.append(
            {
                "comparison": "pm25_intersection_with_individual_weather_variable",
                "variable": variable,
                "weather_start": weather_start.isoformat(),
                "weather_end": weather_end.isoformat(),
                "overlap_start": overlap_start.isoformat(),
                "overlap_end": overlap_end.isoformat(),
                "pm25_rows_total": total_pm25_rows,
                "rows_retained": rows,
                "rows_lost": total_pm25_rows - rows,
                "percentage_retained": 100 * rows / total_pm25_rows,
                "years_retained": float((overlap_end - overlap_start) / pd.Timedelta(days=365.2425)),
                "fully_supported_existing_rolling_folds": feasible,
            }
        )
    common_start = max(item[0] for item in intersections.values())
    common_end = min(item[1] for item in intersections.values())
    common_rows = hourly_overlap_rows(common_start, common_end)
    common_folds = sum(
        parse_sgt_timestamp(fold["test_start"]) >= common_start
        and parse_sgt_timestamp(fold["test_end"]) <= common_end
        for fold in splits["validation_folds"]
    )
    overlap_rows.append(
        {
            "comparison": "pm25_intersection_with_all_five_weather_variables",
            "variable": "all_weather_variables",
            "weather_start": common_start.isoformat(),
            "weather_end": common_end.isoformat(),
            "overlap_start": common_start.isoformat(),
            "overlap_end": common_end.isoformat(),
            "pm25_rows_total": total_pm25_rows,
            "rows_retained": common_rows,
            "rows_lost": total_pm25_rows - common_rows,
            "percentage_retained": 100 * common_rows / total_pm25_rows,
            "years_retained": float((common_end - common_start) / pd.Timedelta(days=365.2425)),
            "fully_supported_existing_rolling_folds": common_folds,
        }
    )
    recommended_rows = hourly_overlap_rows(RECOMMENDED_COMMON_START, RECOMMENDED_COMMON_END)
    recommended_folds = sum(
        parse_sgt_timestamp(fold["test_start"]) >= RECOMMENDED_COMMON_START
        and parse_sgt_timestamp(fold["test_end"]) <= RECOMMENDED_COMMON_END
        for fold in splits["validation_folds"]
    )
    overlap_rows.append(
        {
            "comparison": "recommended_clean_common_weather_period",
            "variable": "recommended_all_weather_variables",
            "weather_start": common_start.isoformat(),
            "weather_end": common_end.isoformat(),
            "overlap_start": RECOMMENDED_COMMON_START.isoformat(),
            "overlap_end": RECOMMENDED_COMMON_END.isoformat(),
            "pm25_rows_total": total_pm25_rows,
            "rows_retained": recommended_rows,
            "rows_lost": total_pm25_rows - recommended_rows,
            "percentage_retained": 100 * recommended_rows / total_pm25_rows,
            "years_retained": float(
                (RECOMMENDED_COMMON_END - RECOMMENDED_COMMON_START)
                / pd.Timedelta(days=365.2425)
            ),
            "fully_supported_existing_rolling_folds": recommended_folds,
        }
    )
    return (
        pd.DataFrame(source_rows),
        pd.DataFrame(variable_rows),
        pd.DataFrame(coverage_rows),
        pd.DataFrame(overlap_rows),
        ranges,
    )


def build_semantics_and_availability(variable_inventory: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    semantics: list[dict[str, Any]] = []
    availability: list[dict[str, Any]] = []
    for row in variable_inventory.itertuples(index=False):
        aggregation_note = row.aggregation_interval
        semantics.extend(
            [
                {
                    "variable": row.variable,
                    "route": "annual_historical_csv",
                    "time_fields": "date; timestamp; update_timestamp; reading_update_timestamp",
                    "officially_documented": "All timestamps are SGT ISO 8601; reading type documents measurement/aggregation interval",
                    "observation_timestamp_meaning": "TIMESTAMP SEMANTICS NOT DOCUMENTED",
                    "update_timestamp_meaning": "TIMESTAMP SEMANTICS NOT DOCUMENTED",
                    "reading_update_timestamp_meaning": "TIMESTAMP SEMANTICS NOT DOCUMENTED",
                    "aggregation_label": aggregation_note,
                    "timezone": "Asia/Singapore (+08:00)",
                },
                {
                    "variable": row.variable,
                    "route": "real_time_api",
                    "time_fields": "readings.timestamp; HTTP Date response header",
                    "officially_documented": "date query uses SGT; exact date-time returns latest reading at that moment",
                    "observation_timestamp_meaning": "TIMESTAMP SEMANTICS NOT DOCUMENTED",
                    "update_timestamp_meaning": "NOT EXPOSED IN REVIEWED JSON RESPONSE",
                    "reading_update_timestamp_meaning": "NOT EXPOSED IN REVIEWED JSON RESPONSE",
                    "aggregation_label": aggregation_note,
                    "timezone": "SGT query convention; response timestamps include +08:00",
                },
            ]
        )
        availability.append(
            {
                "variable": row.variable,
                "publication_frequency_evidence": "Dataset page: updated every five minutes; automatically published as soon as generated",
                "publication_delay_evidence": "WEATHER PUBLICATION LATENCY NOT DOCUMENTED",
                "revision_evidence": "Dataset page states data may be corrected subsequently",
                "hour_boundary_guarantee": "NOT DOCUMENTED",
                "historical_update_latency_sample_min_minutes": row.historical_update_latency_sample_min_minutes,
                "historical_update_latency_sample_median_minutes": row.historical_update_latency_sample_median_minutes,
                "historical_update_latency_sample_max_minutes": row.historical_update_latency_sample_max_minutes,
                "reading_update_latency_sample_min_minutes": row.reading_update_latency_sample_min_minutes,
                "reading_update_latency_sample_median_minutes": row.reading_update_latency_sample_median_minutes,
                "reading_update_latency_sample_max_minutes": row.reading_update_latency_sample_max_minutes,
                "sample_limit": row.latency_scope,
                "scenario_b_compatibility": "CONDITIONAL: use W2 or record-level publication cutoff; never infer availability from observation time alone",
                "recommended_information_cutoff": "W2: observations through t-2; W1 only as pre-registered sensitivity after full latency audit",
            }
        )
    return pd.DataFrame(semantics), pd.DataFrame(availability)


def build_aggregation_candidates() -> pd.DataFrame:
    rows = [
        ("air_temperature", "regional_station_mean", "Equal-weight mean is simple but sensitive to station mix", 2, "return missing when fewer than two stations"),
        ("air_temperature", "regional_station_median", "Robust deterministic centre", 2, "return missing when fewer than two stations"),
        ("relative_humidity", "regional_station_mean", "Equal-weight mean", 2, "return missing when fewer than two stations"),
        ("relative_humidity", "regional_station_median", "Robust deterministic centre", 2, "return missing when fewer than two stations"),
        ("rainfall", "mean_of_station_hourly_sums", "Avoids station-count inflation after per-station hourly summation", 2, "preserve observed zero separately from missing"),
        ("rainfall", "median_of_station_hourly_sums", "Robust regional wetness summary", 2, "preserve observed zero separately from missing"),
        ("rainfall", "maximum_station_hourly_sum", "Captures local convective rain", 1, "missing only when no valid station"),
        ("rainfall", "recent_rain_indicator", "Deterministic threshold-free indicator: any valid positive hourly sum", 1, "missing when no valid station; never coerce missing to zero"),
        ("rainfall", "sum_across_stations", "Rejected candidate because value scales with station count and double-counts spatial coverage", 2, "not approved"),
        ("wind_speed", "regional_station_mean", "Equal-weight mean in native knots then explicitly convert if required", 2, "return missing when fewer than two stations"),
        ("wind_speed", "regional_station_median", "Robust deterministic centre", 2, "return missing when fewer than two stations"),
        ("wind_direction", "circular_sine_cosine_resultant", "Required circular aggregation; arithmetic degree mean is invalid", 2, "exclude calm/missing direction pairs; return resultant magnitude and coverage count"),
    ]
    return pd.DataFrame(
        [
            {
                "variable": variable,
                "aggregation_rule": rule,
                "rationale": rationale,
                "minimum_station_count": count,
                "missingness_behaviour": missingness,
                "station_weighting": "equal",
                "elevation_weighting": False,
                "spatial_weighting": False,
                "deterministic": True,
                "selection_status": "REJECTED" if rule == "sum_across_stations" else "CANDIDATE_NOT_MODEL_SELECTED",
            }
            for variable, rule, rationale, count, missingness in rows
        ]
    )


def build_gate_and_rq_tables(overlap: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    aggregation = {
        "air_temperature": "regional_station_median (primary candidate)",
        "relative_humidity": "regional_station_median (primary candidate)",
        "rainfall": "mean/max of per-station hourly sums plus recent-rain indicator",
        "wind_speed": "regional_station_median in knots",
        "wind_direction": "circular sine/cosine mean plus resultant magnitude",
    }
    decisions = []
    for variable in WEATHER_VARIABLES:
        decisions.append(
            {
                "variable": variable,
                "decision": "CONDITIONALLY APPROVED",
                "reason": "Official bulk archive and coordinates exist for a restricted 2017-2024 common period; full missingness/long-gap scan and 2025 retrieval are not complete",
                "evidence": "NEA/data.gov.sg annual collection metadata, row-count queries and multi-year real-time point samples",
                "restrictions": "No weather model training until bulk checksum, full station history, complete missingness/gap audit and deterministic mapping review pass",
                "approved_date_range": (
                    f"{RECOMMENDED_COMMON_START.isoformat()} to "
                    f"{RECOMMENDED_COMMON_END.isoformat()}"
                ),
                "approved_information_cutoff": "W2 observations through t-2; W1 sensitivity only after latency audit",
                "approved_aggregation_rule": aggregation[variable],
                "unresolved_risks": "WEATHER PUBLICATION LATENCY NOT DOCUMENTED; TIMESTAMP SEMANTICS NOT DOCUMENTED; nearest-centroid mapping is not an official membership map",
            }
        )
    rq = pd.DataFrame(
        [
            {
                "research_question": "RQ1",
                "current_testability": "PARTIALLY TESTABLE",
                "evidence": "All five official weather variables overlap six complete existing validation folds in the bulk 2017-2024 period",
                "limitation": "Folds extending into 2025 lack annual bulk archives; no weather model has been run",
                "recommended_wording": "Does a leakage-safe multi-source feature set improve 1-, 3- and 6-hour regional PM2.5 forecasts over persistence during the verified common weather period?",
            },
            {
                "research_question": "RQ3",
                "current_testability": "PARTIALLY TESTABLE",
                "evidence": "Meteorological groups can be ablated against PM2.5 history on the restricted common period",
                "limitation": "Interpretation is predictive association only; coverage, latency and mapping conditions apply",
                "recommended_wording": "During the verified common period, do approved meteorological observations add measurable predictive value beyond own- and cross-region PM2.5 history?",
            },
        ]
    )
    return pd.DataFrame(decisions), rq


def write_figures(
    mapping: pd.DataFrame,
    variable_inventory: pd.DataFrame,
    missingness: pd.DataFrame,
    config: dict[str, Any],
) -> dict[str, Path]:
    FIGURES.mkdir(parents=True, exist_ok=True)
    paths = {
        "station_map": FIGURES / "weather_station_map.svg",
        "temporal_coverage_figure": FIGURES / "weather_temporal_coverage.svg",
        "missingness_figure": FIGURES / "weather_missingness_by_variable.svg",
    }
    colours = {"north": "#1f77b4", "south": "#d62728", "east": "#2ca02c", "west": "#9467bd", "central": "#ff7f0e"}
    fig, ax = plt.subplots(figsize=(9, 7))
    for region, group in mapping.groupby("assigned_region"):
        ax.scatter(group["longitude"], group["latitude"], s=24, alpha=0.75, label=region, color=colours[region])
    flagged = mapping[mapping["boundary_uncertainty"]]
    ax.scatter(
        flagged["longitude"],
        flagged["latitude"],
        s=52,
        facecolors="none",
        edgecolors="#303030",
        linewidths=0.9,
        label="uncertainty flag",
    )
    centroids = config["official_pm25_region_centroids"]
    for region in colours:
        point = centroids[region]
        ax.scatter(point["longitude"], point["latitude"], marker="x", s=100, color=colours[region])
        ax.text(point["longitude"] + 0.003, point["latitude"] + 0.003, region, fontsize=8)
    ax.set_title("Weather-station coordinate diagnostic and nearest-centroid assignment")
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.legend(title="Assigned region", ncol=3)
    fig.tight_layout()
    fig.savefig(paths["station_map"], format="svg", metadata={"Date": None})
    plt.close(fig)

    coverage = variable_inventory.copy()
    starts = pd.to_datetime(coverage["historical_start"])
    ends = pd.to_datetime(coverage["historical_bulk_end"])
    base = pd.Timestamp("2016-01-01", tz="Asia/Singapore")
    left = (starts - base).dt.total_seconds() / 86400
    width = (ends - starts).dt.total_seconds() / 86400
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.barh(coverage["variable"], width, left=left, color="#2f7d8c")
    ticks = [pd.Timestamp(f"{year}-01-01", tz="Asia/Singapore") for year in range(2016, 2026)]
    ax.set_xticks([(tick - base).total_seconds() / 86400 for tick in ticks])
    ax.set_xticklabels([str(tick.year) for tick in ticks], rotation=45)
    ax.set_title("Official annual weather archive coverage (exact sampled bounds)")
    ax.set_xlabel("Year")
    fig.tight_layout()
    fig.savefig(paths["temporal_coverage_figure"], format="svg", metadata={"Date": None})
    plt.close(fig)

    summary = missingness.groupby("variable", as_index=False)[["expected_observations", "missing_count"]].sum()
    summary["sample_missing_percentage"] = 100 * summary["missing_count"] / summary["expected_observations"]
    fig, ax = plt.subplots(figsize=(9, 5))
    bars = ax.bar(
        summary["variable"],
        summary["sample_missing_percentage"],
        color="#8c4f2f",
    )
    upper = max(1.0, float(summary["sample_missing_percentage"].max()) * 1.2)
    ax.set_ylim(0, upper)
    for bar, value in zip(bars, summary["sample_missing_percentage"], strict=True):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            upper * 0.03,
            f"{value:.2f}%",
            ha="center",
            va="bottom",
            fontsize=8,
        )
    ax.set_title("Missingness in sparse multi-year point samples (not full archive)")
    ax.set_ylabel("Missing percentage")
    ax.tick_params(axis="x", rotation=30)
    fig.tight_layout()
    fig.savefig(paths["missingness_figure"], format="svg", metadata={"Date": None})
    plt.close(fig)
    return paths


def markdown_table(frame: pd.DataFrame, columns: list[str] | None = None) -> str:
    display = frame if columns is None else frame[columns]
    if display.empty:
        return "_No rows._"
    rendered = display.copy()
    for column in rendered.select_dtypes(include="number").columns:
        rendered[column] = rendered[column].map(lambda value: f"{value:.6g}" if pd.notna(value) else "")
    headers = [str(item) for item in rendered.columns]
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    for row in rendered.astype("string").itertuples(index=False, name=None):
        lines.append("| " + " | ".join(str(item).replace("|", "\\|") for item in row) + " |")
    return "\n".join(lines)


def write_reports(
    source_inventory: pd.DataFrame,
    variable_inventory: pd.DataFrame,
    station_inventory: pd.DataFrame,
    coverage: pd.DataFrame,
    overlap: pd.DataFrame,
    missingness: pd.DataFrame,
    semantics: pd.DataFrame,
    availability: pd.DataFrame,
    mapping: pd.DataFrame,
    uncertainty: pd.DataFrame,
    aggregation: pd.DataFrame,
    decisions: pd.DataFrame,
    rq: pd.DataFrame,
    sample_manifest_path: Path,
    raw_sha256: str,
) -> tuple[Path, Path]:
    common = overlap[overlap["variable"] == "all_weather_variables"].iloc[0]
    recommended = overlap[
        overlap["variable"] == "recommended_all_weather_variables"
    ].iloc[0]
    total_gib = float(variable_inventory["annual_data_size_gib"].sum())
    total_records = int(variable_inventory["annual_record_count"].sum())
    uncertain_count = int(mapping["boundary_uncertainty"].sum())
    coordinate_conflicts = int((station_inventory["coordinate_versions_sampled"] > 1).sum())
    name_conflicts = int((station_inventory["name_versions_sampled"] > 1).sum())
    sampled_missing = missingness.groupby("variable", as_index=False)[["expected_observations", "missing_count"]].sum()
    sampled_missing["missing_percentage"] = 100 * sampled_missing["missing_count"] / sampled_missing["expected_observations"]

    report = REPORTS / "weather_data_feasibility_audit.md"
    lines = [
        "# Phase 3.2 Historical Weather Data Feasibility Audit",
        "",
        "## 1. Executive conclusion",
        "",
        "**Overall verdict: CONDITIONAL GO.** Official NEA/data.gov.sg historical sources exist for all five candidate variables, with station identifiers, coordinates, SGT timestamps, values and units. The annual bulk collections end in 2024, exact publication latency and timestamp interval semantics are not documented, and a complete archive-scale missingness/long-gap scan has not yet been run. Weather-enhanced model training is therefore not approved by this gate. Only a checksum-preserving bulk ingestion and QC subphase is approved next.",
        "",
        f"The exact common annual-archive intersection is `{common['overlap_start']}` to `{common['overlap_end']}` ({common['percentage_retained']:.2f}% of PM2.5 development hours). The cleaner recommended candidate period is `{recommended['overlap_start']}` to `{recommended['overlap_end']}` ({recommended['percentage_retained']:.2f}%; {int(recommended['fully_supported_existing_rolling_folds'])} of 8 existing validation folds fully supported). Across 45 annual files, official metadata/count queries enumerate {total_records:,} station-reading records and approximately {total_gib:.2f} GiB.",
        "",
        "## 2. Official sources reviewed",
        "",
        "Verified official sources include NEA/data.gov.sg historical collections for [air temperature](https://data.gov.sg/collections/2246/view), [relative humidity](https://data.gov.sg/collections/2278/view), [rainfall](https://data.gov.sg/collections/2279/view), [wind speed](https://data.gov.sg/collections/2280/view) and [wind direction](https://data.gov.sg/collections/2281/view); the five matching real-time dataset/API pages; the official [collection API](https://guide.data.gov.sg/developer-guide/collection-apis), [datastore search API](https://guide.data.gov.sg/developer-guide/dataset-apis/search-and-filter-within-dataset), [download API](https://guide.data.gov.sg/developer-guide/dataset-apis/download-dataset), [rate limits](https://guide.data.gov.sg/developer-guide/api-overview/api-rate-limits), [Open Data Licence](https://data.gov.sg/open-data-licence), and NEA's [five-region town/area guide](https://www.nea.gov.sg/our-services/pollution-control/air-pollution/faqs).",
        "",
        "## 3. Dataset and API inventory",
        "",
        markdown_table(source_inventory, ["variable", "route", "dataset_or_collection_id", "data_format", "historical_coverage", "record_count", "data_size_bytes"]),
        "",
        "## 4. Variable definitions and units",
        "",
        markdown_table(variable_inventory, ["variable", "measurement_definition", "unit", "temporal_sampling_interval_minutes", "aggregation_interval", "sampled_station_count_min", "sampled_station_count_max"]),
        "",
        "Temperature is `DBT 1M F` in degrees Celsius; relative humidity is `RH 1M F` in percent; rainfall is a `TB1 Rainfall 5 Minute Total F` in millimetres; wind speed is a 10-minute mean published at 1-minute resolution in knots; wind direction is the corresponding 10-minute mean in degrees. These are publicly released station-level observations, not claimed raw sensor signals.",
        "",
        "## 5. Historical coverage",
        "",
        markdown_table(variable_inventory, ["variable", "historical_start", "historical_bulk_end", "latest_verified_point_query", "annual_record_count", "annual_data_size_gib"]),
        "",
        "## 6. PM2.5 overlap",
        "",
        markdown_table(overlap, ["comparison", "variable", "overlap_start", "overlap_end", "rows_retained", "rows_lost", "percentage_retained", "fully_supported_existing_rolling_folds"]),
        "",
        "No fold was redesigned. Folds 1-6 are fully inside the bulk common period. Fold 7 crosses the 2024/2025 archive boundary and fold 8 lies in 2025; they require a separately checksummed, rate-limit-aware real-time API backfill or a future official 2025 bulk release.",
        "",
        "## 7. Timestamp semantics",
        "",
        markdown_table(semantics, ["variable", "route", "time_fields", "observation_timestamp_meaning", "aggregation_label", "timezone"]),
        "",
        "**TIMESTAMP SEMANTICS NOT DOCUMENTED.** Official pages document SGT/ISO 8601 and measurement labels, but do not state whether `timestamp` is interval start, interval end or an instant for every variable. Field names alone are not treated as proof.",
        "",
        "## 8. Publication-latency evidence",
        "",
        markdown_table(availability, ["variable", "publication_delay_evidence", "hour_boundary_guarantee", "historical_update_latency_sample_median_minutes", "historical_update_latency_sample_max_minutes", "sample_limit"]),
        "",
        "**WEATHER PUBLICATION LATENCY NOT DOCUMENTED.** The dataset pages say the APIs update every five minutes and readings are automatically published as generated, but they do not guarantee an observation-to-publication delay or availability exactly at an hourly boundary. The archived update fields allow an empirical audit, but the current values above are only one first row per annual dataset and are not a guarantee.",
        "",
        "## 9. Scenario B compatibility",
        "",
        "Scenario B for PM2.5 remains unchanged. Weather Scenario W2 (weather observations through `t-2`) is the conservative primary candidate. W1 (`t-1`) may be retained only as a pre-registered sensitivity after the full distribution of `reading_update_timestamp - timestamp` has been audited. A record-level rule must additionally reject any reading whose recorded update time is after issue time.",
        "",
        "## 10. Station metadata",
        "",
        f"The sparse point samples identified {len(station_inventory)} distinct station IDs. Coordinates were present for every sampled station; elevation was not available in the reviewed sources.",
        "",
        markdown_table(station_inventory.head(20), ["station_id", "station_name", "variables_observed", "latitude", "longitude", "coordinate_versions_sampled", "name_versions_sampled"]),
        "",
        "## 11. Station-history changes",
        "",
        f"Station membership varies across sampled dates and variables. {coordinate_conflicts} repeated station IDs had multiple sampled coordinate pairs, while {name_conflicts} of {len(station_inventory)} IDs had more than one sampled name string. These are sparse-sample findings, not proof of historical stability. The annual archives must be scanned before modelling to establish complete first/last readings, coordinate conflicts, name changes, identifier changes and long station outages.",
        "",
        "## 12. Station-to-region mapping",
        "",
        "No official weather-station-to-air-quality-region membership table or official air-quality-region polygon was found. The deterministic fallback maps each latest verified station coordinate to the nearest of the five official PM2.5 label coordinates returned by the data.gov.sg PM2.5 API. NEA's town/area list is used only for manual consistency review, not to override coordinates based on visual judgement.",
        "",
        markdown_table(mapping.head(25), ["station_id", "station_name", "assigned_region", "distance_to_region_reference_km", "distance_margin_km", "boundary_uncertainty"]),
        "",
        "## 13. Mapping uncertainty",
        "",
        f"{uncertain_count} of {len(mapping)} sampled stations trigger a frozen uncertainty rule (nearest distance over 25 km or first-to-second centroid margin under 3 km). These rows require review before regional aggregation.",
        "",
        markdown_table(uncertainty, ["station_id", "station_name", "assigned_region", "distance_to_region_reference_km", "distance_margin_km", "notes"]),
        "",
        "## 14. Regional aggregation candidates",
        "",
        markdown_table(aggregation, ["variable", "aggregation_rule", "minimum_station_count", "missingness_behaviour", "selection_status"]),
        "",
        "No aggregation was selected from model performance. Ordinary arithmetic averaging of wind-direction degrees is prohibited; use sine/cosine circular components and resultant magnitude.",
        "",
        "## 15. Missingness",
        "",
        markdown_table(sampled_missing),
        "",
        "This is sparse point-sample evidence only. Source nulls, omitted station records, missing timestamps, inserted regularisation rows and insufficient-station aggregates remain separate categories. Observed zero rainfall remains distinct from missing rainfall.",
        "",
        "## 16. Long gaps",
        "",
        "Long-gap counts and durations are **not established** by sparse point samples. A streaming scan of the checksummed annual CSV files is a blocking condition before any weather-enhanced training. The annual dataset pages themselves warn that records may be missing.",
        "",
        "## 17. Invalid or conflicting data",
        "",
        "Sample checks reject non-numeric/non-finite readings, humidity outside 0-100%, negative rainfall or wind speed, and direction outside 0-360 degrees. Extreme but physically possible temperature, rain and wind are not automatically labelled invalid. Coordinate and name version changes are flagged rather than silently reconciled.",
        "",
        "## 18. Retrieval reproducibility",
        "",
        f"Every request endpoint/parameter set, retrieval timestamp, response-header file, body/header checksum, byte count, sampled record count and sampled schema is indexed in `reports/tables/weather_sample_response_inventory.csv`; every completed or excluded audit file is checksummed in `reports/tables/weather_audit_file_inventory.csv`. The immutable bodies and headers are preserved under `{sample_manifest_path.parent.relative_to(ROOT)}`. The annual bulk files were not downloaded during this initial gate because their combined size is approximately {total_gib:.2f} GiB. The public API limits documented by data.gov.sg materially affect a 2025 backfill.",
        "",
        "## 19. Licence",
        "",
        "All reviewed sources are published under the Singapore Open Data Licence. The audit retains official URLs and does not use Kaggle, GitHub mirrors or commercial weather sites as authoritative data.",
        "",
        "## 20. Variable-level decisions",
        "",
        markdown_table(decisions, ["variable", "decision", "approved_date_range", "approved_information_cutoff", "approved_aggregation_rule"]),
        "",
        "## 21. Recommended common modelling period",
        "",
        f"Use `{recommended['overlap_start']}` to `{recommended['overlap_end']}` as the clean candidate common modelling period. The exact source intersection begins at `{common['overlap_start']}`, but the partial 2016 year is excluded from the recommended candidate window to keep annual acquisition and comparison boundaries reproducible. This is a coverage decision, not a performance-selected window. Do not silently discard earlier PM2.5 history; compare PM2.5-only and weather-eligible rows transparently.",
        "",
        "## 22. Expected effect on rolling folds",
        "",
        f"Exactly {int(common['fully_supported_existing_rolling_folds'])} existing rolling folds are fully supported by the common annual archive. No fold is redesigned here. Folds 7-8 remain conditional on a reproducible 2025 acquisition route.",
        "",
        "## 23. RQ1 and RQ3 feasibility",
        "",
        markdown_table(rq),
        "",
        "The questions are not answered by this task. They remain partially testable under the restricted verified period.",
        "",
        "## 24. Risks",
        "",
        "Primary risks are 2016-2024-only bulk coverage, multi-gigabyte ingestion, undocumented exact latency and interval semantics, revision without a revision ledger, station churn, centroid-mapping uncertainty, and incomplete archive-scale missingness evidence.",
        "",
        "## 25. Scope and schedule impact",
        "",
        "Estimated Phase 3.3 preparation is 4-7 working days: 1-2 days for resumable bulk acquisition/checksums, 1-2 days for streaming hourly aggregation and full QC, one day for mapping review, and 1-2 days for leakage tests and fold-compatible feature tables. Storage should budget roughly twice the source size during transformation (about 80-100 GiB transient, reducible with streaming and compressed derived outputs). This remains feasible inside an 11-week project only if all five variables share one ingestion framework and no proxy/deep-learning scope is added.",
        "",
        "## 26. Recommended Phase 3.3 plan",
        "",
        "1. Download only the 2017-2024 approved annual files with immutable checksums and resumable retrieval.\n2. Stream them into audit-only hourly station summaries while retaining timestamps and update timestamps.\n3. Produce complete station lifecycle, duplicate, missingness, gap, unit and latency tables.\n4. Freeze and review the centroid mapping plus uncertainty rows.\n5. Re-run this gate; only then may a weather feature table or model be built.\n6. Treat 2025 API backfill as a separately versioned decision after measuring call volume, rate limits and reproducibility.",
        "",
        "## 27. Non-causal interpretation boundary",
        "",
        "Any later weather feature effect is a model-associated predictive association. It is not emissions mass, a pollution-source share or causal source apportionment.",
        "",
        "## Verified facts",
        "",
        "The official sources, identifiers, units, sampled schemas, station coordinates, annual sizes/counts, SGT format and common overlap above are evidence-backed.",
        "",
        "## Evidence-backed recommendations",
        "",
        "Use the restricted common period, W2 information cutoff, record-level update-time filtering, deterministic centroid mapping with uncertainty flags, and circular wind aggregation.",
        "",
        "## Assumptions",
        "",
        "Nearest official label centroid is a fallback approximation to region membership. W2 is a conservative engineering assumption, not an official latency statement.",
        "",
        "## Unresolved questions",
        "",
        "Full missingness/long-gap distributions, complete station lifecycle, 2025 bulk reproducibility, interval boundary semantics and guaranteed publication latency remain unresolved.",
        "",
        "## Implementation consequences",
        "",
        "Do not train weather models. Proceed only with immutable bulk acquisition and full QC, then rerun the gate.",
        "",
        "## Decision table",
        "",
        "| Decision | Evidence | Alternative rejected | Risk | Implementation consequence |",
        "|---|---|---|---|---|",
        "| Conditional weather-data route | Five official collections/APIs and restricted overlap | Current-only API forwarding | Missingness/latency/mapping uncertainty | Bulk QC required before modelling |",
        "| W2 primary cutoff | Five-minute publication statement but no guaranteed latency | Assume zero latency or choose by validation score | Conservative loss of recency | Weather features no newer than t-2 |",
        "| Nearest-centroid fallback | Official coordinates; no official polygon/membership table found | Visual/manual assignment | Boundary ambiguity | Freeze mapping and review flagged rows |",
        "| No model training now | Gate requirements not fully met | Proceed on sparse samples | Leakage and selection bias | Stop after gate verdict |",
        "",
        f"Immutable PM2.5 raw checksum verified without reading values: `{raw_sha256}`.",
    ]
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")

    gate = REPORTS / "weather_data_gate_review.md"
    gate_lines = [
        "# Phase 3.2 Weather Data Gate Review",
        "",
        "## Overall verdict: CONDITIONAL GO",
        "",
        "All five variables are **CONDITIONALLY APPROVED** for a restricted, pre-modelling bulk-ingestion and quality-control subphase. Weather-enhanced model training is not approved yet.",
        "",
        markdown_table(decisions, ["variable", "decision", "approved_date_range", "approved_information_cutoff", "restrictions"]),
        "",
        "## Gate conditions",
        "",
        "- Download and checksum the approved annual files.\n- Complete archive-scale missingness, duplicates, long gaps, station lifecycle and latency audits.\n- Freeze/review station mappings and uncertainty.\n- Preserve Scenario B and use W2 until a stronger availability rule is evidenced.\n- Do not train, tune, explain or evaluate weather models before the repeated gate passes.",
        "",
        "## Phase 3.3 decision",
        "",
        "**Approved only for data ingestion and QC preparation; not approved for weather feature generation or model training.**",
    ]
    gate.write_text("\n".join(gate_lines) + "\n", encoding="utf-8")
    return report, gate


def main() -> int:
    args = parse_args()
    config = load_json_config(CONFIG_PATH)
    assert_weather_config(config)
    splits = load_json_config(SPLITS_PATH)
    if splits["split_version"] != config["pm25_controls"]["active_split_version"]:
        raise ValueError("Weather gate is not using corrected Phase 2 v2 splits")
    if splits["final_holdout"]["evaluated_in_phase2"]:
        raise ValueError("Final holdout is not sealed")

    raw_path = ROOT / config["pm25_controls"]["immutable_raw_path"]
    raw_hash_before = sha256_file(raw_path)
    if raw_hash_before != config["pm25_controls"]["immutable_raw_sha256"]:
        raise ValueError("Immutable PM2.5 checksum changed; refusing weather audit")

    if args.acquire:
        sample_manifest_path = acquire_official_weather_samples(ROOT, config, args.snapshot_id)
    else:
        sample_manifest_path = args.sample_manifest or latest_sample_manifest()
    sample_manifest_path = sample_manifest_path.resolve()
    manifest = load_sample_manifest(ROOT, sample_manifest_path)

    entries = manifest["entries"]
    sample_response_inventory = build_sample_response_inventory(entries)
    audit_file_inventory = build_audit_file_inventory(sample_manifest_path)
    collection_entries = {entry["variable"]: entry for entry in entries if entry["kind"] == "collection_metadata"}
    first_entries = {
        (entry["variable"], entry["dataset_id"]): entry
        for entry in entries
        if entry["kind"] == "annual_dataset_first_row"
    }
    last_entries = {entry["variable"]: entry for entry in entries if entry["kind"] == "annual_dataset_last_row"}
    point_entries = [entry for entry in entries if entry["kind"] == "realtime_point_sample"]
    daily_entries = {entry["variable"]: entry for entry in entries if entry["kind"] == "realtime_daily_page_sample"}

    station_events, observation_events = exact_point_rows(point_entries, config)
    station_inventory, mapping, uncertainty, missingness = build_station_tables(
        station_events, observation_events, config
    )
    source_inventory, variable_inventory, coverage, overlap, ranges = build_source_and_coverage_tables(
        config,
        collection_entries,
        first_entries,
        last_entries,
        point_entries,
        daily_entries,
        splits,
    )
    semantics, availability = build_semantics_and_availability(variable_inventory)
    aggregation = build_aggregation_candidates()
    decisions, rq = build_gate_and_rq_tables(overlap)

    TABLES.mkdir(parents=True, exist_ok=True)
    outputs: dict[str, Path] = {
        "source_inventory": TABLES / "weather_source_inventory.csv",
        "sample_response_inventory": TABLES / "weather_sample_response_inventory.csv",
        "audit_file_inventory": TABLES / "weather_audit_file_inventory.csv",
        "variable_inventory": TABLES / "weather_variable_inventory.csv",
        "station_inventory": TABLES / "weather_station_inventory.csv",
        "temporal_coverage": TABLES / "weather_temporal_coverage.csv",
        "pm25_overlap": TABLES / "weather_pm25_overlap.csv",
        "missingness": TABLES / "weather_missingness.csv",
        "timestamp_semantics": TABLES / "weather_timestamp_semantics.csv",
        "publication_availability": TABLES / "weather_publication_availability.csv",
        "station_region_mapping": TABLES / "weather_station_region_mapping.csv",
        "mapping_uncertainty": TABLES / "weather_mapping_uncertainty.csv",
        "aggregation_candidates": TABLES / "weather_aggregation_candidates.csv",
        "variable_gate_decisions": TABLES / "weather_variable_gate_decisions.csv",
        "rq_impact": TABLES / "weather_rq_impact.csv",
    }
    frames = {
        "source_inventory": source_inventory,
        "sample_response_inventory": sample_response_inventory,
        "audit_file_inventory": audit_file_inventory,
        "variable_inventory": variable_inventory,
        "station_inventory": station_inventory,
        "temporal_coverage": coverage,
        "pm25_overlap": overlap,
        "missingness": missingness,
        "timestamp_semantics": semantics,
        "publication_availability": availability,
        "station_region_mapping": mapping,
        "mapping_uncertainty": uncertainty,
        "aggregation_candidates": aggregation,
        "variable_gate_decisions": decisions,
        "rq_impact": rq,
    }
    for name, frame in frames.items():
        frame.to_csv(outputs[name], index=False, lineterminator="\n")

    figure_paths = write_figures(mapping, variable_inventory, missingness, config)
    report_path, gate_path = write_reports(
        source_inventory,
        variable_inventory,
        station_inventory,
        coverage,
        overlap,
        missingness,
        semantics,
        availability,
        mapping,
        uncertainty,
        aggregation,
        decisions,
        rq,
        sample_manifest_path,
        raw_hash_before,
    )
    outputs.update({"feasibility_report": report_path, "gate_review": gate_path})
    outputs.update(figure_paths)

    raw_hash_after = sha256_file(raw_path)
    if raw_hash_after != raw_hash_before:
        raise ValueError("Immutable PM2.5 checksum changed during weather audit")
    manifest_payload = {
        "audit_version": config["audit_version"],
        "overall_verdict": "CONDITIONAL GO",
        "phase3_3_data_ingestion_qc_approved": True,
        "phase3_3_weather_feature_or_model_training_approved": False,
        "sample_manifest_path": str(sample_manifest_path.relative_to(ROOT)),
        "sample_manifest_sha256": sha256_file(sample_manifest_path),
        "official_responses_preserved": len(entries),
        "annual_archives_downloaded": 0,
        "full_archive_missingness_audit_complete": False,
        "weather_model_training_performed": False,
        "shap_performed": False,
        "streamlit_work_performed": False,
        "final_holdout_pm25_values_requested": False,
        "final_holdout_evaluated": False,
        "raw_pm25_sha256_before": raw_hash_before,
        "raw_pm25_sha256_after": raw_hash_after,
        "active_split_version": splits["split_version"],
        "primary_pm25_scenario": config["pm25_controls"]["primary_information_scenario"],
        "recommended_weather_scenario": "W2",
        "recommended_common_period": {
            "start": RECOMMENDED_COMMON_START.isoformat(),
            "end": RECOMMENDED_COMMON_END.isoformat(),
        },
        "thresholds": config["feasibility_thresholds"],
        "variable_decisions": decisions.to_dict(orient="records"),
        "coverage_ranges": {
            variable: {"start": start.isoformat(), "end": end.isoformat()}
            for variable, (start, end) in ranges.items()
        },
        "output_paths": {name: str(path.relative_to(ROOT)) for name, path in outputs.items()},
        "output_sha256": {name: sha256_file(path) for name, path in outputs.items()},
        "blocking_conditions_before_model_training": [
            "checksummed bulk annual acquisition",
            "complete missingness and long-gap audit",
            "complete station lifecycle and coordinate-history audit",
            "mapping uncertainty review",
            "full publication-latency distribution audit",
            "repeated Phase 3.2 gate",
        ],
    }
    write_json(OUTPUT_MANIFEST, manifest_payload)
    print(f"Weather gate verdict: {manifest_payload['overall_verdict']}")
    print(f"Sample manifest: {sample_manifest_path}")
    print(f"Audit manifest: {OUTPUT_MANIFEST}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

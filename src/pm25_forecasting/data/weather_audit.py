"""Official weather-source feasibility audit helpers for Phase 3.2.

The module deliberately keeps audit samples outside active modelling paths and
does not load PM2.5 values. It supports source acquisition, metadata parsing,
sample-based station/missingness diagnostics and deterministic centroid mapping.
"""

from __future__ import annotations

import hashlib
import json
import math
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pandas as pd

SGT = ZoneInfo("Asia/Singapore")
WEATHER_VARIABLES = (
    "air_temperature",
    "relative_humidity",
    "rainfall",
    "wind_speed",
    "wind_direction",
)
ACTIVE_MODELLING_PARTS = {"raw", "interim", "processed", "sample"}


@dataclass(frozen=True)
class MappingResult:
    """Nearest-centroid mapping and its uncertainty diagnostics."""

    region: str
    distance_km: float
    second_distance_km: float
    margin_km: float
    uncertain: bool
    reasons: tuple[str, ...]


def sha256_file(path: Path) -> str:
    """Return the SHA-256 checksum of a file without modifying it."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def assert_weather_config(config: dict[str, Any]) -> None:
    """Validate the Phase 3.2 weather source configuration."""
    if set(config.get("variables", {})) != set(WEATHER_VARIABLES):
        raise ValueError("Weather config must define exactly the five required variables")
    if not config.get("feasibility_thresholds", {}).get("frozen_before_data_review"):
        raise ValueError("Feasibility thresholds must be frozen before source review")

    collection_ids: list[int] = []
    dataset_ids: list[str] = []
    api_paths: list[str] = []
    for variable in WEATHER_VARIABLES:
        source = config["variables"][variable]
        collection_ids.append(int(source["historical_collection_id"]))
        dataset_ids.append(str(source["realtime_dataset_id"]))
        api_paths.append(str(source["api_path"]))
        if not source["expected_unit"]:
            raise ValueError(f"Missing expected unit for {variable}")
        if int(source["native_interval_minutes"]) not in {1, 5}:
            raise ValueError(f"Unsupported native interval for {variable}")
    for label, values in {
        "collection ids": collection_ids,
        "real-time dataset ids": dataset_ids,
        "API paths": api_paths,
    }.items():
        if len(values) != len(set(values)):
            raise ValueError(f"Weather config contains duplicate {label}")


def assert_audit_sample_path(path: Path, project_root: Path) -> None:
    """Reject any audit sample path that could enter active modelling data."""
    resolved = path.resolve()
    audit_root = (project_root / "data" / "audit" / "weather_samples").resolve()
    if resolved != audit_root and audit_root not in resolved.parents:
        raise ValueError(f"Weather audit sample must remain under {audit_root}")
    relative = resolved.relative_to((project_root / "data").resolve())
    if relative.parts and relative.parts[0] in ACTIVE_MODELLING_PARTS:
        raise ValueError("Weather audit sample path overlaps an active modelling path")


def _safe_name(value: str) -> str:
    return value.replace(":", "").replace("+", "plus").replace("-", "")


def _write_new(path: Path, payload: bytes) -> None:
    if path.exists():
        raise FileExistsError(f"Audit evidence is immutable and already exists: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)


def _fetch(
    url: str,
    body_path: Path,
    headers_path: Path,
    *,
    attempts: int = 4,
) -> dict[str, Any]:
    """Fetch and immutably preserve one official response and its headers."""
    last_error: Exception | None = None
    for attempt in range(attempts):
        request = urllib.request.Request(
            url,
            headers={"Accept": "application/json", "User-Agent": "pm25-weather-audit/1.0"},
        )
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                body = response.read()
                headers = {key: value for key, value in response.headers.items()}
                status = int(response.status)
            _write_new(body_path, body)
            header_payload = {
                "url": url,
                "status": status,
                "retrieved_at_sgt": datetime.now(tz=SGT).isoformat(timespec="seconds"),
                "headers": headers,
            }
            _write_new(
                headers_path,
                (json.dumps(header_payload, indent=2, sort_keys=True) + "\n").encode(),
            )
            return {
                **header_payload,
                "body_path": str(body_path),
                "headers_path": str(headers_path),
                "body_bytes": len(body),
                "body_sha256": hashlib.sha256(body).hexdigest(),
            }
        except urllib.error.HTTPError as error:
            last_error = error
            if error.code != 429 or attempt == attempts - 1:
                raise
            time.sleep(10 * (attempt + 1))
        except urllib.error.URLError as error:
            last_error = error
            if attempt == attempts - 1:
                raise
            time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"Official source retrieval failed: {last_error}")


def _json_body(entry: dict[str, Any]) -> dict[str, Any]:
    return json.loads(Path(entry["body_path"]).read_text(encoding="utf-8"))


def acquire_official_weather_samples(
    project_root: Path,
    config: dict[str, Any],
    snapshot_id: str | None = None,
) -> Path:
    """Acquire metadata and small representative official weather samples.

    No annual CSV archive is downloaded. Each response is stored under a new,
    timestamped audit-only directory with its URL, headers and checksum.
    """
    assert_weather_config(config)
    snapshot_id = snapshot_id or datetime.now(tz=SGT).strftime("%Y%m%dT%H%M%S%z")
    sample_dir = project_root / "data" / "audit" / "weather_samples" / snapshot_id
    assert_audit_sample_path(sample_dir, project_root)
    if sample_dir.exists():
        raise FileExistsError(f"Weather audit snapshot already exists: {sample_dir}")
    sample_dir.mkdir(parents=True)

    entries: list[dict[str, Any]] = []
    collection_payloads: dict[str, dict[str, Any]] = {}
    templates = config["official_endpoints"]
    for variable in WEATHER_VARIABLES:
        source = config["variables"][variable]
        collection_id = int(source["historical_collection_id"])
        url = templates["collection_metadata_template"].format(collection_id=collection_id)
        stem = f"collection_{collection_id}_metadata"
        entry = _fetch(url, sample_dir / f"{stem}.json", sample_dir / f"{stem}.headers.json")
        entry.update({"kind": "collection_metadata", "variable": variable})
        entries.append(entry)
        payload = _json_body(entry)
        collection_payloads[variable] = payload
        time.sleep(0.4)

    for variable in WEATHER_VARIABLES:
        metadata = collection_payloads[variable].get("data", {})
        datasets = metadata.get("datasetMetadata", [])
        if not datasets:
            raise ValueError(f"Collection metadata returned no annual datasets for {variable}")
        for index, dataset in enumerate(datasets):
            dataset_id = str(dataset["datasetId"])
            query = urllib.parse.urlencode(
                {
                    "resource_id": dataset_id,
                    "limit": 1,
                    "offset": 0,
                    "sort": "timestamp",
                }
            )
            url = f"{templates['datastore_search']}?{query}"
            stem = f"dataset_{dataset_id}_first"
            entry = _fetch(
                url,
                sample_dir / f"{stem}.json",
                sample_dir / f"{stem}.headers.json",
            )
            entry.update(
                {
                    "kind": "annual_dataset_first_row",
                    "variable": variable,
                    "dataset_id": dataset_id,
                }
            )
            entries.append(entry)
            time.sleep(2.55)

            if index == len(datasets) - 1:
                last_query = urllib.parse.urlencode(
                    {
                        "resource_id": dataset_id,
                        "limit": 1,
                        "offset": 0,
                        "sort": "timestamp desc",
                    }
                )
                last_url = f"{templates['datastore_search']}?{last_query}"
                last_stem = f"dataset_{dataset_id}_last"
                last_entry = _fetch(
                    last_url,
                    sample_dir / f"{last_stem}.json",
                    sample_dir / f"{last_stem}.headers.json",
                )
                last_entry.update(
                    {
                        "kind": "annual_dataset_last_row",
                        "variable": variable,
                        "dataset_id": dataset_id,
                    }
                )
                entries.append(last_entry)
                time.sleep(2.55)
        print(f"Preserved collection and annual metadata/count samples for {variable}", flush=True)

    for variable in WEATHER_VARIABLES:
        source = config["variables"][variable]
        base = templates["realtime_template"].format(api_path=source["api_path"])
        for timestamp in config["sample_timestamps_sgt"]:
            url = f"{base}?{urllib.parse.urlencode({'date': timestamp})}"
            stem = f"realtime_{variable}_{_safe_name(timestamp)}"
            entry = _fetch(
                url,
                sample_dir / f"{stem}.json",
                sample_dir / f"{stem}.headers.json",
            )
            entry.update(
                {
                    "kind": "realtime_point_sample",
                    "variable": variable,
                    "requested_timestamp_sgt": timestamp,
                }
            )
            entries.append(entry)
            time.sleep(1.75)

        daily_url = f"{base}?{urllib.parse.urlencode({'date': '2024-01-01'})}"
        daily_stem = f"realtime_{variable}_20240101_page1"
        daily_entry = _fetch(
            daily_url,
            sample_dir / f"{daily_stem}.json",
            sample_dir / f"{daily_stem}.headers.json",
        )
        daily_entry.update(
            {"kind": "realtime_daily_page_sample", "variable": variable}
        )
        entries.append(daily_entry)
        time.sleep(1.75)
        print(f"Preserved multi-year real-time API samples for {variable}", flush=True)

    pm25_url = config["official_pm25_region_centroids"]["source_url"]
    pm25_entry = _fetch(
        pm25_url,
        sample_dir / "pm25_region_metadata_20240101.json",
        sample_dir / "pm25_region_metadata_20240101.headers.json",
    )
    pm25_entry.update(
        {
            "kind": "pm25_region_metadata_pre_holdout",
            "requested_timestamp_sgt": "2024-01-01T00:00:00",
            "final_holdout_values_requested": False,
        }
    )
    entries.append(pm25_entry)

    for entry in entries:
        entry["body_path"] = str(Path(entry["body_path"]).relative_to(project_root))
        entry["headers_path"] = str(Path(entry["headers_path"]).relative_to(project_root))
    manifest = {
        "audit_version": config["audit_version"],
        "snapshot_id": snapshot_id,
        "created_at_sgt": datetime.now(tz=SGT).isoformat(timespec="seconds"),
        "sample_scope": "Metadata, one-row catalogue queries, exact-time point samples and one first daily API page only; no annual archive downloaded.",
        "active_modelling_data": False,
        "final_holdout_pm25_values_requested": False,
        "entries": entries,
    }
    manifest_path = sample_dir / "sample_manifest.json"
    _write_new(
        manifest_path,
        (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode(),
    )
    return manifest_path


def load_sample_manifest(project_root: Path, manifest_path: Path) -> dict[str, Any]:
    """Load a sample manifest and resolve its evidence paths."""
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("active_modelling_data") is not False:
        raise ValueError("Weather audit manifest is not marked audit-only")
    if manifest.get("final_holdout_pm25_values_requested") is not False:
        raise ValueError("Weather audit manifest requested sealed PM2.5 values")
    for entry in manifest["entries"]:
        entry["body_path"] = str(project_root / entry["body_path"])
        entry["headers_path"] = str(project_root / entry["headers_path"])
    return manifest


def haversine_km(latitude_a: float, longitude_a: float, latitude_b: float, longitude_b: float) -> float:
    """Return great-circle distance in kilometres."""
    radius = 6371.0088
    lat_a = math.radians(latitude_a)
    lat_b = math.radians(latitude_b)
    delta_lat = lat_b - lat_a
    delta_lon = math.radians(longitude_b - longitude_a)
    term = math.sin(delta_lat / 2) ** 2 + math.cos(lat_a) * math.cos(lat_b) * math.sin(
        delta_lon / 2
    ) ** 2
    return 2 * radius * math.asin(math.sqrt(term))


def map_to_nearest_region(
    latitude: float,
    longitude: float,
    centroids: dict[str, dict[str, float]],
    maximum_distance_km: float,
    minimum_margin_km: float,
) -> MappingResult:
    """Map a coordinate to the nearest official PM2.5 label centroid."""
    distances = sorted(
        (
            (
                region,
                haversine_km(
                    latitude,
                    longitude,
                    float(point["latitude"]),
                    float(point["longitude"]),
                ),
            )
            for region, point in centroids.items()
        ),
        key=lambda item: (item[1], item[0]),
    )
    region, distance = distances[0]
    second = distances[1][1]
    margin = second - distance
    reasons: list[str] = []
    if distance > maximum_distance_km:
        reasons.append("nearest_centroid_farther_than_threshold")
    if margin < minimum_margin_km:
        reasons.append("nearest_second_centroid_margin_below_threshold")
    return MappingResult(region, distance, second, margin, bool(reasons), tuple(reasons))


def validate_coordinate(latitude: float, longitude: float, bounds: dict[str, float]) -> bool:
    """Return whether a station coordinate is within frozen Singapore audit bounds."""
    return bool(
        bounds["latitude_min"] <= latitude <= bounds["latitude_max"]
        and bounds["longitude_min"] <= longitude <= bounds["longitude_max"]
    )


def classify_value(variable: str, value: Any) -> str:
    """Classify source values without treating unusual valid weather as invalid."""
    if value is None or value is pd.NA:
        return "source_null"
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return "non_numeric"
    if not math.isfinite(numeric):
        return "non_finite"
    if variable == "relative_humidity" and not 0 <= numeric <= 100:
        return "outside_official_scale"
    if variable in {"rainfall", "wind_speed"} and numeric < 0:
        return "physically_unsupported_negative"
    if variable == "wind_direction" and not 0 <= numeric <= 360:
        return "outside_degree_scale"
    return "observed_valid"


def parse_sgt_timestamp(value: str) -> pd.Timestamp:
    """Parse a timestamp and require the explicit Singapore UTC offset."""
    parsed = pd.Timestamp(value)
    if parsed.tzinfo is None or parsed.utcoffset() != pd.Timedelta(hours=8):
        raise ValueError(f"Timestamp is not explicit SGT (+08:00): {value}")
    return parsed


def hourly_overlap_rows(start: pd.Timestamp, end: pd.Timestamp) -> int:
    """Return inclusive hourly rows between two aligned boundaries."""
    if end < start:
        return 0
    if start.minute or start.second or end.minute or end.second:
        raise ValueError("Overlap boundaries must be aligned to exact hours")
    return int((end - start) / pd.Timedelta(hours=1)) + 1


def annual_result(payload: dict[str, Any]) -> dict[str, Any]:
    """Normalise legacy datastore response fields."""
    if not payload.get("success"):
        raise ValueError("Annual datastore sample returned success=false")
    result = payload.get("result", {})
    records = result.get("records", [])
    fields = [field.get("id") for field in result.get("fields", [])]
    return {
        "total": int(result.get("total") or result.get("count") or len(records)),
        "records": records,
        "fields": [field for field in fields if field],
    }


def realtime_result(payload: dict[str, Any]) -> dict[str, Any]:
    """Validate and return one real-time weather response data object."""
    if int(payload.get("code", -1)) != 0:
        raise ValueError(f"Real-time sample failed: {payload.get('errorMsg')}")
    data = payload.get("data")
    if not isinstance(data, dict):
        raise ValueError("Real-time sample does not contain a data object")
    return data

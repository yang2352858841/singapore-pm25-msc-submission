"""Leakage-safe Phase 3.3B-1 weather feature construction.

Raw archives are streamed year by year.  Native records are filtered as they
would have been known at the corresponding historical forecast issue time,
then aggregated to station-hours and finally to the frozen five-region grid.
No model is trained by this module.
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from pm25_forecasting.data.weather_asof import resolve_station_observation_asof

REGIONS = ("north", "south", "east", "west", "central")
APPROVED_VARIABLES = ("air_temperature", "relative_humidity", "wind_speed", "wind_direction")
VALUE_FEATURES = {
    "air_temperature": ("weather_air_temperature_latest_completed_hour_deg_c",),
    "relative_humidity": ("weather_relative_humidity_latest_completed_hour_pct",),
    "wind_speed": ("weather_wind_speed_latest_completed_hour_knots",),
    "wind_direction": (
        "weather_wind_direction_latest_completed_hour_sin",
        "weather_wind_direction_latest_completed_hour_cos",
        "weather_wind_direction_latest_completed_hour_resultant_magnitude",
    ),
}
VARIABLE_PREFIX = {
    "air_temperature": "weather_air_temperature",
    "relative_humidity": "weather_relative_humidity",
    "wind_speed": "weather_wind_speed",
    "wind_direction": "weather_wind_direction",
}


def sha256_file(path: Path, chunk_bytes: int = 8 * 1024 * 1024) -> str:
    """Hash a file without loading it into memory."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while block := handle.read(chunk_bytes):
            digest.update(block)
    return digest.hexdigest()


def canonical_feature_list_hash(feature_names: list[str]) -> str:
    """Hash an ordered feature list using the frozen compact JSON encoding."""
    payload = json.dumps(feature_names, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def clean_weather_value(variable: str, value: Any) -> tuple[float, bool, str]:
    """Apply the frozen analytical cleaning rule without modifying raw data."""
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return math.nan, True, "non_numeric"
    if not math.isfinite(numeric):
        return math.nan, True, "non_finite"
    if variable == "relative_humidity" and not 0 <= numeric <= 100:
        return math.nan, True, "outside_0_100"
    if variable == "wind_speed" and numeric < 0:
        return math.nan, True, "negative_wind_speed"
    if variable == "wind_direction" and not 0 <= numeric <= 360:
        return math.nan, True, "outside_0_360"
    return numeric, False, "valid"


def classify_actual_coverage(percentages_by_region: dict[str, float]) -> str:
    """Apply the predeclared 80%/60% engineering thresholds."""
    if set(percentages_by_region) != set(REGIONS):
        raise ValueError("Coverage classification requires exactly the five frozen regions")
    minimum = min(percentages_by_region.values())
    if minimum >= 80.0:
        return "ELIGIBLE FOR PRIMARY WEATHER FEATURE GROUP"
    if minimum >= 60.0:
        return "CONDITIONALLY ELIGIBLE WITH NAN AND EXPLICIT MISSINGNESS FLAGS"
    return "SENSITIVITY-ONLY OR REJECTED FROM PRIMARY GROUP"


def feature_group_columns(approved_after_coverage: list[str]) -> dict[str, list[str]]:
    """Return weather-only additions for each frozen Phase 3.3B feature group."""
    flags = []
    for variable in APPROVED_VARIABLES:
        prefix = VARIABLE_PREFIX[variable]
        flags.extend(
            [
                f"{prefix}_native_valid_reading_count",
                f"{prefix}_valid_station_count",
                f"{prefix}_missing_flag",
                f"{prefix}_invalid_value_flag",
                f"{prefix}_update_time_failure_flag",
                f"{prefix}_duplicate_conflict_flag",
                f"{prefix}_insufficient_station_count_flag",
            ]
        )
    groups = {
        "FG0_PM25": [],
        "FG_FLAGS_ONLY": flags,
        "FG_TEMP_HUMIDITY": [
            *VALUE_FEATURES["air_temperature"],
            *VALUE_FEATURES["relative_humidity"],
            *[name for name in flags if "air_temperature" in name or "relative_humidity" in name],
        ],
        "FG_WIND": [
            *VALUE_FEATURES["wind_speed"],
            *VALUE_FEATURES["wind_direction"],
            *[name for name in flags if "wind_speed" in name or "wind_direction" in name],
        ],
        "FG_ALL_APPROVED_WEATHER": [],
        "FG_RAIN_DOC_ONLY": [],
    }
    for variable in approved_after_coverage:
        groups["FG_ALL_APPROVED_WEATHER"].extend(VALUE_FEATURES[variable])
        groups["FG_ALL_APPROVED_WEATHER"].extend(
            name for name in flags if VARIABLE_PREFIX[variable] in name
        )
    return groups


def _mapping(project_root: Path, relative_path: str) -> tuple[dict[str, str], dict[str, bool]]:
    mapping = pd.read_csv(project_root / relative_path, dtype={"station_id": "string"})
    if mapping["station_id"].duplicated().any():
        raise ValueError("Frozen station mapping contains duplicate station IDs")
    regions = dict(zip(mapping["station_id"], mapping["assigned_region"], strict=True))
    uncertainty = dict(
        zip(
            mapping["station_id"],
            mapping["high_uncertainty_exclusion"].astype(bool),
            strict=True,
        )
    )
    return regions, uncertainty


def _conflict_records(
    project_root: Path,
    relative_path: str,
    variable: str,
    year: int,
) -> tuple[set[str], pd.DataFrame, list[dict[str, Any]]]:
    table = pd.read_csv(project_root / relative_path, dtype="string", keep_default_na=False)
    subset = table[(table["variable"] == variable) & (table["year"].astype(int) == year)]
    keys: set[str] = set()
    selected: list[dict[str, Any]] = []
    audit: list[dict[str, Any]] = []
    for row in subset.to_dict(orient="records"):
        observation = pd.Timestamp(row["observation_timestamp"])
        issue = observation.floor("h") + pd.Timedelta(hours=3)
        values = json.loads(row["competing_values"])
        updates = json.loads(row["competing_reading_update_timestamps"])
        candidates = [
            {
                "observation_time": observation,
                "reading_update_timestamp": update,
                "value": value,
            }
            for value, update in zip(values, updates, strict=True)
        ]
        resolution = resolve_station_observation_asof(candidates, issue)
        raw_timestamp_key = row["observation_timestamp"]
        keys.add(f"{row['station_id']}|{raw_timestamp_key}")
        # Archives sometimes render :59 and sometimes :00; parsed equality is the
        # controlling key, so retain an additional normalised ISO key.
        keys.add(f"{row['station_id']}|{observation.isoformat()}")
        if resolution.selected_value is not None:
            selected.append(
                {
                    "station_id": row["station_id"],
                    "observation_time": observation,
                    "update_time": resolution.selected_update_timestamp,
                    "value_raw": resolution.selected_value,
                    "duplicate_conflict_flag": resolution.duplicate_conflict_flag,
                    "unavailable_as_of_issue_flag": resolution.unavailable_as_of_issue_flag,
                }
            )
        audit.append(
            {
                "variable": variable,
                "station_id": row["station_id"],
                "assigned_region": row["assigned_region"],
                "observation_timestamp": observation.isoformat(),
                "issue_time": issue.isoformat(),
                "candidate_count": resolution.candidate_count,
                "static_qc_selected_value": row["selected_value"],
                "asof_selected_value": resolution.selected_value,
                "asof_selected_update_timestamp": (
                    resolution.selected_update_timestamp.isoformat()
                    if resolution.selected_update_timestamp is not None
                    else ""
                ),
                "asof_status": resolution.status,
                "duplicate_conflict_flag": resolution.duplicate_conflict_flag,
                "unavailable_as_of_issue_flag": resolution.unavailable_as_of_issue_flag,
                "post_issue_corrections_rejected": resolution.rejected_post_issue_count,
                "invalid_update_candidates_rejected": resolution.invalid_update_count,
                "physical_row_order_used": False,
            }
        )
    return keys, pd.DataFrame(selected), audit


def _load_native_year(
    path: Path,
    variable: str,
    year: int,
    station_regions: dict[str, str],
    conflict_keys: set[str],
    selected_conflicts: pd.DataFrame,
    *,
    chunk_size: int,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    usecols = [
        "timestamp",
        "station_id",
        "location_longitude",
        "location_latitude",
        "reading_update_timestamp",
        "reading_value",
    ]
    eligible_parts: list[pd.DataFrame] = []
    anomaly_parts: list[pd.DataFrame] = []
    for chunk in pd.read_csv(
        path,
        usecols=usecols,
        dtype="string",
        chunksize=chunk_size,
        keep_default_na=False,
    ):
        observation = pd.to_datetime(chunk["timestamp"], utc=True, errors="coerce").dt.tz_convert(
            "Asia/Singapore"
        )
        update = pd.to_datetime(
            chunk["reading_update_timestamp"], utc=True, errors="coerce"
        ).dt.tz_convert("Asia/Singapore")
        hour_start = observation.dt.floor("h")
        issue_time = hour_start + pd.Timedelta(hours=3)
        region = chunk["station_id"].map(station_regions)
        key = chunk["station_id"].astype(str) + "|" + chunk["timestamp"].astype(str)
        is_known_conflict = key.isin(conflict_keys)
        valid_timestamp = observation.notna() & region.notna()
        negative_update = update.notna() & observation.notna() & (update < observation)
        late_update = update.notna() & (update > issue_time)
        invalid_update = update.isna() | negative_update | late_update
        hour_eligible = (hour_start + pd.Timedelta(hours=1)) <= (
            issue_time - pd.Timedelta(hours=2)
        )
        observation_eligible = observation <= issue_time - pd.Timedelta(hours=2)

        anomaly = pd.DataFrame(
            {
                "station_id": chunk["station_id"],
                "assigned_region": region,
                "weather_hour_start": hour_start,
                "update_time_failure_count": invalid_update.astype("int16"),
                "unavailable_as_of_issue_count": invalid_update.astype("int16"),
                "duplicate_conflict_count": np.zeros(len(chunk), dtype="int16"),
            }
        )
        anomaly = anomaly[valid_timestamp & ~is_known_conflict]
        if not anomaly.empty:
            anomaly_parts.append(
                anomaly.groupby(
                    ["station_id", "assigned_region", "weather_hour_start"],
                    observed=True,
                    as_index=False,
                )[[
                    "update_time_failure_count",
                    "unavailable_as_of_issue_count",
                    "duplicate_conflict_count",
                ]].sum()
            )

        available = (
            valid_timestamp
            & ~is_known_conflict
            & ~invalid_update
            & hour_eligible
            & observation_eligible
        )
        if not available.any():
            continue
        values = pd.to_numeric(chunk.loc[available, "reading_value"], errors="coerce")
        value_array = values.to_numpy(dtype=float)
        if variable == "relative_humidity":
            invalid_value = ~np.isfinite(value_array) | (value_array < 0) | (value_array > 100)
        elif variable == "wind_speed":
            invalid_value = ~np.isfinite(value_array) | (value_array < 0)
        elif variable == "wind_direction":
            invalid_value = ~np.isfinite(value_array) | (value_array < 0) | (value_array > 360)
        else:
            invalid_value = ~np.isfinite(value_array)
        value_array[invalid_value] = np.nan
        part = pd.DataFrame(
            {
                "station_id": chunk.loc[available, "station_id"].astype("string").to_numpy(),
                "assigned_region": region.loc[available].astype("string").to_numpy(),
                "observation_time": observation.loc[available].to_numpy(),
                "update_time": update.loc[available].to_numpy(),
                "weather_hour_start": hour_start.loc[available].to_numpy(),
                "value": value_array.astype("float32"),
                "invalid_value_flag": invalid_value,
                "latitude": pd.to_numeric(
                    chunk.loc[available, "location_latitude"], errors="coerce"
                ).to_numpy(dtype="float32"),
                "longitude": pd.to_numeric(
                    chunk.loc[available, "location_longitude"], errors="coerce"
                ).to_numpy(dtype="float32"),
                "duplicate_conflict_flag": np.zeros(int(available.sum()), dtype=bool),
            }
        )
        eligible_parts.append(part)

    if not selected_conflicts.empty:
        conflict = selected_conflicts.copy()
        conflict["assigned_region"] = conflict["station_id"].map(station_regions)
        conflict["weather_hour_start"] = conflict["observation_time"].dt.floor("h")
        conflict["value"] = pd.to_numeric(conflict.pop("value_raw"), errors="coerce")
        conflict["invalid_value_flag"] = False
        conflict["latitude"] = np.nan
        conflict["longitude"] = np.nan
        conflict["duplicate_conflict_flag"] = conflict["duplicate_conflict_flag"].astype(bool)
        eligible_parts.append(
            conflict[
                [
                    "station_id",
                    "assigned_region",
                    "observation_time",
                    "update_time",
                    "weather_hour_start",
                    "value",
                    "invalid_value_flag",
                    "latitude",
                    "longitude",
                    "duplicate_conflict_flag",
                ]
            ]
        )

    eligible = pd.concat(eligible_parts, ignore_index=True) if eligible_parts else pd.DataFrame()
    anomalies = pd.concat(anomaly_parts, ignore_index=True) if anomaly_parts else pd.DataFrame()
    if not anomalies.empty:
        anomalies = anomalies.groupby(
            ["station_id", "assigned_region", "weather_hour_start"],
            observed=True,
            as_index=False,
        )[[
            "update_time_failure_count",
            "unavailable_as_of_issue_count",
            "duplicate_conflict_count",
        ]].sum()
    return eligible, anomalies


def aggregate_numeric_station_hours(
    native: pd.DataFrame,
    anomalies: pd.DataFrame,
    variable: str,
    *,
    minimum_native_readings: int = 30,
) -> pd.DataFrame:
    """Aggregate temperature, humidity, or speed to deterministic station-hours."""
    keys = ["station_id", "assigned_region", "weather_hour_start"]
    frame = native.copy()
    frame["valid_value"] = frame["value"].where(np.isfinite(frame["value"]))
    grouped = frame.groupby(keys, observed=True, as_index=False).agg(
        station_hour_value=("valid_value", "median"),
        native_valid_reading_count=("valid_value", "count"),
        earliest_native_observation_time=("observation_time", "min"),
        latest_native_observation_time=("observation_time", "max"),
        earliest_usable_update_time=("update_time", "min"),
        latest_usable_update_time=("update_time", "max"),
        invalid_value_count=("invalid_value_flag", "sum"),
        duplicate_conflict_count=("duplicate_conflict_flag", "sum"),
        latitude=("latitude", "median"),
        longitude=("longitude", "median"),
    )
    if not anomalies.empty:
        grouped = grouped.merge(anomalies, on=keys, how="outer", suffixes=("", "_anomaly"))
        if "duplicate_conflict_count_anomaly" in grouped:
            grouped["duplicate_conflict_count"] = grouped["duplicate_conflict_count"].fillna(0) + grouped[
                "duplicate_conflict_count_anomaly"
            ].fillna(0)
            grouped = grouped.drop(columns="duplicate_conflict_count_anomaly")
    for column in [
        "native_valid_reading_count",
        "invalid_value_count",
        "duplicate_conflict_count",
        "update_time_failure_count",
        "unavailable_as_of_issue_count",
    ]:
        if column not in grouped:
            grouped[column] = 0
        grouped[column] = grouped[column].fillna(0).astype("int32")
    grouped["station_hour_missing_flag"] = grouped["native_valid_reading_count"] < minimum_native_readings
    grouped.loc[grouped["station_hour_missing_flag"], "station_hour_value"] = np.nan
    grouped["variable"] = variable
    grouped["weather_hour_end"] = grouped["weather_hour_start"] + pd.Timedelta(hours=1)
    grouped["coordinate_version"] = grouped.apply(
        lambda row: (
            f"{float(row['latitude']):.5f},{float(row['longitude']):.5f}"
            if pd.notna(row.get("latitude")) and pd.notna(row.get("longitude"))
            else "coordinate_from_frozen_station_metadata"
        ),
        axis=1,
    )
    return grouped.sort_values(keys, ignore_index=True)


def aggregate_wind_direction_station_hours(
    speed_native: pd.DataFrame,
    direction_native: pd.DataFrame,
    speed_anomalies: pd.DataFrame,
    direction_anomalies: pd.DataFrame,
    *,
    minimum_valid_pairs: int = 30,
) -> pd.DataFrame:
    """Pair native wind readings and aggregate station-hour circular components."""
    join_keys = ["station_id", "assigned_region", "observation_time", "weather_hour_start"]
    speed = speed_native.rename(
        columns={
            "value": "speed",
            "update_time": "speed_update_time",
            "invalid_value_flag": "speed_invalid_flag",
            "duplicate_conflict_flag": "speed_duplicate_conflict_flag",
        }
    )
    direction = direction_native.rename(
        columns={
            "value": "direction",
            "update_time": "direction_update_time",
            "invalid_value_flag": "direction_invalid_flag",
            "duplicate_conflict_flag": "direction_duplicate_conflict_flag",
        }
    )
    pairs = direction[
        join_keys
        + [
            "direction",
            "direction_update_time",
            "direction_invalid_flag",
            "direction_duplicate_conflict_flag",
            "latitude",
            "longitude",
        ]
    ].merge(
        speed[
            join_keys
            + [
                "speed",
                "speed_update_time",
                "speed_invalid_flag",
                "speed_duplicate_conflict_flag",
            ]
        ],
        on=join_keys,
        how="inner",
        validate="one_to_one",
    )
    pairs["calm_pair_flag"] = np.isfinite(pairs["speed"]) & (pairs["speed"] == 0)
    valid = (
        np.isfinite(pairs["direction"])
        & np.isfinite(pairs["speed"])
        & (pairs["speed"] > 0)
    )
    radians = np.deg2rad(pairs["direction"] % 360)
    pairs["sin_component"] = np.where(valid, np.sin(radians), np.nan)
    pairs["cos_component"] = np.where(valid, np.cos(radians), np.nan)
    pairs["usable_update_min"] = pairs[["speed_update_time", "direction_update_time"]].min(axis=1)
    pairs["usable_update_max"] = pairs[["speed_update_time", "direction_update_time"]].max(axis=1)
    pairs["invalid_value_flag"] = pairs["speed_invalid_flag"] | pairs["direction_invalid_flag"]
    pairs["duplicate_conflict_flag"] = (
        pairs["speed_duplicate_conflict_flag"] | pairs["direction_duplicate_conflict_flag"]
    )
    keys = ["station_id", "assigned_region", "weather_hour_start"]
    grouped = pairs.groupby(keys, observed=True, as_index=False).agg(
        station_hour_sin=("sin_component", "mean"),
        station_hour_cos=("cos_component", "mean"),
        native_valid_reading_count=("sin_component", "count"),
        calm_pair_count=("calm_pair_flag", "sum"),
        earliest_native_observation_time=("observation_time", "min"),
        latest_native_observation_time=("observation_time", "max"),
        earliest_usable_update_time=("usable_update_min", "min"),
        latest_usable_update_time=("usable_update_max", "max"),
        invalid_value_count=("invalid_value_flag", "sum"),
        duplicate_conflict_count=("duplicate_conflict_flag", "sum"),
        latitude=("latitude", "median"),
        longitude=("longitude", "median"),
    )
    anomaly_frames = []
    for anomaly in (speed_anomalies, direction_anomalies):
        if not anomaly.empty:
            anomaly_frames.append(anomaly)
    if anomaly_frames:
        combined = pd.concat(anomaly_frames, ignore_index=True).groupby(
            keys, observed=True, as_index=False
        )[[
            "update_time_failure_count",
            "unavailable_as_of_issue_count",
            "duplicate_conflict_count",
        ]].sum()
        grouped = grouped.merge(combined, on=keys, how="outer", suffixes=("", "_anomaly"))
        grouped["duplicate_conflict_count"] = grouped["duplicate_conflict_count"].fillna(0) + grouped[
            "duplicate_conflict_count_anomaly"
        ].fillna(0)
        grouped = grouped.drop(columns="duplicate_conflict_count_anomaly")
    for column in [
        "native_valid_reading_count",
        "calm_pair_count",
        "invalid_value_count",
        "duplicate_conflict_count",
        "update_time_failure_count",
        "unavailable_as_of_issue_count",
    ]:
        if column not in grouped:
            grouped[column] = 0
        grouped[column] = grouped[column].fillna(0).astype("int32")
    grouped["station_hour_missing_flag"] = grouped["native_valid_reading_count"] < minimum_valid_pairs
    grouped.loc[
        grouped["station_hour_missing_flag"], ["station_hour_sin", "station_hour_cos"]
    ] = np.nan
    grouped["station_hour_resultant_magnitude"] = np.hypot(
        grouped["station_hour_sin"], grouped["station_hour_cos"]
    )
    grouped["variable"] = "wind_direction"
    grouped["weather_hour_end"] = grouped["weather_hour_start"] + pd.Timedelta(hours=1)
    grouped["coordinate_version"] = grouped.apply(
        lambda row: (
            f"{float(row['latitude']):.5f},{float(row['longitude']):.5f}"
            if pd.notna(row.get("latitude")) and pd.notna(row.get("longitude"))
            else "coordinate_from_frozen_station_metadata"
        ),
        axis=1,
    )
    return grouped.sort_values(keys, ignore_index=True)


def _regional_flags(station_hours: pd.DataFrame) -> pd.DataFrame:
    keys = ["assigned_region", "weather_hour_start"]
    return station_hours.groupby(keys, observed=True, as_index=False).agg(
        candidate_station_count=("station_id", "nunique"),
        native_valid_reading_count=("native_valid_reading_count", "sum"),
        invalid_value_count=("invalid_value_count", "sum"),
        update_time_failure_count=("update_time_failure_count", "sum"),
        duplicate_conflict_count=("duplicate_conflict_count", "sum"),
        unavailable_as_of_issue_count=("unavailable_as_of_issue_count", "sum"),
    )


def aggregate_numeric_region_hours(station_hours: pd.DataFrame, variable: str) -> pd.DataFrame:
    """Aggregate valid station-hour medians to the frozen regional median."""
    keys = ["assigned_region", "weather_hour_start"]
    valid = station_hours[np.isfinite(station_hours["station_hour_value"])].copy()
    regional = valid.groupby(keys, observed=True, as_index=False).agg(
        regional_value=("station_hour_value", "median"),
        valid_station_count=("station_id", "nunique"),
        earliest_native_observation_time=("earliest_native_observation_time", "min"),
        latest_native_observation_time=("latest_native_observation_time", "max"),
        earliest_usable_update_time=("earliest_usable_update_time", "min"),
        latest_usable_update_time=("latest_usable_update_time", "max"),
    )
    regional = _regional_flags(station_hours).merge(regional, on=keys, how="left")
    regional["valid_station_count"] = regional["valid_station_count"].fillna(0).astype("int16")
    regional["insufficient_station_count_flag"] = regional["valid_station_count"] < 2
    regional.loc[regional["insufficient_station_count_flag"], "regional_value"] = np.nan
    regional["missing_flag"] = regional["regional_value"].isna()
    regional["variable"] = variable
    regional["weather_hour_end"] = regional["weather_hour_start"] + pd.Timedelta(hours=1)
    regional["issue_time"] = regional["weather_hour_start"] + pd.Timedelta(hours=3)
    return regional


def aggregate_wind_region_hours(station_hours: pd.DataFrame) -> pd.DataFrame:
    """Circularly aggregate station-hour wind components with two-station minimum."""
    keys = ["assigned_region", "weather_hour_start"]
    valid = station_hours[np.isfinite(station_hours["station_hour_sin"])].copy()
    regional = valid.groupby(keys, observed=True, as_index=False).agg(
        regional_sin=("station_hour_sin", "mean"),
        regional_cos=("station_hour_cos", "mean"),
        valid_station_count=("station_id", "nunique"),
        earliest_native_observation_time=("earliest_native_observation_time", "min"),
        latest_native_observation_time=("latest_native_observation_time", "max"),
        earliest_usable_update_time=("earliest_usable_update_time", "min"),
        latest_usable_update_time=("latest_usable_update_time", "max"),
    )
    regional = _regional_flags(station_hours).merge(regional, on=keys, how="left")
    regional["valid_station_count"] = regional["valid_station_count"].fillna(0).astype("int16")
    regional["insufficient_station_count_flag"] = regional["valid_station_count"] < 2
    regional.loc[
        regional["insufficient_station_count_flag"], ["regional_sin", "regional_cos"]
    ] = np.nan
    regional["regional_resultant_magnitude"] = np.hypot(
        regional["regional_sin"], regional["regional_cos"]
    )
    regional["missing_flag"] = regional["regional_sin"].isna()
    regional["variable"] = "wind_direction"
    regional["weather_hour_end"] = regional["weather_hour_start"] + pd.Timedelta(hours=1)
    regional["issue_time"] = regional["weather_hour_start"] + pd.Timedelta(hours=3)
    return regional


def _archive_paths(project_root: Path, manifest_path: str) -> dict[tuple[str, int], Path]:
    manifest = json.loads((project_root / manifest_path).read_text(encoding="utf-8"))
    paths: dict[tuple[str, int], Path] = {}
    for row in manifest["files"]:
        if row["download_status"] not in {"completed", "skipped_validated"} or row[
            "validation_status"
        ] != "passed_with_metadata_size_difference":
            raise ValueError(f"Unvalidated weather archive: {row['variable']} {row['year']}")
        path = Path(row["raw_path"])
        if not path.is_absolute():
            path = project_root / path
        paths[(row["variable"], int(row["year"]))] = path
    return paths


def _region_table_from_variable(frame: pd.DataFrame, variable: str) -> pd.DataFrame:
    prefix = VARIABLE_PREFIX[variable]
    value_columns: dict[str, str]
    if variable == "wind_direction":
        value_columns = {
            "regional_sin": VALUE_FEATURES[variable][0],
            "regional_cos": VALUE_FEATURES[variable][1],
            "regional_resultant_magnitude": VALUE_FEATURES[variable][2],
        }
    else:
        value_columns = {"regional_value": VALUE_FEATURES[variable][0]}
    rename = {
        **value_columns,
        "native_valid_reading_count": f"{prefix}_native_valid_reading_count",
        "valid_station_count": f"{prefix}_valid_station_count",
        "missing_flag": f"{prefix}_missing_flag",
        "invalid_value_count": f"{prefix}_invalid_value_count",
        "update_time_failure_count": f"{prefix}_update_time_failure_count",
        "duplicate_conflict_count": f"{prefix}_duplicate_conflict_count",
        "unavailable_as_of_issue_count": f"{prefix}_unavailable_as_of_issue_count",
        "insufficient_station_count_flag": f"{prefix}_insufficient_station_count_flag",
        "weather_hour_start": f"{prefix}_hour_start",
        "weather_hour_end": f"{prefix}_hour_end",
        "earliest_native_observation_time": f"{prefix}_earliest_native_observation_time",
        "latest_native_observation_time": f"{prefix}_latest_native_observation_time",
        "earliest_usable_update_time": f"{prefix}_earliest_usable_update_time",
        "latest_usable_update_time": f"{prefix}_latest_usable_update_time",
    }
    out = frame.rename(columns=rename).copy()
    out[f"{prefix}_invalid_value_flag"] = out[f"{prefix}_invalid_value_count"].fillna(0) > 0
    out[f"{prefix}_update_time_failure_flag"] = (
        out[f"{prefix}_update_time_failure_count"].fillna(0) > 0
    )
    out[f"{prefix}_duplicate_conflict_flag"] = (
        out[f"{prefix}_duplicate_conflict_count"].fillna(0) > 0
    )
    keep = ["issue_time", "assigned_region", *rename.values()]
    keep.extend(
        [
            f"{prefix}_invalid_value_flag",
            f"{prefix}_update_time_failure_flag",
            f"{prefix}_duplicate_conflict_flag",
        ]
    )
    return out[[name for name in keep if name in out]].rename(columns={"assigned_region": "region"})


def build_weather_feature_table(
    project_root: Path,
    config: dict[str, Any],
    *,
    chunk_size: int = 500_000,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Build region-hour weather features, station lineage, and duplicate audit."""
    source = config["source_controls"]
    station_regions, _ = _mapping(project_root, source["weather_mapping_table"])
    archive_paths = _archive_paths(project_root, source["weather_download_manifest"])
    start = pd.Timestamp(config["scope"]["common_period_start"])
    end = pd.Timestamp(config["scope"]["common_period_end"])
    region_frames: list[pd.DataFrame] = []
    station_frames: list[pd.DataFrame] = []
    duplicate_audits: list[dict[str, Any]] = []

    for year in range(start.year, end.year + 1):
        for variable in ("air_temperature", "relative_humidity"):
            keys, selected, audits = _conflict_records(
                project_root, source["weather_duplicate_audit"], variable, year
            )
            native, anomalies = _load_native_year(
                archive_paths[(variable, year)],
                variable,
                year,
                station_regions,
                keys,
                selected,
                chunk_size=chunk_size,
            )
            station = aggregate_numeric_station_hours(native, anomalies, variable)
            region_frames.append(aggregate_numeric_region_hours(station, variable))
            station_frames.append(station)
            duplicate_audits.extend(audits)

        speed_keys, speed_selected, speed_audits = _conflict_records(
            project_root, source["weather_duplicate_audit"], "wind_speed", year
        )
        speed_native, speed_anomalies = _load_native_year(
            archive_paths[("wind_speed", year)],
            "wind_speed",
            year,
            station_regions,
            speed_keys,
            speed_selected,
            chunk_size=chunk_size,
        )
        speed_station = aggregate_numeric_station_hours(
            speed_native, speed_anomalies, "wind_speed"
        )
        region_frames.append(aggregate_numeric_region_hours(speed_station, "wind_speed"))
        station_frames.append(speed_station)
        duplicate_audits.extend(speed_audits)

        direction_keys, direction_selected, direction_audits = _conflict_records(
            project_root, source["weather_duplicate_audit"], "wind_direction", year
        )
        direction_native, direction_anomalies = _load_native_year(
            archive_paths[("wind_direction", year)],
            "wind_direction",
            year,
            station_regions,
            direction_keys,
            direction_selected,
            chunk_size=chunk_size,
        )
        direction_station = aggregate_wind_direction_station_hours(
            speed_native,
            direction_native,
            speed_anomalies,
            direction_anomalies,
        )
        region_frames.append(aggregate_wind_region_hours(direction_station))
        station_frames.append(direction_station)
        duplicate_audits.extend(direction_audits)

    issue_grid = pd.MultiIndex.from_product(
        [pd.date_range(start, end, freq="h"), REGIONS], names=["issue_time", "region"]
    ).to_frame(index=False)
    weather = issue_grid
    for variable in APPROVED_VARIABLES:
        variable_frame = pd.concat(
            [frame for frame in region_frames if frame["variable"].iloc[0] == variable],
            ignore_index=True,
        )
        variable_frame = variable_frame[
            (variable_frame["issue_time"] >= start) & (variable_frame["issue_time"] <= end)
        ]
        weather = weather.merge(
            _region_table_from_variable(variable_frame, variable),
            on=["issue_time", "region"],
            how="left",
            validate="one_to_one",
        )

    for variable in APPROVED_VARIABLES:
        prefix = VARIABLE_PREFIX[variable]
        weather[f"{prefix}_valid_station_count"] = weather[
            f"{prefix}_valid_station_count"
        ].fillna(0).astype("int16")
        weather[f"{prefix}_native_valid_reading_count"] = weather[
            f"{prefix}_native_valid_reading_count"
        ].fillna(0).astype("int32")
        for flag in [
            "missing_flag",
            "invalid_value_flag",
            "update_time_failure_flag",
            "duplicate_conflict_flag",
            "insufficient_station_count_flag",
        ]:
            column = f"{prefix}_{flag}"
            weather[column] = weather[column].fillna(True if flag in {"missing_flag", "insufficient_station_count_flag"} else False).astype(bool)
    weather["weather_timing_rule"] = "LATENCY_T_MINUS_2"
    weather["weather_mapping_version"] = config["mapping"]["mapping_version"]
    weather = weather.sort_values(["issue_time", "region"], ignore_index=True)
    station_lineage = pd.concat(station_frames, ignore_index=True).sort_values(
        ["weather_hour_start", "assigned_region", "station_id", "variable"], ignore_index=True
    )
    duplicate_audit = pd.DataFrame(duplicate_audits).sort_values(
        ["variable", "station_id", "observation_timestamp"], ignore_index=True
    )
    return weather, station_lineage, duplicate_audit

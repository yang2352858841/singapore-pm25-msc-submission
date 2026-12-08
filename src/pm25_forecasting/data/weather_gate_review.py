"""Deterministic helpers for the repeated Phase 3.3A weather-data gate.

The functions in this module define audit and candidate-aggregation rules only.
They do not construct the final modelling table or train a model.
"""

from __future__ import annotations

import json
import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

import numpy as np
import pandas as pd

SGT_OFFSET = timedelta(hours=8)
GATE_PERIOD_START = pd.Timestamp("2017-01-01T00:00:00+08:00")
GATE_PERIOD_END = pd.Timestamp("2024-12-31T23:00:00+08:00")
ALLOWED_VARIABLE_DECISIONS = {
    "APPROVED FOR FEATURE ENGINEERING",
    "CONDITIONALLY APPROVED FOR FEATURE ENGINEERING",
    "REJECTED",
    "BLOCKED",
}


@dataclass(frozen=True)
class DuplicateResolution:
    """Order-independent result for one conflicting station timestamp."""

    status: str
    selected_value: float | None
    selected_update_timestamp: str | None
    policy_reason: str
    candidate_count: int


def humidity_cleaning_rule(value: Any) -> tuple[float, bool, str]:
    """Return analytical humidity, invalid flag and a deterministic reason."""
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return math.nan, True, "non_numeric"
    if not math.isfinite(numeric):
        return math.nan, True, "non_finite"
    if numeric < 0:
        return math.nan, True, "below_zero"
    if numeric > 100:
        return math.nan, True, "above_100"
    return numeric, False, "valid_0_to_100_inclusive"


def classify_update_delay(
    observation_timestamp: str | pd.Timestamp,
    update_timestamp: str | pd.Timestamp | None,
) -> tuple[str, float | None]:
    """Classify a recorded update delay without inventing publication time."""
    try:
        observation = pd.Timestamp(observation_timestamp)
        update = pd.Timestamp(update_timestamp) if update_timestamp not in {None, ""} else None
    except (TypeError, ValueError):
        return "invalid_update_timestamp", None
    if update is None or pd.isna(update):
        return "missing_update_timestamp", None
    if observation.tzinfo is None or update.tzinfo is None:
        return "invalid_update_timestamp", None
    if observation.utcoffset() != SGT_OFFSET or update.utcoffset() != SGT_OFFSET:
        return "invalid_update_timezone", None
    minutes = float((update - observation) / pd.Timedelta(minutes=1))
    if minutes < 0:
        return "negative_recorded_delay", minutes
    return "nonnegative_recorded_delay", minutes


def update_timestamp_is_usable(
    observation_timestamp: str | pd.Timestamp,
    update_timestamp: str | pd.Timestamp | None,
) -> bool:
    """Return whether the recorded update time is valid and nonnegative."""
    classification, _ = classify_update_delay(observation_timestamp, update_timestamp)
    return classification == "nonnegative_recorded_delay"


def weather_record_available_for_w2(
    issue_time: pd.Timestamp,
    observation_time: pd.Timestamp,
    reading_update_time: pd.Timestamp | None,
) -> bool:
    """Apply the primary W2 record cutoff and fail closed on update anomalies."""
    if issue_time.tzinfo is None or observation_time.tzinfo is None:
        raise ValueError("Issue and observation timestamps must be timezone-aware")
    if observation_time > issue_time - pd.Timedelta(hours=2):
        return False
    if reading_update_time is None or pd.isna(reading_update_time):
        return False
    if reading_update_time.tzinfo is None:
        return False
    if reading_update_time < observation_time:
        return False
    return bool(reading_update_time <= issue_time)


def resolve_conflicting_duplicates(
    candidates: Sequence[Mapping[str, Any]],
) -> DuplicateResolution:
    """Resolve conflicts by usable update order, independent of physical row order.

    A unique latest usable ``reading_update_timestamp`` wins.  If no update is
    usable, or the latest timestamp contains different competing values, the
    analytical station-time value is missing.
    """
    if len(candidates) < 2:
        raise ValueError("At least two duplicate candidates are required")
    normalised: list[tuple[pd.Timestamp, float, str]] = []
    for candidate in candidates:
        observation = candidate.get("observation_timestamp")
        update = candidate.get("reading_update_timestamp")
        if not update_timestamp_is_usable(observation, update):
            continue
        try:
            value = float(candidate.get("value"))
        except (TypeError, ValueError):
            continue
        timestamp = pd.Timestamp(update)
        normalised.append((timestamp, value, str(update)))
    if not normalised:
        return DuplicateResolution(
            "unresolved_missing",
            None,
            None,
            "no_candidate_has_a_usable_nonnegative_update_timestamp",
            len(candidates),
        )
    latest = max(item[0] for item in normalised)
    latest_candidates = [item for item in normalised if item[0] == latest]
    latest_values = {item[1] for item in latest_candidates}
    if len(latest_values) != 1:
        return DuplicateResolution(
            "unresolved_missing",
            None,
            latest_candidates[0][2],
            "latest_usable_update_timestamp_has_conflicting_values",
            len(candidates),
        )
    chosen = latest_candidates[0]
    return DuplicateResolution(
        "resolved_latest_usable_update",
        chosen[1],
        chosen[2],
        "unique_value_at_latest_usable_update_timestamp",
        len(candidates),
    )


def canonical_station_alias(
    station_id: str,
    station_name: str,
    aliases: Mapping[str, Sequence[str]],
) -> tuple[str, str, bool]:
    """Use station ID as identity while preserving and flagging name aliases."""
    known = tuple(str(item) for item in aliases.get(station_id, ()))
    return station_id, station_name, bool(known and station_name not in known)


def historical_coordinate_for_observation(
    timestamp: pd.Timestamp,
    row_latitude: float | None,
    row_longitude: float | None,
    versions: Sequence[Mapping[str, Any]],
) -> tuple[float | None, float | None, str]:
    """Prefer row-level coordinates; otherwise use an effective historical version."""
    if row_latitude is not None and row_longitude is not None:
        if math.isfinite(float(row_latitude)) and math.isfinite(float(row_longitude)):
            return float(row_latitude), float(row_longitude), "row_level_coordinate"
    matches: list[tuple[float, float]] = []
    for version in versions:
        start = pd.Timestamp(version["first_timestamp"])
        end = pd.Timestamp(version["last_timestamp"])
        if start <= timestamp <= end:
            matches.append((float(version["latitude"]), float(version["longitude"])))
    distinct = sorted(set(matches))
    if len(distinct) == 1:
        return distinct[0][0], distinct[0][1], "historical_effective_version"
    if len(distinct) > 1:
        return None, None, "overlapping_coordinate_versions_unresolved"
    return None, None, "no_effective_coordinate_version"


def mapping_reason_codes(row: Mapping[str, Any]) -> tuple[str, ...]:
    """Translate every mapping/manual-review flag to explicit stable codes."""
    reasons: list[str] = []
    if bool(row.get("boundary_uncertainty")):
        reasons.append("boundary_margin_small")
    exact = str(row.get("exact_manual_review_reason") or "")
    if "multiple_coordinate_versions" in exact:
        reasons.append("coordinate_version_changed")
    if "multiple_station_name_versions" in exact:
        reasons.append("multiple_station_names")
    if "missing_or_invalid" in exact:
        reasons.append("insufficient_metadata")
    distance = row.get("distance_to_region_reference_km")
    if distance not in {None, ""}:
        try:
            if float(distance) > 25:
                reasons.append("distance_outlier")
        except (TypeError, ValueError):
            reasons.append("insufficient_metadata")
    if bool(row.get("manual_review")) and not reasons:
        reasons.append("insufficient_metadata")
    return tuple(dict.fromkeys(reasons))


def assert_mapping_reason_completeness(rows: Iterable[Mapping[str, Any]]) -> None:
    """Reject unexplained manual-review flags."""
    for row in rows:
        if bool(row.get("manual_review")) and not mapping_reason_codes(row):
            raise ValueError(f"Unexplained manual-review flag: {row.get('station_id')}")


def hourly_label(timestamp: pd.Timestamp) -> pd.Timestamp:
    """Apply the frozen left-labelled, left-closed/right-open SGT convention."""
    if timestamp.tzinfo is None or timestamp.utcoffset() != SGT_OFFSET:
        raise ValueError("Hourly aggregation timestamp must be explicit SGT")
    return timestamp.floor("h")


def rainfall_station_hour(values: Sequence[float | None], expected_count: int = 12) -> float:
    """Sum one station's complete 5-minute totals, preserving zero vs missing."""
    numeric = np.asarray(values, dtype=float)
    valid = np.isfinite(numeric)
    if int(valid.sum()) != expected_count or len(numeric) != expected_count:
        return math.nan
    return float(numeric.sum())


def circular_wind_direction(
    directions_degrees: Sequence[float | None],
    wind_speeds_knots: Sequence[float | None],
    minimum_valid_pairs: int = 30,
) -> dict[str, float | int | bool]:
    """Aggregate paired wind observations with circular components.

    Exact zero wind speed is treated as calm and omitted.  No positive-speed
    calm threshold is invented while official semantics remain unverified.
    """
    directions = np.asarray(directions_degrees, dtype=float)
    speeds = np.asarray(wind_speeds_knots, dtype=float)
    valid = (
        np.isfinite(directions)
        & np.isfinite(speeds)
        & (directions >= 0)
        & (directions <= 360)
        & (speeds > 0)
    )
    count = int(valid.sum())
    calm_count = int((np.isfinite(speeds) & (speeds == 0)).sum())
    if count < minimum_valid_pairs:
        return {
            "sin_mean": math.nan,
            "cos_mean": math.nan,
            "resultant_magnitude": math.nan,
            "direction_degrees": math.nan,
            "valid_pair_count": count,
            "calm_count": calm_count,
            "missing": True,
        }
    radians = np.deg2rad(directions[valid] % 360)
    sin_mean = float(np.sin(radians).mean())
    cos_mean = float(np.cos(radians).mean())
    return {
        "sin_mean": sin_mean,
        "cos_mean": cos_mean,
        "resultant_magnitude": float(math.hypot(sin_mean, cos_mean)),
        "direction_degrees": float(np.rad2deg(math.atan2(sin_mean, cos_mean)) % 360),
        "valid_pair_count": count,
        "calm_count": calm_count,
        "missing": False,
    }


def regional_median(values: Sequence[float | None], minimum_station_count: int = 2) -> float:
    """Return a regional median only when the frozen station minimum is met."""
    numeric = np.asarray(values, dtype=float)
    valid = numeric[np.isfinite(numeric)]
    if len(valid) < minimum_station_count:
        return math.nan
    return float(np.median(valid))


def coverage_thresholds(station_counts: Sequence[int]) -> dict[str, float | int]:
    """Summarise reproducible station availability for a set of region-hours."""
    counts = np.asarray(station_counts, dtype=int)
    if counts.ndim != 1 or len(counts) == 0:
        raise ValueError("Coverage requires a non-empty one-dimensional count array")
    return {
        "region_hours": len(counts),
        "at_least_1_count": int((counts >= 1).sum()),
        "at_least_2_count": int((counts >= 2).sum()),
        "at_least_3_count": int((counts >= 3).sum()),
        "at_least_1_percentage": 100 * float((counts >= 1).mean()),
        "at_least_2_percentage": 100 * float((counts >= 2).mean()),
        "at_least_3_percentage": 100 * float((counts >= 3).mean()),
    }


def common_six_fold_definition(split_manifest: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Freeze the six fully supported corrected-v2 folds for Phase 3.3B."""
    if split_manifest.get("split_version") != "phase2_chronological_v2_horizon_purged":
        raise ValueError("Only corrected Phase 2 v2 may define the weather comparison")
    folds = list(split_manifest.get("validation_folds", []))[:6]
    if len(folds) != 6:
        raise ValueError("Exactly six common-period folds are required")
    for fold in folds:
        if pd.Timestamp(fold["test_end"]) > GATE_PERIOD_END:
            raise ValueError("A selected weather-development fold exceeds 2024")
    return [dict(fold) for fold in folds]


def stable_json(value: Any) -> str:
    """Serialize audit cells deterministically."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)

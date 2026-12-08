"""Issue-time weather availability and deterministic as-of duplicate resolution.

The functions in this module implement ``LATENCY_T_MINUS_2``.  The rule is
defined against the completed hour, every native observation timestamp, and
the recorded update timestamp.  A left-hand hour label alone is never treated
as proof of availability.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import pandas as pd

SGT_OFFSET = pd.Timedelta(hours=8)
LATENCY_HOURS = 2


@dataclass(frozen=True)
class AsOfResolution:
    """Result for one station/observation timestamp at one historical issue time."""

    selected_value: float | None
    selected_update_timestamp: pd.Timestamp | None
    duplicate_conflict_flag: bool
    unavailable_as_of_issue_flag: bool
    rejected_post_issue_count: int
    invalid_update_count: int
    candidate_count: int
    status: str


def require_sgt(value: str | pd.Timestamp, *, field_name: str) -> pd.Timestamp:
    """Parse an explicitly timezone-aware Asia/Singapore-equivalent timestamp."""
    parsed = pd.Timestamp(value)
    if parsed.tzinfo is None or parsed.utcoffset() != SGT_OFFSET:
        raise ValueError(f"{field_name} must be timezone-aware with +08:00 offset")
    return parsed


def weather_hour_bounds(observation_time: str | pd.Timestamp) -> tuple[pd.Timestamp, pd.Timestamp]:
    """Return the frozen left-labelled ``[H,H+1)`` weather-hour bounds."""
    observation = require_sgt(observation_time, field_name="observation_time")
    start = observation.floor("h")
    return start, start + pd.Timedelta(hours=1)


def weather_hour_is_eligible(
    issue_time: str | pd.Timestamp,
    weather_hour_start: str | pd.Timestamp,
) -> bool:
    """Return whether a completed weather hour passes the explicit hour-end cutoff."""
    issue = require_sgt(issue_time, field_name="issue_time")
    start = require_sgt(weather_hour_start, field_name="weather_hour_start")
    end = start + pd.Timedelta(hours=1)
    return bool(end <= issue - pd.Timedelta(hours=LATENCY_HOURS))


def _parse_update(
    observation_time: pd.Timestamp,
    value: Any,
) -> tuple[pd.Timestamp | None, str]:
    if value is None or value == "":
        return None, "missing_update_timestamp"
    try:
        update = pd.Timestamp(value)
    except (TypeError, ValueError):
        return None, "malformed_update_timestamp"
    if pd.isna(update) or update.tzinfo is None or update.utcoffset() != SGT_OFFSET:
        return None, "malformed_update_timestamp"
    if update < observation_time:
        return None, "negative_update_delay"
    return update, "usable_update_timestamp"


def resolve_station_observation_asof(
    candidates: Sequence[Mapping[str, Any]],
    issue_time: str | pd.Timestamp,
) -> AsOfResolution:
    """Resolve all versions of one station observation as they existed at issue time.

    Physical archive order is irrelevant.  Candidates with missing, malformed or
    negative update timestamps fail closed.  Of the remaining candidates published
    by the issue time, the unique value at the latest update wins.  A conflict at
    that latest update yields analytical missingness.
    """
    if not candidates:
        raise ValueError("At least one candidate is required")
    issue = require_sgt(issue_time, field_name="issue_time")
    normalised: list[tuple[pd.Timestamp, float]] = []
    invalid_update_count = 0
    rejected_post_issue_count = 0
    observations: set[pd.Timestamp] = set()

    for candidate in candidates:
        raw_observation = candidate.get("observation_time", candidate.get("observation_timestamp"))
        observation = require_sgt(raw_observation, field_name="observation_time")
        observations.add(observation)
        hour_start, _ = weather_hour_bounds(observation)
        if not weather_hour_is_eligible(issue, hour_start):
            continue
        if observation > issue - pd.Timedelta(hours=LATENCY_HOURS):
            continue
        update, classification = _parse_update(
            observation,
            candidate.get("reading_update_timestamp"),
        )
        if update is None:
            invalid_update_count += 1
            continue
        if update > issue:
            rejected_post_issue_count += 1
            continue
        try:
            value = float(candidate.get("value", candidate.get("reading_value")))
        except (TypeError, ValueError):
            continue
        if not math.isfinite(value):
            continue
        normalised.append((update, value))

    if len(observations) != 1:
        raise ValueError("Candidates must share one observation timestamp")
    if not normalised:
        return AsOfResolution(
            selected_value=None,
            selected_update_timestamp=None,
            duplicate_conflict_flag=False,
            unavailable_as_of_issue_flag=True,
            rejected_post_issue_count=rejected_post_issue_count,
            invalid_update_count=invalid_update_count,
            candidate_count=len(candidates),
            status="unavailable_as_of_issue",
        )

    latest_update = max(item[0] for item in normalised)
    latest_values = {item[1] for item in normalised if item[0] == latest_update}
    if len(latest_values) != 1:
        return AsOfResolution(
            selected_value=None,
            selected_update_timestamp=latest_update,
            duplicate_conflict_flag=True,
            unavailable_as_of_issue_flag=False,
            rejected_post_issue_count=rejected_post_issue_count,
            invalid_update_count=invalid_update_count,
            candidate_count=len(candidates),
            status="latest_update_conflict",
        )
    return AsOfResolution(
        selected_value=next(iter(latest_values)),
        selected_update_timestamp=latest_update,
        duplicate_conflict_flag=False,
        unavailable_as_of_issue_flag=False,
        rejected_post_issue_count=rejected_post_issue_count,
        invalid_update_count=invalid_update_count,
        candidate_count=len(candidates),
        status="selected_latest_eligible_update",
    )


def latest_eligible_weather_hour(issue_time: str | pd.Timestamp) -> pd.Timestamp:
    """Return H for the latest completed ``[H,H+1)`` interval available at issue time."""
    issue = require_sgt(issue_time, field_name="issue_time")
    return issue.floor("h") - pd.Timedelta(hours=LATENCY_HOURS + 1)

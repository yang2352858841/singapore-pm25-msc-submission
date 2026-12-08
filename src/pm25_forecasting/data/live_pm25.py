"""Official current PM2.5 ingestion for the Phase 7A live runtime."""

from __future__ import annotations

import json
import math
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import pandas as pd

from pm25_forecasting.data.historical_pm25 import REGIONS

SGT = ZoneInfo("Asia/Singapore")
FetchJson = Callable[[str, Mapping[str, str], float], Mapping[str, Any]]


class LivePM25SourceError(RuntimeError):
    """Fail-closed source error with a stable machine-readable code."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class OfficialPM25Item:
    """One official timestamp containing exactly five regional observations."""

    observation_time: datetime
    updated_time: datetime
    values: tuple[tuple[str, float], ...]

    def value_by_region(self) -> dict[str, float]:
        """Return canonical lower-case region values."""
        return dict(self.values)


@dataclass(frozen=True)
class LivePM25Latest:
    """Lightweight latest-reading probe used by the dashboard auto-refresh loop."""

    latest: OfficialPM25Item
    retrieved_at: datetime


@dataclass(frozen=True)
class LivePM25Capture:
    """One official capture plus the exact contiguous FG0 history window."""

    source_id: str
    source_name: str
    source_url: str
    endpoint_identity: str
    retrieved_at: datetime
    source_status: str
    fallback_status: str
    latest: OfficialPM25Item
    history: tuple[OfficialPM25Item, ...]
    unit: str

    def history_frame(self) -> pd.DataFrame:
        """Return the authoritative feature-builder input without interpolation."""
        rows: list[dict[str, Any]] = []
        for item in self.history:
            row: dict[str, Any] = {
                "timestamp_sgt": pd.Timestamp(item.observation_time),
                "quality_flag": "official_current_api_observation",
            }
            row.update(item.value_by_region())
            rows.append(row)
        return pd.DataFrame(rows, columns=["timestamp_sgt", "quality_flag", *REGIONS])


def _sgt_timestamp(value: object, *, field: str, require_hour: bool) -> datetime:
    try:
        parsed = pd.Timestamp(value)
    except (TypeError, ValueError) as error:
        raise LivePM25SourceError(
            "MALFORMED_RESPONSE", f"Official response {field} is not a valid timestamp"
        ) from error
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise LivePM25SourceError(
            "MALFORMED_RESPONSE", f"Official response {field} lacks a timezone offset"
        )
    if parsed.utcoffset() != timedelta(hours=8):
        raise LivePM25SourceError(
            "MALFORMED_RESPONSE", f"Official response {field} is not Singapore time (+08:00)"
        )
    parsed = parsed.tz_convert(SGT)
    if require_hour and parsed != parsed.floor("h"):
        raise LivePM25SourceError(
            "MALFORMED_RESPONSE", f"Official response {field} is not aligned to an exact hour"
        )
    return parsed.to_pydatetime()


def normalize_region_values(raw: object) -> tuple[tuple[str, float], ...]:
    """Validate and order exactly North, South, East, West and Central."""
    if not isinstance(raw, Mapping):
        raise LivePM25SourceError(
            "MALFORMED_RESPONSE", "Official PM2.5 readings are not an object"
        )
    normalized: dict[str, object] = {}
    for raw_name, value in raw.items():
        name = str(raw_name).strip().lower()
        if name in normalized:
            raise LivePM25SourceError(
                "DUPLICATE_REGION", f"Official PM2.5 payload duplicates region {name!r}"
            )
        normalized[name] = value
    missing = [region for region in REGIONS if region not in normalized]
    extra = sorted(set(normalized).difference(REGIONS))
    if missing:
        raise LivePM25SourceError(
            "MISSING_REGION", f"Official PM2.5 payload is missing regions: {missing}"
        )
    if extra:
        raise LivePM25SourceError(
            "MALFORMED_RESPONSE", f"Official PM2.5 payload has unknown regions: {extra}"
        )
    ordered: list[tuple[str, float]] = []
    for region in REGIONS:
        value = normalized[region]
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise LivePM25SourceError(
                "MALFORMED_RESPONSE", f"Official PM2.5 value for {region} is not numeric"
            )
        numeric = float(value)
        if not math.isfinite(numeric) or numeric < 0:
            raise LivePM25SourceError(
                "MALFORMED_RESPONSE", f"Official PM2.5 value for {region} is invalid"
            )
        ordered.append((region, numeric))
    return tuple(ordered)


def parse_official_pm25_payload(payload: object) -> tuple[OfficialPM25Item, ...]:
    """Parse the documented data.gov.sg v2 PM2.5 response schema."""
    if not isinstance(payload, Mapping):
        raise LivePM25SourceError("MALFORMED_RESPONSE", "Official response is not an object")
    if payload.get("code") != 0:
        message = str(payload.get("errorMsg") or "official API returned a non-zero code")
        raise LivePM25SourceError("OFFICIAL_API_UNAVAILABLE", message)
    data = payload.get("data")
    if not isinstance(data, Mapping):
        raise LivePM25SourceError("MALFORMED_RESPONSE", "Official response lacks data")
    items = data.get("items")
    if not isinstance(items, list) or not items:
        raise LivePM25SourceError("MALFORMED_RESPONSE", "Official response contains no readings")

    parsed_items: list[OfficialPM25Item] = []
    seen: set[datetime] = set()
    for item in items:
        if not isinstance(item, Mapping):
            raise LivePM25SourceError("MALFORMED_RESPONSE", "Official reading is not an object")
        observation_time = _sgt_timestamp(
            item.get("timestamp"), field="timestamp", require_hour=True
        )
        updated_time = _sgt_timestamp(
            item.get("updatedTimestamp"), field="updatedTimestamp", require_hour=False
        )
        if updated_time < observation_time:
            raise LivePM25SourceError(
                "MALFORMED_RESPONSE", "Official updatedTimestamp precedes observation timestamp"
            )
        if observation_time in seen:
            raise LivePM25SourceError(
                "DUPLICATE_OBSERVATION",
                f"Official response duplicates timestamp {observation_time.isoformat()}",
            )
        seen.add(observation_time)
        declared_date = item.get("date")
        if declared_date is not None and str(declared_date) != observation_time.date().isoformat():
            raise LivePM25SourceError(
                "MALFORMED_RESPONSE", "Official date and observation timestamp disagree"
            )
        readings = item.get("readings")
        if not isinstance(readings, Mapping):
            raise LivePM25SourceError(
                "MALFORMED_RESPONSE", "Official reading lacks the readings object"
            )
        values = normalize_region_values(readings.get("pm25_one_hourly"))
        parsed_items.append(OfficialPM25Item(observation_time, updated_time, values))
    return tuple(sorted(parsed_items, key=lambda row: row.observation_time))


def _default_fetch_json(
    url: str,
    headers: Mapping[str, str],
    timeout_seconds: float,
) -> Mapping[str, Any]:
    request = urllib.request.Request(url, headers=dict(headers), method="GET")
    try:
        with urllib.request.urlopen(request, timeout=timeout_seconds) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except TimeoutError as error:
        raise LivePM25SourceError("TIMEOUT", "Official PM2.5 API request timed out") from error
    except urllib.error.HTTPError as error:
        raise LivePM25SourceError(
            "OFFICIAL_API_UNAVAILABLE", f"Official PM2.5 API returned HTTP {error.code}"
        ) from error
    except urllib.error.URLError as error:
        raise LivePM25SourceError(
            "OFFICIAL_API_UNAVAILABLE", f"Official PM2.5 API is unavailable: {error.reason}"
        ) from error
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise LivePM25SourceError(
            "MALFORMED_RESPONSE", "Official PM2.5 API returned invalid JSON"
        ) from error
    if not isinstance(payload, Mapping):
        raise LivePM25SourceError("MALFORMED_RESPONSE", "Official API JSON is not an object")
    return payload


def fetch_official_pm25_latest(
    config: Mapping[str, Any],
    *,
    fetch_json: FetchJson | None = None,
    clock: Callable[[], datetime] | None = None,
    environment: Mapping[str, str] | None = None,
) -> LivePM25Latest:
    """Probe only the official latest reading without fetching the 168-hour history."""
    source = config.get("source")
    if not isinstance(source, Mapping):
        raise LivePM25SourceError("CONFIGURATION_ERROR", "Live source configuration is missing")
    endpoint = str(source.get("endpoint", ""))
    if not endpoint.startswith("https://"):
        raise LivePM25SourceError(
            "CONFIGURATION_ERROR", "Official PM2.5 endpoint must use HTTPS"
        )
    timeout = float(source.get("timeout_seconds", 0))
    if timeout <= 0:
        raise LivePM25SourceError(
            "CONFIGURATION_ERROR", "Live source timeout setting is invalid"
        )

    fetch = fetch_json or _default_fetch_json
    env = environment if environment is not None else os.environ
    key_name = str(source.get("api_key_environment_variable", ""))
    api_key = env.get(key_name, "") if key_name else ""
    headers = {"Accept": "application/json", "User-Agent": "pm25-phase7a-live-runtime/1"}
    if api_key:
        headers["x-api-key"] = api_key

    try:
        payload = fetch(endpoint, headers, timeout)
    except LivePM25SourceError:
        raise
    except TimeoutError as error:
        raise LivePM25SourceError("TIMEOUT", "Official PM2.5 API request timed out") from error
    except OSError as error:
        raise LivePM25SourceError(
            "OFFICIAL_API_UNAVAILABLE", f"Official PM2.5 API is unavailable: {error}"
        ) from error

    latest_items = parse_official_pm25_payload(payload)
    latest = max(latest_items, key=lambda row: row.observation_time)
    now = clock() if clock is not None else datetime.now(tz=SGT)
    retrieved_at = _sgt_timestamp(now, field="retrieval timestamp", require_hour=False)
    if retrieved_at + timedelta(seconds=60) < latest.observation_time:
        raise LivePM25SourceError(
            "FUTURE_OBSERVATION", "Official PM2.5 observation timestamp is in the future"
        )
    return LivePM25Latest(latest=latest, retrieved_at=retrieved_at)


def _dates_inclusive(start: date, end: date) -> tuple[date, ...]:
    return tuple(start + timedelta(days=offset) for offset in range((end - start).days + 1))


def fetch_official_pm25_history(
    config: Mapping[str, Any],
    *,
    fetch_json: FetchJson | None = None,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], datetime] | None = None,
    environment: Mapping[str, str] | None = None,
) -> LivePM25Capture:
    """Fetch the latest official reading and exact contiguous FG0 history."""
    source = config.get("source")
    if not isinstance(source, Mapping):
        raise LivePM25SourceError("CONFIGURATION_ERROR", "Live source configuration is missing")
    endpoint = str(source.get("endpoint", ""))
    if not endpoint.startswith("https://"):
        raise LivePM25SourceError(
            "CONFIGURATION_ERROR", "Official PM2.5 endpoint must use HTTPS"
        )
    timeout = float(source.get("timeout_seconds", 0))
    history_hours = int(source.get("history_hours", 0))
    max_pages = int(source.get("maximum_pages_per_day", 0))
    if timeout <= 0 or history_hours != 168 or max_pages <= 0:
        raise LivePM25SourceError(
            "CONFIGURATION_ERROR", "Live source timeout/history/page settings are invalid"
        )

    fetch = fetch_json or _default_fetch_json
    env = environment if environment is not None else os.environ
    key_name = str(source.get("api_key_environment_variable", ""))
    api_key = env.get(key_name, "") if key_name else ""
    headers = {"Accept": "application/json", "User-Agent": "pm25-phase7a-live-runtime/1"}
    if api_key:
        headers["x-api-key"] = api_key
    interval_key = (
        "minimum_request_interval_seconds_with_key"
        if api_key
        else "minimum_request_interval_seconds_without_key"
    )
    request_interval = float(source.get(interval_key, 0.0))
    if request_interval < 0:
        raise LivePM25SourceError(
            "CONFIGURATION_ERROR", "Live source request interval cannot be negative"
        )

    def request_json(url: str) -> Mapping[str, Any]:
        try:
            return fetch(url, headers, timeout)
        except LivePM25SourceError:
            raise
        except TimeoutError as error:
            raise LivePM25SourceError(
                "TIMEOUT", "Official PM2.5 API request timed out"
            ) from error
        except OSError as error:
            raise LivePM25SourceError(
                "OFFICIAL_API_UNAVAILABLE", f"Official PM2.5 API is unavailable: {error}"
            ) from error

    latest_payload = request_json(endpoint)
    latest_items = parse_official_pm25_payload(latest_payload)
    latest = max(latest_items, key=lambda row: row.observation_time)
    now = clock() if clock is not None else datetime.now(tz=SGT)
    retrieved_at = _sgt_timestamp(now, field="retrieval timestamp", require_hour=False)

    window_start = latest.observation_time - timedelta(hours=history_hours - 1)
    collected: dict[datetime, OfficialPM25Item] = {}
    for query_date in _dates_inclusive(window_start.date(), latest.observation_time.date()):
        pagination_token: str | None = None
        for _page_number in range(1, max_pages + 1):
            if request_interval:
                sleep(request_interval)
            query: dict[str, str] = {"date": query_date.isoformat()}
            if pagination_token:
                query["paginationToken"] = pagination_token
            url = f"{endpoint}?{urllib.parse.urlencode(query)}"
            payload = request_json(url)
            for item in parse_official_pm25_payload(payload):
                if item.observation_time in collected:
                    raise LivePM25SourceError(
                        "DUPLICATE_OBSERVATION",
                        f"Official history duplicates timestamp {item.observation_time.isoformat()}",
                    )
                collected[item.observation_time] = item
            data = payload.get("data")
            token = data.get("paginationToken") if isinstance(data, Mapping) else None
            pagination_token = str(token) if token else None
            if not pagination_token:
                break
        else:
            raise LivePM25SourceError(
                "MALFORMED_RESPONSE", f"Official history exceeded {max_pages} pages for one day"
            )

    expected_times = tuple(
        window_start + timedelta(hours=offset) for offset in range(history_hours)
    )
    missing = [value for value in expected_times if value not in collected]
    if missing:
        raise LivePM25SourceError(
            "INSUFFICIENT_HISTORY",
            f"Official source is missing {len(missing)} of {history_hours} required hourly observations",
        )
    history = tuple(collected[value] for value in expected_times)
    if history[-1].value_by_region() != latest.value_by_region():
        raise LivePM25SourceError(
            "MALFORMED_RESPONSE", "Latest and daily official PM2.5 payloads disagree"
        )
    if retrieved_at + timedelta(seconds=60) < latest.observation_time:
        raise LivePM25SourceError(
            "FUTURE_OBSERVATION", "Official PM2.5 observation timestamp is in the future"
        )

    return LivePM25Capture(
        source_id=str(source["source_id"]),
        source_name=str(source["source_name"]),
        source_url=endpoint,
        endpoint_identity=str(source["endpoint_identity"]),
        retrieved_at=retrieved_at,
        source_status="OFFICIAL",
        fallback_status="NOT_USED",
        latest=latest,
        history=history,
        unit=str(source["unit"]),
    )

"""Pure presentation helpers for the strict historical-replay demonstrator."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo

from pm25_forecasting.config import load_json_config
from pm25_forecasting.forecasting.contracts import (
    ForecastRequest,
    ForecastResult,
)
from pm25_forecasting.forecasting.cues import build_presentation_cue
from pm25_forecasting.forecasting.runtime import normalize_issue_time

EXPECTED_REGIONS = ("north", "south", "east", "west", "central")
EXPECTED_HORIZONS = (1, 3, 6)
DEFAULT_ISSUE_TIME = "2024-10-15T14:00:00+08:00"


@dataclass(frozen=True)
class ReplaySettings:
    """Selector values sourced from the authoritative replay runtime config."""

    timezone: str
    replay_fold: str
    start: datetime
    end: datetime
    default: datetime


@dataclass(frozen=True)
class DisplayRow:
    """One region's UI-ready values, derived only from ``ForecastResult``."""

    region: str
    current_pm25_ugm3: float | None
    forecast_1h_pm25_ugm3: float
    forecast_3h_pm25_ugm3: float
    forecast_6h_pm25_ugm3: float
    trend: str
    elevated_forecast: bool
    caution: str
    confidence: str
    status: str


ForecastFunction = Callable[[ForecastRequest], ForecastResult]


def load_replay_settings(config_path: Path) -> ReplaySettings:
    """Load UI selector settings from the same registry used by the runtime."""
    config = load_json_config(config_path)
    start = normalize_issue_time(config["replay_interval"]["start"])
    end = normalize_issue_time(config["replay_interval"]["end"])
    default = normalize_issue_time(DEFAULT_ISSUE_TIME)
    timezone = str(config["timezone"])
    if timezone != "Asia/Singapore":
        raise ValueError("The strict replay demonstrator requires Asia/Singapore")
    if not start <= default <= end:
        raise ValueError("The demonstrator default is outside the configured replay interval")
    return ReplaySettings(
        timezone=timezone,
        replay_fold=str(config["replay_fold"]),
        start=start,
        end=end,
        default=default,
    )


def selectable_hours(selected_date: date, settings: ReplaySettings) -> tuple[int, ...]:
    """Return exact hours within the config-derived replay interval for one date."""
    if selected_date < settings.start.date() or selected_date > settings.end.date():
        return ()
    first_hour = settings.start.hour if selected_date == settings.start.date() else 0
    last_hour = settings.end.hour if selected_date == settings.end.date() else 23
    return tuple(range(first_hour, last_hour + 1))


def build_issue_time(
    selected_date: date,
    selected_hour: int,
    settings: ReplaySettings,
) -> datetime:
    """Build one exact SGT issue time; runtime validation remains authoritative."""
    hours = selectable_hours(selected_date, settings)
    if selected_hour not in hours:
        raise ValueError("Selected date/hour is outside the strict replay interval")
    candidate = datetime.combine(
        selected_date,
        time(hour=selected_hour),
        tzinfo=ZoneInfo(settings.timezone),
    )
    return normalize_issue_time(candidate)


def request_historical_forecast(
    issue_time: datetime,
    forecast_function: ForecastFunction,
) -> ForecastResult:
    """Pass one request to the existing runtime without catching or changing errors."""
    request = ForecastRequest(issue_time=issue_time)
    result = forecast_function(request)
    if not isinstance(result, ForecastResult):
        raise TypeError("Forecast runtime did not return ForecastResult")
    return result


def _validate_complete_result(result: ForecastResult) -> None:
    if result.schema_version != "forecast_result_v1":
        raise ValueError("Unsupported forecast-result schema")
    if result.regions != EXPECTED_REGIONS:
        raise ValueError("ForecastResult does not contain the five canonical regions in order")
    if result.forecast_horizons_hours != EXPECTED_HORIZONS:
        raise ValueError("ForecastResult does not contain the 1h, 3h, and 6h horizons")


def build_display_rows(result: ForecastResult) -> tuple[DisplayRow, ...]:
    """Build five immutable display rows from ``ForecastResult`` only."""
    _validate_complete_result(result)
    observations = {row.region: row for row in result.current_historical_pm25}
    forecasts = {
        (point.region, point.horizon_hours): point for point in result.forecasts
    }
    trends = {row.region: row for row in result.derived_trend}
    expected_forecasts = {
        (region, horizon) for region in EXPECTED_REGIONS for horizon in EXPECTED_HORIZONS
    }
    if set(observations) != set(EXPECTED_REGIONS):
        raise ValueError("ForecastResult observations are incomplete")
    if set(forecasts) != expected_forecasts:
        raise ValueError("ForecastResult forecast points are incomplete")
    if set(trends) != set(EXPECTED_REGIONS):
        raise ValueError("ForecastResult trend records are incomplete")

    rows: list[DisplayRow] = []
    for region in EXPECTED_REGIONS:
        observation = observations[region]
        region_forecasts = [forecasts[(region, horizon)] for horizon in EXPECTED_HORIZONS]
        status = (
            "AVAILABLE"
            if observation.status == "AVAILABLE"
            and all(point.status == "AVAILABLE" for point in region_forecasts)
            else "PARTIAL"
        )
        cue = build_presentation_cue(
            observation,
            tuple(region_forecasts),
            trends[region],
            freshness="HISTORICAL_REPLAY",
        )
        rows.append(
            DisplayRow(
                region=region,
                current_pm25_ugm3=observation.pm25_ugm3,
                forecast_1h_pm25_ugm3=forecasts[(region, 1)].predicted_pm25_ugm3,
                forecast_3h_pm25_ugm3=forecasts[(region, 3)].predicted_pm25_ugm3,
                forecast_6h_pm25_ugm3=forecasts[(region, 6)].predicted_pm25_ugm3,
                trend=trends[region].direction or "NOT DERIVED",
                elevated_forecast=cue.elevated_forecast,
                caution=cue.caution,
                confidence=cue.confidence,
                status=status,
            )
        )
    return tuple(rows)


def build_chart_rows(result: ForecastResult) -> tuple[dict[str, str | float], ...]:
    """Return chart records sourced only from the current result."""
    records: list[dict[str, str | float]] = []
    for row in build_display_rows(result):
        values = (
            ("Current (t-1)", -1.0, "Historical observation", row.current_pm25_ugm3),
            ("+1h", 1.0, "Model forecast", row.forecast_1h_pm25_ugm3),
            ("+3h", 3.0, "Model forecast", row.forecast_3h_pm25_ugm3),
            ("+6h", 6.0, "Model forecast", row.forecast_6h_pm25_ugm3),
        )
        for stage, relative_hour, value_type, value in values:
            if value is not None:
                records.append(
                    {
                        "Region": row.region.title(),
                        "Stage": stage,
                        "Hours relative to issue time": relative_hour,
                        "Value type": value_type,
                        "PM2.5 concentration (µg/m³)": float(value),
                    }
                )
    return tuple(records)


def build_provenance_rows(result: ForecastResult) -> tuple[tuple[str, str], ...]:
    """Return compact provenance fields without exposing raw manifests."""
    return (
        ("Mode", result.mode),
        ("Issue time", result.issue_time.isoformat()),
        ("Timezone", result.timezone),
        ("Model family", f"{result.model_family} / {result.provenance.feature_group}"),
        ("Model version", result.model_version),
        ("Model pack", result.model_pack),
        ("Replay fold", result.replay_fold),
        ("Training cutoff", result.model_training_cutoff.isoformat()),
        ("Information cutoff", result.information_cutoff.isoformat()),
        ("Feature contract", f"{result.provenance.feature_count} features"),
        ("Feature-list SHA-256", result.provenance.ordered_feature_hash),
        ("Status", result.status),
    )


def forecast_json(result: ForecastResult) -> str:
    """Export the unchanged canonical runtime schema."""
    if result.schema_version != "forecast_result_v1":
        raise ValueError("Only forecast_result_v1 can be exported")
    return result.to_json(indent=2) + "\n"

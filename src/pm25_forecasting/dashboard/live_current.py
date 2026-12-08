"""Pure presentation helpers for the Phase 7A live/current runtime result."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from pm25_forecasting.dashboard.historical_replay import (
    EXPECTED_HORIZONS,
    EXPECTED_REGIONS,
)
from pm25_forecasting.forecasting.cues import build_presentation_cue
from pm25_forecasting.forecasting.live import LiveForecastRun


@dataclass(frozen=True)
class LiveStatusView:
    """Source, freshness, and runtime identity for the live status panel."""

    source_name: str
    source_status: str
    fallback_status: str
    observation_time: str
    issue_time: str
    retrieval_time: str
    age_minutes: float
    freshness: str
    stale_after_minutes: float
    operational_model: str


@dataclass(frozen=True)
class LiveDisplayRow:
    """One region's official observation and project-forecast values."""

    region: str
    observation_time: datetime
    current_pm25_ugm3: float
    target_1h: datetime
    forecast_1h_pm25_ugm3: float
    target_3h: datetime
    forecast_3h_pm25_ugm3: float
    target_6h: datetime
    forecast_6h_pm25_ugm3: float
    trend_cue: str
    elevated_forecast: bool
    caution: str
    confidence: str
    freshness: str
    status: str


LiveForecastFunction = Callable[[], LiveForecastRun]


def request_live_forecast(forecast_function: LiveForecastFunction) -> LiveForecastRun:
    """Call the Phase 7A runtime once and preserve its exact source-aware result."""
    result = forecast_function()
    if not isinstance(result, LiveForecastRun):
        raise TypeError("Live runtime did not return LiveForecastRun")
    validate_live_run(result)
    return result


def validate_live_run(run: LiveForecastRun) -> None:
    """Reject partial or mode-confused results before any live cards are built."""
    result = run.forecast_result
    if run.schema_version != "live_pm25_runtime_v1" or run.mode != "LIVE":
        raise ValueError("Unsupported live-result schema or mode")
    if result.mode != "LIVE":
        raise ValueError("Nested ForecastResult is not in LIVE mode")
    if result.regions != EXPECTED_REGIONS:
        raise ValueError("Live result does not contain the five canonical regions in order")
    if result.forecast_horizons_hours != EXPECTED_HORIZONS:
        raise ValueError("Live result does not contain the 1h, 3h, and 6h horizons")
    if len(result.current_historical_pm25) != 5 or len(result.forecasts) != 15:
        raise ValueError("Live result is incomplete; no partial cards may be rendered")
    if len(run.current_observations) != 5:
        raise ValueError("Live source observations are incomplete")
    source_regions = tuple(str(row.get("region", "")).lower() for row in run.current_observations)
    if source_regions != EXPECTED_REGIONS:
        raise ValueError("Live source observations are not in canonical region order")
    if run.freshness.classification not in {"FRESH", "STALE"}:
        raise ValueError("Live result has an unsupported freshness classification")
    if run.status != result.status:
        raise ValueError("Live wrapper and ForecastResult statuses disagree")


def build_live_status(run: LiveForecastRun) -> LiveStatusView:
    """Return the compact top-level source and freshness status."""
    validate_live_run(run)
    return LiveStatusView(
        source_name=str(run.source["source_name"]),
        source_status=str(run.source["source_status"]),
        fallback_status=str(run.source["fallback_status"]),
        observation_time=str(run.source["source_observation_timestamp"]),
        issue_time=run.forecast_result.issue_time.isoformat(),
        retrieval_time=str(run.source["retrieval_timestamp"]),
        age_minutes=float(run.freshness.age_seconds / 60.0),
        freshness=run.freshness.classification,
        stale_after_minutes=float(run.freshness.stale_after_minutes),
        operational_model=str(run.model_identity["operational_runtime_model"]),
    )


def build_live_display_rows(run: LiveForecastRun) -> tuple[LiveDisplayRow, ...]:
    """Build exactly five rows without recomputing features or predictions."""
    validate_live_run(run)
    result = run.forecast_result
    observations = {row.region: row for row in result.current_historical_pm25}
    forecasts = {
        (point.region, point.horizon_hours): point for point in result.forecasts
    }
    trends = {trend.region: trend for trend in result.derived_trend}
    expected = {
        (region, horizon) for region in EXPECTED_REGIONS for horizon in EXPECTED_HORIZONS
    }
    if set(observations) != set(EXPECTED_REGIONS) or set(forecasts) != expected:
        raise ValueError("Live observations or forecast points are incomplete")
    if set(trends) != set(EXPECTED_REGIONS):
        raise ValueError("Live trend records are incomplete")

    rows: list[LiveDisplayRow] = []
    for region in EXPECTED_REGIONS:
        observation = observations[region]
        if observation.pm25_ugm3 is None:
            raise ValueError(f"Live observation is missing for {region}")
        points = {h: forecasts[(region, h)] for h in EXPECTED_HORIZONS}
        direction = trends[region].direction
        trend_cue = f"{direction} TREND" if direction else "TREND UNAVAILABLE"
        cue = build_presentation_cue(
            observation,
            tuple(points[horizon] for horizon in EXPECTED_HORIZONS),
            trends[region],
            freshness=run.freshness.classification,
        )
        row_statuses = {observation.status, *(point.status for point in points.values())}
        expected_status = (
            "AVAILABLE"
            if run.freshness.classification == "FRESH"
            else "AVAILABLE_STALE_INPUT"
        )
        if row_statuses != {expected_status}:
            raise ValueError(f"Live availability status is inconsistent for {region}")
        rows.append(
            LiveDisplayRow(
                region=region,
                observation_time=observation.observation_time,
                current_pm25_ugm3=float(observation.pm25_ugm3),
                target_1h=points[1].target_time,
                forecast_1h_pm25_ugm3=points[1].predicted_pm25_ugm3,
                target_3h=points[3].target_time,
                forecast_3h_pm25_ugm3=points[3].predicted_pm25_ugm3,
                target_6h=points[6].target_time,
                forecast_6h_pm25_ugm3=points[6].predicted_pm25_ugm3,
                trend_cue=trend_cue,
                elevated_forecast=cue.elevated_forecast,
                caution=cue.caution,
                confidence=cue.confidence,
                freshness=run.freshness.classification,
                status=(
                    "AVAILABLE"
                    if run.freshness.classification == "FRESH"
                    else "STALE INPUT"
                ),
            )
        )
    return tuple(rows)


def build_live_chart_rows(
    run: LiveForecastRun, region: str
) -> tuple[dict[str, str | float], ...]:
    """Return one region's observation and forecast path with explicit value type."""
    selected = region.lower()
    rows = {row.region: row for row in build_live_display_rows(run)}
    if selected not in rows:
        raise ValueError(f"Unknown region: {region}")
    row = rows[selected]
    return (
        {
            "Type": "Official current observation",
            "Timestamp (SGT)": row.observation_time.isoformat(),
            "PM2.5 concentration (µg/m³)": row.current_pm25_ugm3,
        },
        {
            "Type": "Project forecast +1h",
            "Timestamp (SGT)": row.target_1h.isoformat(),
            "PM2.5 concentration (µg/m³)": row.forecast_1h_pm25_ugm3,
        },
        {
            "Type": "Project forecast +3h",
            "Timestamp (SGT)": row.target_3h.isoformat(),
            "PM2.5 concentration (µg/m³)": row.forecast_3h_pm25_ugm3,
        },
        {
            "Type": "Project forecast +6h",
            "Timestamp (SGT)": row.target_6h.isoformat(),
            "PM2.5 concentration (µg/m³)": row.forecast_6h_pm25_ugm3,
        },
    )


def build_live_provenance_rows(run: LiveForecastRun) -> tuple[tuple[str, str], ...]:
    """Expose source and both model identities without implying equivalence."""
    validate_live_run(run)
    result = run.forecast_result
    return (
        ("Source", str(run.source["source_name"])),
        ("Source endpoint", str(run.source["endpoint_identity"])),
        ("Source observation time", str(run.source["source_observation_timestamp"])),
        ("Forecast issue time", result.issue_time.isoformat()),
        ("Information cutoff", result.information_cutoff.isoformat()),
        ("Retrieval time", str(run.source["retrieval_timestamp"])),
        ("Freshness", run.freshness.classification),
        (
            "Scientific final-evaluation model identity",
            str(run.model_identity["scientific_final_evaluation_model"]),
        ),
        (
            "Operational runtime model identity",
            str(run.model_identity["operational_runtime_model"]),
        ),
        ("Operational model role", str(run.model_identity["operational_model_role"])),
        ("Same model artefacts", str(run.model_identity["same_model_artifacts"])),
        ("Deployment refit performed", str(run.model_identity["deployment_refit_performed"])),
        ("Feature contract", f"{result.provenance.feature_count} FG0_PM25 features"),
        ("Feature-list SHA-256", result.provenance.ordered_feature_hash),
        ("Result ID", result.result_id),
    )


_ERROR_MESSAGES = {
    "OFFICIAL_API_UNAVAILABLE": "The official PM2.5 source is unavailable. No live forecast was produced.",
    "TIMEOUT": "The official PM2.5 source timed out. No live forecast was produced.",
    "MALFORMED_RESPONSE": "The official source response was malformed. No live forecast was produced.",
    "MISSING_REGION": "The official source omitted one or more regions. No partial forecast was produced.",
    "DUPLICATE_REGION": "The official source repeated a region. No live forecast was produced.",
    "DUPLICATE_OBSERVATION": "The official source repeated an observation timestamp. No live forecast was produced.",
    "INSUFFICIENT_HISTORY": "There is not enough contiguous official history. No live forecast was produced.",
    "FUTURE_OBSERVATION": "The official source timestamp failed validation. No live forecast was produced.",
    "TIMESTAMP_ERROR": "An official source or retrieval timestamp failed validation. No live forecast was produced.",
    "FEATURE_CONTRACT_MISMATCH": "The live input does not match the frozen FG0 feature contract. No forecast was produced.",
    "MODEL_LOAD_FAILURE": "The verified operational model pack could not be loaded. No forecast was produced.",
    "MODEL_INFERENCE_FAILURE": "The operational model could not produce a valid five-region forecast.",
    "CONFIGURATION_ERROR": "The live runtime configuration is invalid. No forecast was produced.",
}


def live_error_view(error: Exception) -> tuple[str, str]:
    """Map runtime/source failures to a stable visible status and diagnostic detail."""
    code = str(getattr(error, "code", "UNEXPECTED_ERROR"))
    message = _ERROR_MESSAGES.get(
        code, "The live forecast could not be completed. No forecast was produced."
    )
    return code, message

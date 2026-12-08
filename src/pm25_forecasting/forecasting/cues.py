"""Deterministic, non-warning presentation cues for forecast consumers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from pm25_forecasting.forecasting.contracts import (
    ForecastPoint,
    HistoricalObservation,
    TrendResult,
)

ELEVATED_FORECAST_THRESHOLD_UGM3 = 55.0


@dataclass(frozen=True)
class PresentationCue:
    """Small operational cue set with explicit unavailable states."""

    trend: str
    elevated_forecast: bool
    elevated_threshold_ugm3: float
    rapid_rise: str
    confidence: str
    caution: str
    explanation: str

    def to_dict(self) -> dict[str, Any]:
        """Return a stable JSON-compatible representation."""
        return {
            "trend": self.trend,
            "elevated_forecast": self.elevated_forecast,
            "elevated_threshold_ugm3": self.elevated_threshold_ugm3,
            "threshold_comparison": "STRICTLY_GREATER_THAN",
            "rapid_rise": self.rapid_rise,
            "confidence": self.confidence,
            "caution": self.caution,
            "explanation": self.explanation,
            "claim_boundary": "INFORMATION_ONLY_NOT_WARNING_OR_HEALTH_GUIDANCE",
        }


def build_presentation_cue(
    observation: HistoricalObservation,
    forecasts: tuple[ForecastPoint, ...],
    trend: TrendResult,
    *,
    freshness: str,
) -> PresentationCue:
    """Build cues without inventing rapid-rise or confidence thresholds."""
    if not forecasts:
        raise ValueError("Presentation cue requires forecast points")
    if any(point.region != observation.region for point in forecasts):
        raise ValueError("Presentation cue inputs must refer to one region")
    if trend.region != observation.region:
        raise ValueError("Presentation cue trend must match the observation region")
    direction = trend.direction or "UNAVAILABLE"
    if direction not in {"RISING", "STABLE", "FALLING", "UNAVAILABLE"}:
        raise ValueError(f"Unsupported trend direction: {direction}")
    elevated = any(
        point.predicted_pm25_ugm3 > ELEVATED_FORECAST_THRESHOLD_UGM3
        for point in forecasts
    )
    stale = freshness == "STALE"
    caution = "CAUTION" if elevated or stale else "INFORMATION_ONLY"
    reasons: list[str] = []
    if elevated:
        reasons.append("one or more point forecasts exceed 55 µg/m³")
    if stale:
        reasons.append("the official input is stale")
    if not reasons:
        reasons.append("no elevated or stale-input cue is active")
    return PresentationCue(
        trend=direction,
        elevated_forecast=elevated,
        elevated_threshold_ugm3=ELEVATED_FORECAST_THRESHOLD_UGM3,
        rapid_rise="UNAVAILABLE_NO_FROZEN_OPERATIONAL_THRESHOLD",
        confidence="UNAVAILABLE_POINT_FORECAST_ONLY",
        caution=caution,
        explanation=(
            "; ".join(reasons)
            + ". Rapid-rise and confidence cues are not inferred without a frozen supported rule."
        ),
    )

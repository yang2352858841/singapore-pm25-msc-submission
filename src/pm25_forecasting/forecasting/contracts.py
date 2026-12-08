"""Model-independent contracts for historical forecast replay."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from typing import Any


def _timestamp(value: datetime) -> str:
    """Serialize a timezone-aware timestamp with an explicit numeric offset."""
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("Forecast contract timestamps must be timezone-aware")
    return value.isoformat()


@dataclass(frozen=True)
class ForecastRequest:
    """One model-independent request for a bounded historical replay."""

    issue_time: datetime
    mode: str = "HISTORICAL_REPLAY"
    model_family: str = "XGBOOST"
    model_pack: str | None = None
    requested_regions: tuple[str, ...] = (
        "north",
        "south",
        "east",
        "west",
        "central",
    )


@dataclass(frozen=True)
class ForecastPoint:
    """One region/horizon model-generated concentration forecast."""

    region: str
    horizon_hours: int
    target_time: datetime
    predicted_pm25_ugm3: float
    status: str

    def to_dict(self) -> dict[str, Any]:
        """Return the stable machine representation."""
        return {
            "region": self.region,
            "horizon_hours": self.horizon_hours,
            "target_time": _timestamp(self.target_time),
            "predicted_pm25_ugm3": self.predicted_pm25_ugm3,
            "status": self.status,
        }


@dataclass(frozen=True)
class HistoricalObservation:
    """Latest official historical observation legitimately available at issue time."""

    region: str
    observation_time: datetime
    pm25_ugm3: float | None
    unit: str
    status: str

    def to_dict(self) -> dict[str, Any]:
        """Return the stable machine representation."""
        return {
            "region": self.region,
            "observation_time": _timestamp(self.observation_time),
            "pm25_ugm3": self.pm25_ugm3,
            "unit": self.unit,
            "status": self.status,
        }


@dataclass(frozen=True)
class TrendResult:
    """A deterministic presentation-only interpretation of continuous forecasts."""

    region: str
    direction: str | None
    status: str
    method: str
    reference_time: datetime
    reference_pm25_ugm3: float | None
    comparison_horizon_hours: int
    comparison_pm25_ugm3: float | None
    interpretation: str

    def to_dict(self) -> dict[str, Any]:
        """Return the stable machine representation."""
        return {
            "region": self.region,
            "direction": self.direction,
            "status": self.status,
            "method": self.method,
            "reference_time": _timestamp(self.reference_time),
            "reference_pm25_ugm3": self.reference_pm25_ugm3,
            "comparison_horizon_hours": self.comparison_horizon_hours,
            "comparison_pm25_ugm3": self.comparison_pm25_ugm3,
            "interpretation": self.interpretation,
        }


@dataclass(frozen=True)
class ForecastProvenance:
    """Scientific and artefact lineage shared by all output consumers."""

    purpose: str
    source_dataset_id: str
    source_snapshot_id: str
    split_version: str
    feature_group: str
    feature_count: int
    ordered_feature_hash: str
    information_scenario: str
    artifact_sha256_by_horizon: dict[str, str]
    historical_checkpoint_id_by_horizon: dict[str, str]
    model_training_max_target_time_by_horizon: dict[str, str]
    development_period: bool
    out_of_sample_for_loaded_fold_model: bool
    final_holdout_accessed_by_runtime: bool
    eligible_for_final_holdout_claim: bool

    def to_dict(self) -> dict[str, Any]:
        """Return the stable machine representation."""
        return {
            "purpose": self.purpose,
            "source_dataset_id": self.source_dataset_id,
            "source_snapshot_id": self.source_snapshot_id,
            "split_version": self.split_version,
            "feature_group": self.feature_group,
            "feature_count": self.feature_count,
            "ordered_feature_hash": self.ordered_feature_hash,
            "information_scenario": self.information_scenario,
            "artifact_sha256_by_horizon": self.artifact_sha256_by_horizon,
            "historical_checkpoint_id_by_horizon": self.historical_checkpoint_id_by_horizon,
            "model_training_max_target_time_by_horizon": (
                self.model_training_max_target_time_by_horizon
            ),
            "development_period": self.development_period,
            "out_of_sample_for_loaded_fold_model": self.out_of_sample_for_loaded_fold_model,
            "final_holdout_accessed_by_runtime": self.final_holdout_accessed_by_runtime,
            "eligible_for_final_holdout_claim": self.eligible_for_final_holdout_claim,
        }


@dataclass(frozen=True)
class ForecastResult:
    """Stable result object consumed by CLI and future transport/UI adapters."""

    schema_version: str
    result_id: str
    mode: str
    issue_time: datetime
    timezone: str
    replay_fold: str
    model_family: str
    model_version: str
    model_pack: str
    model_training_cutoff: datetime
    information_cutoff: datetime
    regions: tuple[str, ...]
    forecast_horizons_hours: tuple[int, ...]
    current_historical_pm25: tuple[HistoricalObservation, ...]
    forecasts: tuple[ForecastPoint, ...]
    derived_trend: tuple[TrendResult, ...]
    status: str
    provenance: ForecastProvenance
    warnings: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        """Return a UI-independent stable JSON-compatible object."""
        return {
            "schema_version": self.schema_version,
            "result_id": self.result_id,
            "mode": self.mode,
            "issue_time": _timestamp(self.issue_time),
            "timezone": self.timezone,
            "replay_fold": self.replay_fold,
            "model_family": self.model_family,
            "model_version": self.model_version,
            "model_pack": self.model_pack,
            "training_cutoff": _timestamp(self.model_training_cutoff),
            "information_cutoff": _timestamp(self.information_cutoff),
            "regions": list(self.regions),
            "forecast_horizons_hours": list(self.forecast_horizons_hours),
            "current_historical_pm25": [
                observation.to_dict() for observation in self.current_historical_pm25
            ],
            "forecasts": [point.to_dict() for point in self.forecasts],
            "derived_trend": [trend.to_dict() for trend in self.derived_trend],
            "status": self.status,
            "provenance": self.provenance.to_dict(),
            "warnings": list(self.warnings),
        }

    def to_json(self, *, indent: int | None = 2) -> str:
        """Serialize with strict finite-number handling and deterministic keys."""
        return json.dumps(
            self.to_dict(),
            ensure_ascii=False,
            sort_keys=True,
            indent=indent,
            allow_nan=False,
        )

"""One lazy sequence path using frozen Scenario B calendar and split semantics."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from pm25_forecasting.data.historical_pm25 import REGIONS, SGT
from pm25_forecasting.evaluation.phase3b2_weather_comparison import (
    canonical_json_hash,
    nested_split_lookup,
    split_training_validation,
    stable_frame_hash,
)
from pm25_forecasting.features.pm25_features import _calendar_features, load_issue_history_wide

HOUR = pd.Timedelta(hours=1)
LOOKBACK = 168
CALENDAR = (
    "calendar_hour_sin",
    "calendar_hour_cos",
    "calendar_day_of_week_sin",
    "calendar_day_of_week_cos",
    "calendar_weekend",
    "calendar_month_sin",
    "calendar_month_cos",
)
KEYS = ["issue_time_sgt", "target_time_sgt", "region", "horizon_hours"]


def read_protocol(root: Path) -> dict[str, Any]:
    """Load the frozen declarative protocol, which is not training authorization."""
    return json.loads((root / "configs/phase5b_deep_temporal.json").read_text("utf-8"))


def exact_hour(value: Any) -> pd.Timestamp:
    """Reject ambiguous or unaligned timestamps instead of silently flooring them."""
    stamp = pd.Timestamp(value)
    if pd.isna(stamp) or stamp.tzinfo is None or stamp != stamp.floor("h"):
        raise ValueError("Expected a timezone-aware exact hourly timestamp")
    return stamp.tz_convert(SGT)


def check_development_request(issue: Any, horizon: int, protocol: dict) -> pd.Timestamp:
    """Reject holdout requests before opening any file."""
    stamp = exact_hour(issue)
    scope = protocol["scope"]
    if horizon not in scope["horizons_hours"]:
        raise ValueError("Horizon is outside the frozen protocol")
    target = stamp + horizon * HOUR
    if stamp >= exact_hour(scope["holdout_start"]) or target >= exact_hour(scope["holdout_start"]):
        raise ValueError("Final-holdout request rejected")
    if stamp < exact_hour(scope["training_issue_start"]) or target > exact_hour(
        scope["latest_permitted_development_prefix_end"]
    ):
        raise ValueError("Request is outside the authorized development interval")
    return stamp


def load_development_history(
    root: Path, last_issue: Any, horizon: int, protocol: dict
) -> pd.DataFrame:
    """Reuse the bounded loader, capped in 2024; never hash its source container."""
    issue = check_development_request(last_issue, horizon, protocol)
    end = issue + horizon * HOUR
    start = exact_hour(protocol["scope"]["earliest_context"])
    manifest = json.loads(
        (root / "experiments/manifests/phase2_chronological_splits.json").read_text("utf-8")
    )
    if manifest["split_version"] != protocol["scope"]["split_version"]:
        raise ValueError("Superseded split version")
    if exact_hour(manifest["final_holdout"]["start"]) != exact_hour(
        protocol["scope"]["holdout_start"]
    ):
        raise ValueError("Holdout boundary mismatch")
    config = json.loads((root / "configs/forecast_vertical_slice_v0.json").read_text("utf-8"))
    return load_issue_history_wide(
        root / config["historical_input"]["wide_path"],
        manifest,
        end + HOUR,
        lookback_hours=int((end - start) / HOUR) + 1,
    )


def stage_intervals(split: dict) -> dict[str, tuple[pd.Timestamp, pd.Timestamp]]:
    """Derive only the frozen 30-day tail; never regenerate inner/outer dates."""
    intervals = {
        key: (exact_hour(split[f"{key}_start"]), exact_hour(split[f"{key}_end"]))
        for key in ("inner_training", "inner_validation", "outer_training", "outer_validation")
    }
    a, b = intervals["inner_training"]
    e = b - pd.Timedelta(days=30) + HOUR
    intervals["epoch_training"] = (a, e - 7 * HOUR)
    intervals["epoch_validation"] = (e, b)
    for train, valid in (
        ("epoch_training", "epoch_validation"),
        ("inner_training", "inner_validation"),
        ("outer_training", "outer_validation"),
    ):
        start, end = intervals[train]
        vstart, vend = intervals[valid]
        if end - start < pd.Timedelta(days=730) or end + 7 * HOUR != vstart or vend < vstart:
            raise ValueError("Frozen chronology/minimum span/six-hour embargo failed")
    if intervals["inner_validation"][1] != intervals["outer_training"][1]:
        raise ValueError("Inner selection is not inside outer training")
    if split["shared_embargo_hours"] != 6 or split["outer_validation_used_for_parameter_selection"]:
        raise ValueError("Outer validation must never control selection")
    return intervals


def load_splits(root: Path, protocol: dict) -> dict:
    """Validate all 18 existing cells with the authoritative lookup."""
    manifest = json.loads((root / protocol["scope"]["nested_split_manifest"]).read_text("utf-8"))
    if (
        manifest["source_split_version"] != protocol["scope"]["split_version"]
        or manifest["approved_outer_folds"] != protocol["scope"]["outer_folds"]
        or manifest["inner_validation_days"] != 90
        or manifest["outer_validation_used_for_selection"]
    ):
        raise ValueError("Frozen nested split contract mismatch")
    lookup = nested_split_lookup(manifest)
    for (_, horizon), split in lookup.items():
        stage_intervals(split)
        check_development_request(split["outer_validation_end"], horizon, protocol)
    return lookup


def partition_rows(
    rows: pd.DataFrame, split: dict, stage: str
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Reuse existing inner/outer slicing and individual target embargo checks."""
    intervals = stage_intervals(split)
    if stage == "epoch":
        adapted = dict(split)
        for role in ("training", "validation"):
            adapted[f"inner_{role}_start"], adapted[f"inner_{role}_end"] = intervals[
                f"epoch_{role}"
            ]
        return split_training_validation(rows, adapted, "inner")
    if stage not in {"inner", "outer"}:
        raise ValueError("Unknown neural stage")
    return split_training_validation(rows, split, stage)


class SequenceBuilder:
    """One hourly matrix with timestamp joins and lazy windows."""

    def __init__(self, history: pd.DataFrame, protocol: dict):
        self.protocol = protocol
        stamps = pd.DatetimeIndex(pd.to_datetime(history["timestamp_sgt"], utc=True)).tz_convert(
            SGT
        )
        if stamps.empty or not stamps.is_monotonic_increasing or not stamps.is_unique:
            raise ValueError("History timestamps must be ordered and unique")
        if not (stamps == stamps.floor("h")).all():
            raise ValueError("History must use exact hours")
        if stamps[-1] > exact_hour(protocol["scope"]["latest_permitted_development_prefix_end"]):
            raise ValueError("History exceeds the development boundary")
        if any(region not in history for region in REGIONS):
            raise ValueError("History must contain all five regions")
        values = history[REGIONS].to_numpy(dtype=np.float64)
        if np.isinf(values).any() or (values[np.isfinite(values)] < 0).any():
            raise ValueError("Invalid PM2.5 observation")
        frame = pd.DataFrame(values, index=stamps, columns=REGIONS)
        frame = frame.reindex(pd.date_range(stamps[0], stamps[-1], freq="h"))
        self.times = frame.index
        self.values = frame.to_numpy(copy=True)
        self.values.flags.writeable = False

    def input_window(self, issue: Any) -> tuple[pd.DatetimeIndex, np.ndarray]:
        """Return exactly [t-168,t-1], independently of the target join."""
        issue = check_development_request(issue, 1, self.protocol)
        position = self.times.get_indexer([issue])[0]
        if position < LOOKBACK:
            raise ValueError("Insufficient 168-hour history")
        times = self.times[position - LOOKBACK : position]
        values = self.values[position - LOOKBACK : position]
        validate_window(times, values, issue)
        return times, values

    def targets(self, issues: pd.DatetimeIndex, horizon: int) -> pd.DataFrame:
        """Exact direct timestamp joins; exclude only missing target values."""
        if issues.empty or not issues.is_unique or not issues.is_monotonic_increasing:
            raise ValueError("Requested issues must be ordered and unique")
        for stamp in (issues[0], issues[-1]):
            check_development_request(stamp, horizon, self.protocol)
        if issues.tz is None or not (issues == issues.floor("h")).all():
            raise ValueError("Issues must be timezone-aware exact hours")
        # Match the named timezone dtype used by the frozen Phase 3 CSV loader.
        issues = issues.tz_convert("Asia/Singapore")
        positions = self.times.get_indexer(issues)
        targets = issues + horizon * HOUR
        target_positions = self.times.get_indexer(targets)
        if (positions < LOOKBACK).any() or (target_positions < 0).any():
            raise ValueError("Missing sequence context or target timestamps")
        rows = pd.DataFrame(
            {
                "issue_time_sgt": issues.repeat(5),
                "target_time_sgt": targets.repeat(5),
                "region": np.tile(REGIONS, len(issues)),
                "horizon_hours": horizon,
                "target_pm25_ugm3": self.values[target_positions].reshape(-1),
            }
        )
        return rows.loc[rows.target_pm25_ugm3.notna()].reset_index(drop=True)


def validate_window(times: pd.DatetimeIndex, values: np.ndarray, issue: Any) -> None:
    """Reject malformed windows and every predictor at or after issue time."""
    issue = exact_hour(issue)
    expected = pd.date_range(issue - LOOKBACK * HOUR, issue - HOUR, freq="h")
    if values.shape != (LOOKBACK, 5) or not times.equals(expected):
        raise ValueError("Malformed sequence: require 168 five-region hours ending at t-1")
    if np.isinf(values).any():
        raise ValueError("Infinite sequence value")


@dataclass(frozen=True)
class TrainingScaler:
    """Stage-specific statistics with training-observation provenance."""

    metadata: dict

    def transform(self, values: np.ndarray) -> np.ndarray:
        """Mean imputation maps to standardized zero with mask zero."""
        if values.shape[-1] != 5 or np.isinf(values).any():
            raise ValueError("Invalid scaler input")
        observed = np.isfinite(values)
        z = np.where(
            observed, (values - self.metadata["mean"]) / self.metadata["effective_scale"], 0
        )
        return np.concatenate((z, observed), axis=-1).astype(np.float32)


def fit_scaler(
    builder: SequenceBuilder, training: pd.DataFrame, split: dict, stage: str, provenance: dict
) -> TrainingScaler:
    """Fit deduplicated input union; exclude pre-start context and target-only values."""
    intervals = stage_intervals(split)
    if stage not in {"epoch", "inner", "outer"}:
        raise ValueError("Scaler fitting is restricted to training stages")
    start, end = intervals[f"{stage}_training"]
    if training.empty or not training.issue_time_sgt.between(start, end).all():
        raise ValueError("Validation-only rows cannot fit scaler statistics")
    if not (training.target_time_sgt < intervals[f"{stage}_validation"][0]).all():
        raise ValueError("Training target crosses validation boundary")
    # Difference-array union avoids counting overlapping windows/target regions repeatedly.
    positions = builder.times.get_indexer(training.issue_time_sgt.unique())
    if (positions < LOOKBACK).any():
        raise ValueError("Training input history missing")
    difference = np.zeros(len(builder.times) + 1, dtype=np.int64)
    np.add.at(difference, positions - LOOKBACK, 1)
    np.add.at(difference, positions, -1)
    union = np.cumsum(difference[:-1]) > 0
    union &= (builder.times >= start) & (builder.times <= training.issue_time_sgt.max() - HOUR)
    values, times = builder.values[union], builder.times[union]
    counts = np.isfinite(values).sum(axis=0)
    if (counts < 2).any():
        raise ValueError("At least two finite training observations per region required")
    mean, std = np.nanmean(values, axis=0), np.nanstd(values, axis=0, ddof=0)
    constant = std < 1e-8
    digest = hashlib.sha256()
    for i, region in enumerate(REGIONS):
        digest.update(region.encode())
        digest.update(times[np.isfinite(values[:, i])].asi8.tobytes())
    metadata = {
        **provenance,
        "fold": split["outer_fold"],
        "horizon": split["horizon_hours"],
        "stage": stage,
        "region_order": REGIONS,
        "finite_count": counts.tolist(),
        "mean": mean.tolist(),
        "std": std.tolist(),
        "effective_scale": np.where(constant, 1.0, std).tolist(),
        "constant_flag": constant.tolist(),
        "min_source_time": times.min().isoformat(),
        "max_source_time": times.max().isoformat(),
        "fit_observation_key_hash": digest.hexdigest(),
        "missing_count": (len(values) - counts).tolist(),
        "missing_rate": (1 - counts / len(values)).tolist(),
        "training_row_hash": stable_frame_hash(training, KEYS),
        "training_interval": [start.isoformat(), end.isoformat()],
        "actual_training_interval": [
            training.issue_time_sgt.min().isoformat(),
            training.issue_time_sgt.max().isoformat(),
        ],
        "missingness_policy": builder.protocol["representation"]["missing_features"],
    }
    return TrainingScaler(metadata)


class SequenceDataset:
    """Array-backed lazy batches in issue-time then canonical target-region order."""

    def __init__(self, builder: SequenceBuilder, rows: pd.DataFrame, scaler: TrainingScaler):
        if rows.empty or rows.duplicated(KEYS).any():
            raise ValueError("Empty or duplicate target rows")
        if not set(rows.region).issubset(REGIONS):
            raise ValueError("Unknown target-region identity")
        if not (
            rows.target_time_sgt
            == rows.issue_time_sgt + pd.to_timedelta(rows.horizon_hours, unit="h")
        ).all():
            raise ValueError("Incorrect direct target timestamps")
        if rows.horizon_hours.nunique() != 1 or not np.isfinite(rows.target_pm25_ugm3).all():
            raise ValueError("One direct horizon and finite targets required")
        for stamp in (rows.issue_time_sgt.min(), rows.issue_time_sgt.max()):
            check_development_request(stamp, int(rows.horizon_hours.iloc[0]), builder.protocol)
        order = rows.region.map({region: i for i, region in enumerate(REGIONS)})
        self.rows = (
            rows.assign(_region_order=order)
            .sort_values(["issue_time_sgt", "_region_order"])
            .drop(columns="_region_order")
            .reset_index(drop=True)
        )
        self.positions = builder.times.get_indexer(self.rows.issue_time_sgt)
        if (self.positions < LOOKBACK).any():
            raise ValueError("Insufficient sequence history")
        self.region_ids = self.rows.region.map({r: i for i, r in enumerate(REGIONS)}).to_numpy()
        target_positions = builder.times.get_indexer(self.rows.target_time_sgt)
        if (target_positions < 0).any() or not np.array_equal(
            builder.values[target_positions, self.region_ids], self.rows.target_pm25_ugm3.to_numpy()
        ):
            raise ValueError("Target values disagree with authoritative timestamp/region join")
        self.scaler = scaler
        self.matrix = scaler.transform(builder.values)
        calendar = _calendar_features(pd.DatetimeIndex(self.rows.issue_time_sgt))
        self.static = np.column_stack(
            (np.eye(5, dtype=np.float32)[self.region_ids], *[calendar[name] for name in CALENDAR])
        ).astype(np.float32)
        self.y = self.rows.target_pm25_ugm3.to_numpy(dtype=np.float32).reshape(-1, 1)

    def __len__(self) -> int:
        return len(self.rows)

    def batch(self, start: int, stop: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Materialize only a minibatch, never the full overlapping sequence cube."""
        positions = self.positions[start:stop, None] + np.arange(-LOOKBACK, 0)
        return self.matrix[positions], self.static[start:stop], self.y[start:stop]


def input_schema_hash(protocol: dict) -> str:
    """Bind channel/static ordering and representation to checkpoints."""
    return canonical_json_hash(protocol["representation"])

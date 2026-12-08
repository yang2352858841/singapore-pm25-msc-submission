"""Deterministic, leakage-safe PM2.5-only features for Phase 3."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from pm25_forecasting.data.historical_pm25 import REGIONS, SGT

METADATA_COLUMNS = [
    "issue_time_sgt",
    "target_time_sgt",
    "horizon_hours",
    "region",
    "target_pm25_ugm3",
    "issue_quality_flag",
    "target_quality_flag",
]

MAXIMUM_FG0_LOOKBACK_HOURS = 168


def load_pre_holdout_wide(
    path: Path,
    split_manifest: dict[str, Any],
) -> pd.DataFrame:
    """Load exactly the rows before the sealed holdout, never the holdout values.

    The processed table is a complete, ordered hourly grid. The row count is
    derived only from manifest timestamps and passed to ``read_csv(nrows=...)``.
    Consequently pandas is never asked to load the first sealed-holdout row.
    """
    data_start = pd.Timestamp(split_manifest["data_start"])
    holdout_start = pd.Timestamp(split_manifest["final_holdout"]["start"])
    hours = (holdout_start - data_start) / pd.Timedelta(hours=1)
    if hours != int(hours) or hours <= 0:
        raise ValueError("Manifest does not define an integral pre-holdout hourly range")

    nrows = int(hours)
    dtype_map = {
        "timestamp_raw": "string",
        "timestamp_parse_note": "string",
        "quality_flag": "string",
        "source_dataset_id": "string",
        "source_snapshot_id": "string",
        "retrieved_at_sgt": "string",
    }
    wide = pd.read_csv(path, nrows=nrows, dtype=dtype_map, low_memory=False)
    if len(wide) != nrows:
        raise ValueError(f"Expected {nrows} pre-holdout rows but loaded {len(wide)}")
    wide["timestamp_sgt"] = pd.to_datetime(wide["timestamp_sgt"], utc=True).dt.tz_convert(SGT)
    for region in REGIONS:
        wide[region] = pd.to_numeric(wide[region], errors="coerce")
    wide = wide.sort_values("timestamp_sgt").reset_index(drop=True)

    expected_end = holdout_start - pd.Timedelta(hours=1)
    if wide["timestamp_sgt"].iloc[0] != data_start:
        raise ValueError("Pre-holdout data start does not match the split manifest")
    if wide["timestamp_sgt"].iloc[-1] != expected_end:
        raise ValueError("Pre-holdout loader did not stop immediately before the sealed holdout")
    if (wide["timestamp_sgt"] >= holdout_start).any():
        raise ValueError("Sealed-holdout row entered the development dataframe")
    if not (wide["timestamp_sgt"].diff().dropna() == pd.Timedelta(hours=1)).all():
        raise ValueError("Development input is not a complete hourly grid")
    return wide


def load_issue_history_wide(
    path: Path,
    split_manifest: dict[str, Any],
    issue_time: pd.Timestamp,
    *,
    lookback_hours: int = MAXIMUM_FG0_LOOKBACK_HOURS,
) -> pd.DataFrame:
    """Load only the Scenario-B history ending one hour before ``issue_time``.

    The processed input is an ordered hourly CSV.  ``nrows`` is derived from
    the frozen data start and the requested information cutoff, so pandas is
    never asked to read the issue-time row, a target-time row, or the sealed
    final holdout.  Only the final lookback window is retained in memory.
    """
    issue = pd.Timestamp(issue_time)
    if issue.tzinfo is None or issue != issue.floor("h"):
        raise ValueError("issue_time must be timezone-aware and aligned to an exact hour")
    issue = issue.tz_convert(SGT)
    data_start = pd.Timestamp(split_manifest["data_start"]).tz_convert(SGT)
    holdout_start = pd.Timestamp(split_manifest["final_holdout"]["start"]).tz_convert(SGT)
    information_cutoff = issue - pd.Timedelta(hours=1)
    if issue >= holdout_start:
        raise ValueError("issue_time is inside the sealed final holdout")
    if information_cutoff < data_start:
        raise ValueError("issue_time precedes the available historical input")

    elapsed_hours = (information_cutoff - data_start) / pd.Timedelta(hours=1)
    if elapsed_hours != int(elapsed_hours):
        raise ValueError("issue_time does not align with the frozen hourly grid")
    nrows = int(elapsed_hours) + 1
    usecols = ["timestamp_sgt", "quality_flag", *REGIONS]
    history = pd.read_csv(path, nrows=nrows, usecols=usecols, low_memory=False)
    if len(history) != nrows:
        raise ValueError(f"Expected {nrows} bounded historical rows but loaded {len(history)}")
    history["timestamp_sgt"] = pd.to_datetime(history["timestamp_sgt"], utc=True).dt.tz_convert(
        SGT
    )
    for region in REGIONS:
        history[region] = pd.to_numeric(history[region], errors="coerce")
    history = history.sort_values("timestamp_sgt").reset_index(drop=True)
    if history.iloc[0]["timestamp_sgt"] != data_start:
        raise ValueError("Historical input start does not match the frozen split manifest")
    if history.iloc[-1]["timestamp_sgt"] != information_cutoff:
        raise ValueError("Bounded loader did not stop at the Scenario-B information cutoff")
    if (history["timestamp_sgt"] >= issue).any():
        raise ValueError("Issue-time or future PM2.5 entered the historical input")

    window = history.tail(lookback_hours).reset_index(drop=True)
    expected_start = issue - pd.Timedelta(hours=lookback_hours)
    if len(window) != lookback_hours or window.iloc[0]["timestamp_sgt"] != expected_start:
        raise ValueError(f"Insufficient history: exactly {lookback_hours} hourly rows are required")
    if not (window["timestamp_sgt"].diff().dropna() == pd.Timedelta(hours=1)).all():
        raise ValueError("Historical input is not a complete hourly grid")
    return window


def build_issue_feature_rows(
    history: pd.DataFrame,
    issue_time: pd.Timestamp,
    config: dict[str, Any],
    ordered_feature_names: list[str],
) -> pd.DataFrame:
    """Build the five exact FG0 rows for one Scenario-B issue time.

    This adapter deliberately delegates all feature calculations to
    :func:`build_feature_table`; it adds only an empty issue-time shell so that
    the bulk implementation can emit the requested row without observing
    ``y(t)``.
    """
    issue = pd.Timestamp(issue_time)
    if issue.tzinfo is None or issue != issue.floor("h"):
        raise ValueError("issue_time must be timezone-aware and aligned to an exact hour")
    issue = issue.tz_convert(SGT)
    required = {"timestamp_sgt", "quality_flag", *REGIONS}
    missing = sorted(required.difference(history.columns))
    if missing:
        raise ValueError(f"Historical input lacks required columns: {missing}")

    bounded = history[list(required)].copy()
    bounded["timestamp_sgt"] = pd.to_datetime(bounded["timestamp_sgt"], utc=True).dt.tz_convert(
        SGT
    )
    bounded = bounded.sort_values("timestamp_sgt").reset_index(drop=True)
    expected_index = pd.date_range(
        issue - pd.Timedelta(hours=MAXIMUM_FG0_LOOKBACK_HOURS),
        issue - pd.Timedelta(hours=1),
        freq="h",
        tz=SGT,
    )
    if len(bounded) != MAXIMUM_FG0_LOOKBACK_HOURS or not bounded[
        "timestamp_sgt"
    ].reset_index(drop=True).equals(pd.Series(expected_index, name="timestamp_sgt")):
        raise ValueError(
            "Historical input must contain exactly the complete t-168h through t-1h window"
        )
    if (bounded["timestamp_sgt"] >= issue).any():
        raise ValueError("Issue-time or future PM2.5 entered feature construction")

    shell = {"timestamp_sgt": issue, "quality_flag": "strict_replay_issue_shell"}
    shell.update({region: np.nan for region in REGIONS})
    builder_input = pd.concat([bounded, pd.DataFrame([shell])], ignore_index=True)
    rows = build_feature_table(builder_input, config, include_current_own=False)
    rows = rows[rows["issue_time_sgt"] == issue].copy()

    expected_names = feature_columns(config, "D", "cyclical")
    if ordered_feature_names != expected_names:
        raise ValueError("Requested FG0 feature order does not match the executable contract")
    if len(rows) != len(REGIONS) or set(rows["region"]) != set(REGIONS):
        raise ValueError("Feature construction did not produce exactly five regional rows")
    rows = rows.set_index("region").loc[REGIONS].reset_index()
    rows[ordered_feature_names] = rows[ordered_feature_names].astype("float32")
    if any(str(rows[name].dtype) != "float32" for name in ordered_feature_names):
        raise ValueError("FG0 runtime features must all be float32")
    return rows[["issue_time_sgt", "region", *ordered_feature_names]]


def _calendar_features(index: pd.DatetimeIndex) -> dict[str, np.ndarray]:
    hour = index.hour.astype(np.float32)
    day = index.dayofweek.astype(np.float32)
    month = index.month.astype(np.float32)
    return {
        "calendar_hour": hour,
        "calendar_day_of_week": day,
        "calendar_weekend": (day >= 5).astype(np.float32),
        "calendar_month": month,
        "calendar_hour_sin": np.sin(2 * np.pi * hour / 24).astype(np.float32),
        "calendar_hour_cos": np.cos(2 * np.pi * hour / 24).astype(np.float32),
        "calendar_day_of_week_sin": np.sin(2 * np.pi * day / 7).astype(np.float32),
        "calendar_day_of_week_cos": np.cos(2 * np.pi * day / 7).astype(np.float32),
        "calendar_month_sin": np.sin(2 * np.pi * (month - 1) / 12).astype(np.float32),
        "calendar_month_cos": np.cos(2 * np.pi * (month - 1) / 12).astype(np.float32),
    }


def build_feature_table(
    wide: pd.DataFrame,
    config: dict[str, Any],
    *,
    include_current_own: bool = False,
) -> pd.DataFrame:
    """Build the pooled regional Phase 3 feature table.

    All lags use ``issue_time - lag``. Every rolling statistic uses
    ``series.shift(1).rolling(...)`` with a complete-window requirement.
    ``include_current_own`` adds only the row region's value at issue time;
    current cross-region values are never added by this function.
    """
    indexed = wide.set_index("timestamp_sgt").sort_index()
    index = pd.DatetimeIndex(indexed.index)
    own_lags = [int(value) for value in config["own_region_lags_hours"]]
    cross_lags = [int(value) for value in config["cross_region_lags_hours"]]
    windows = [int(value) for value in config["rolling_windows_hours"]]
    stats = [str(value) for value in config["rolling_statistics"]]
    calendar = _calendar_features(index)
    frames: list[pd.DataFrame] = []

    shifted_by_source = {
        (source_region, lag): indexed[source_region].astype(float).shift(lag).astype("float32")
        for source_region in REGIONS
        for lag in sorted(set(own_lags + cross_lags))
    }

    for region in REGIONS:
        series = indexed[region].astype(float)
        data: dict[str, Any] = {
            "issue_time_sgt": index,
            "region": np.repeat(region, len(index)),
            "issue_quality_flag": indexed["quality_flag"].astype("string").to_numpy(),
        }

        if include_current_own:
            data["own_pm25_current"] = series.astype("float32").to_numpy()

        for represented_region in REGIONS:
            data[f"region_{represented_region}"] = np.full(
                len(index), np.float32(region == represented_region), dtype="float32"
            )

        for lag in own_lags:
            data[f"own_pm25_lag_{lag}h"] = shifted_by_source[(region, lag)].to_numpy()

        shifted = series.shift(1)
        for window in windows:
            rolling = shifted.rolling(window=window, min_periods=window)
            aggregations = {
                "mean": rolling.mean,
                "median": rolling.median,
                "std": rolling.std,
                "min": rolling.min,
                "max": rolling.max,
            }
            for statistic in stats:
                if statistic not in aggregations:
                    raise ValueError(f"Unsupported rolling statistic: {statistic}")
                data[f"own_pm25_roll_{window}h_{statistic}"] = (
                    aggregations[statistic]().astype("float32").to_numpy()
                )

        for name, values in calendar.items():
            data[name] = values

        for source_region in REGIONS:
            for lag in cross_lags:
                name = f"cross_{source_region}_pm25_lag_{lag}h"
                if source_region == region:
                    data[name] = np.full(len(index), np.nan, dtype="float32")
                else:
                    data[name] = shifted_by_source[(source_region, lag)].to_numpy()

        frames.append(pd.DataFrame(data))

    return pd.concat(frames, ignore_index=True).sort_values(
        ["issue_time_sgt", "region"], ignore_index=True
    )


def build_direct_target(
    feature_table: pd.DataFrame,
    wide: pd.DataFrame,
    horizon_hours: int,
) -> pd.DataFrame:
    """Attach the direct same-region target at issue time plus the horizon."""
    indexed = wide.set_index("timestamp_sgt").sort_index()
    frames: list[pd.DataFrame] = []
    for region in REGIONS:
        region_frame = feature_table[feature_table["region"] == region].copy()
        target = indexed[region].astype(float).shift(-horizon_hours)
        target_flags = indexed["quality_flag"].astype("string").shift(-horizon_hours)
        region_frame["horizon_hours"] = int(horizon_hours)
        region_frame["target_time_sgt"] = region_frame["issue_time_sgt"] + pd.Timedelta(
            hours=horizon_hours
        )
        region_frame["target_pm25_ugm3"] = target.to_numpy(dtype="float32")
        region_frame["target_quality_flag"] = target_flags.to_numpy()
        frames.append(region_frame)
    out = pd.concat(frames, ignore_index=True).sort_values(
        ["issue_time_sgt", "region"], ignore_index=True
    )
    expected = out["issue_time_sgt"] + pd.to_timedelta(out["horizon_hours"], unit="h")
    if not (out["target_time_sgt"] == expected).all():
        raise ValueError("Direct target alignment failure")
    return out


def feature_columns(
    config: dict[str, Any],
    feature_group: str,
    calendar_encoding: str = "raw",
    *,
    include_current_own: bool = False,
) -> list[str]:
    """Return the deterministic ordered columns for a Phase 3 feature group."""
    region_columns = [f"region_{region}" for region in REGIONS]
    own = [f"own_pm25_lag_{lag}h" for lag in config["own_region_lags_hours"]]
    if include_current_own:
        own = ["own_pm25_current", *own]
    rolling = [
        f"own_pm25_roll_{window}h_{statistic}"
        for window in config["rolling_windows_hours"]
        for statistic in config["rolling_statistics"]
    ]
    if calendar_encoding == "raw":
        calendar = [
            "calendar_hour",
            "calendar_day_of_week",
            "calendar_weekend",
            "calendar_month",
        ]
    elif calendar_encoding == "cyclical":
        calendar = [
            "calendar_hour_sin",
            "calendar_hour_cos",
            "calendar_day_of_week_sin",
            "calendar_day_of_week_cos",
            "calendar_weekend",
            "calendar_month_sin",
            "calendar_month_cos",
        ]
    else:
        raise ValueError(f"Unsupported calendar encoding: {calendar_encoding}")
    cross = [
        f"cross_{source_region}_pm25_lag_{lag}h"
        for source_region in REGIONS
        for lag in config["cross_region_lags_hours"]
    ]
    groups = {
        "A": region_columns + own,
        "B": region_columns + own + rolling,
        "C": region_columns + own + rolling + calendar,
        "D": region_columns + own + rolling + calendar + cross,
    }
    if feature_group not in groups:
        raise ValueError(f"Unknown feature group: {feature_group}")
    return groups[feature_group]


def create_feature_manifest(
    config: dict[str, Any],
    *,
    include_current_own: bool = False,
) -> dict[str, Any]:
    """Create machine-readable feature provenance for every generated feature."""
    missing_rule = config["missing_feature_rule"]
    entries: list[dict[str, Any]] = []
    for region in REGIONS:
        entries.append(
            {
                "feature_name": f"region_{region}",
                "feature_family": "region_identity",
                "source_region": region,
                "source_variable": "region",
                "lag_hours": 0,
                "rolling_window_hours": None,
                "aggregation": "one_hot",
                "source_timestamp_rule": "known_at_issue_time",
                "information_availability_class": "static_non_observation",
                "earliest_data_requirement_hours": 0,
                "missing_value_rule": "never_missing",
            }
        )
    if include_current_own:
        entries.append(
            {
                "feature_name": "own_pm25_current",
                "feature_family": "own_region_current",
                "source_region": "row_region",
                "source_variable": "pm25_ugm3",
                "lag_hours": 0,
                "rolling_window_hours": None,
                "aggregation": "none",
                "source_timestamp_rule": "issue_time",
                "information_availability_class": "timestamped_observation",
                "earliest_data_requirement_hours": 0,
                "missing_value_rule": missing_rule,
            }
        )
    for lag in config["own_region_lags_hours"]:
        entries.append(
            {
                "feature_name": f"own_pm25_lag_{lag}h",
                "feature_family": "own_region_lag",
                "source_region": "row_region",
                "source_variable": "pm25_ugm3",
                "lag_hours": int(lag),
                "rolling_window_hours": None,
                "aggregation": "none",
                "source_timestamp_rule": f"issue_time - {lag} hours",
                "information_availability_class": "timestamped_observation",
                "earliest_data_requirement_hours": int(lag),
                "missing_value_rule": missing_rule,
            }
        )
    for window in config["rolling_windows_hours"]:
        for statistic in config["rolling_statistics"]:
            entries.append(
                {
                    "feature_name": f"own_pm25_roll_{window}h_{statistic}",
                    "feature_family": "own_region_shifted_rolling",
                    "source_region": "row_region",
                    "source_variable": "pm25_ugm3",
                    "lag_hours": 1,
                    "rolling_window_hours": int(window),
                    "aggregation": statistic,
                    "source_timestamp_rule": (
                        f"shift(1) then rolling({window}, min_periods={window}); "
                        "window ends at issue_time - 1 hour"
                    ),
                    "information_availability_class": "timestamped_observation",
                    "earliest_data_requirement_hours": int(window),
                    "missing_value_rule": missing_rule,
                }
            )
    raw_calendar = ["hour", "day_of_week", "weekend", "month"]
    cyclical_calendar = [
        "hour_sin",
        "hour_cos",
        "day_of_week_sin",
        "day_of_week_cos",
        "month_sin",
        "month_cos",
    ]
    for name in raw_calendar + cyclical_calendar:
        entries.append(
            {
                "feature_name": f"calendar_{name}",
                "feature_family": "calendar",
                "source_region": None,
                "source_variable": "issue_time",
                "lag_hours": 0,
                "rolling_window_hours": None,
                "aggregation": "derived",
                "source_timestamp_rule": "derived from issue_time",
                "information_availability_class": "deterministic_known_in_advance",
                "earliest_data_requirement_hours": 0,
                "missing_value_rule": "never_missing",
            }
        )
    for source_region in REGIONS:
        for lag in config["cross_region_lags_hours"]:
            entries.append(
                {
                    "feature_name": f"cross_{source_region}_pm25_lag_{lag}h",
                    "feature_family": "cross_region_lag",
                    "source_region": source_region,
                    "source_variable": "pm25_ugm3",
                    "lag_hours": int(lag),
                    "rolling_window_hours": None,
                    "aggregation": "none",
                    "source_timestamp_rule": f"issue_time - {lag} hours",
                    "information_availability_class": "timestamped_observation",
                    "earliest_data_requirement_hours": int(lag),
                    "missing_value_rule": (
                        f"{missing_rule} The column is deliberately NaN when row_region "
                        f"equals {source_region}, so only the other four regions are active."
                    ),
                }
            )
    return {
        "feature_version": config["model_version"],
        "shift_before_roll": True,
        "feature_groups": {
            group: {
                encoding: feature_columns(
                    config,
                    group,
                    encoding,
                    include_current_own=include_current_own,
                )
                for encoding in (["raw", "cyclical"] if group in {"C", "D"} else ["raw"])
            }
            for group in config["feature_groups"]
        },
        "features": entries,
        "includes_current_own_pm25": include_current_own,
    }


def source_time_for_feature(
    issue_time: pd.Timestamp,
    manifest_entry: dict[str, Any],
) -> pd.Timestamp:
    """Return the maximum observation source time represented by a feature."""
    family = manifest_entry["feature_family"]
    if family in {"region_identity", "calendar", "own_region_current"}:
        return issue_time
    return issue_time - pd.Timedelta(hours=int(manifest_entry["lag_hours"]))


def dataframe_sha256(frame: pd.DataFrame, columns: list[str]) -> str:
    """Hash analytical feature values and identifiers deterministically."""
    digest = hashlib.sha256()
    for column in columns:
        values = frame[column]
        if isinstance(values.dtype, pd.DatetimeTZDtype):
            values = values.astype("string")
        hashed = pd.util.hash_pandas_object(values, index=False).to_numpy(dtype="uint64")
        digest.update(column.encode("utf-8"))
        digest.update(hashed.tobytes())
    return digest.hexdigest()


def write_feature_manifest(path: Path, manifest: dict[str, Any]) -> None:
    """Write a deterministic Phase 3 feature manifest."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )

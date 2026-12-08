"""Synthetic adversarial chronology/scaling tests; no real holdout access."""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pm25_forecasting.deep.data import (
    HOUR,
    REGIONS,
    SequenceBuilder,
    SequenceDataset,
    check_development_request,
    fit_scaler,
    load_development_history,
    load_splits,
    partition_rows,
    read_protocol,
    stage_intervals,
    validate_window,
)


@pytest.fixture(scope="module")
def protocol():
    return read_protocol(ROOT)


@pytest.fixture(scope="module")
def split(protocol):
    return load_splits(ROOT, protocol)[("validation_fold_01", 1)]


@pytest.fixture(scope="module")
def history():
    times = pd.date_range("2016-12-25", "2023-09-10", freq="h", tz="Asia/Singapore")
    return pd.DataFrame(
        {
            "timestamp_sgt": times,
            **{r: np.arange(len(times), dtype=float) + 100000 * i for i, r in enumerate(REGIONS)},
        }
    )


@pytest.fixture(scope="module")
def builder(history, protocol):
    return SequenceBuilder(history, protocol)


@pytest.fixture(scope="module")
def training(builder):
    return builder.targets(
        pd.date_range("2017-01-01", periods=512, freq="h", tz="Asia/Singapore"), 1
    )


def test_sequence_exact_length_order_and_cutoff(builder):
    issue = pd.Timestamp("2017-01-09", tz="Asia/Singapore")
    times, values = builder.input_window(issue)
    assert values.shape == (168, 5)
    assert times[0] == issue - 168 * HOUR and times[-1] == issue - HOUR
    assert (times < issue).all()
    np.testing.assert_array_equal(np.diff(values[0]), [100000] * 4)
    assert np.diff(values[:, 0]).tolist() == [1] * 167


@pytest.mark.parametrize("offset", [0, 1, 3, 6])
def test_future_predictor_injection_rejected(builder, offset):
    issue = pd.Timestamp("2017-01-09", tz="Asia/Singapore")
    times, values = builder.input_window(issue)
    injected = times[:-1].append(pd.DatetimeIndex([issue + offset * HOUR]))
    with pytest.raises(ValueError, match="Malformed sequence"):
        validate_window(injected, values, issue)


@pytest.mark.parametrize("horizon", [1, 3, 6])
def test_targets_are_separate_exact_joins(builder, horizon):
    issues = pd.date_range("2017-01-09", periods=2, freq="h", tz="Asia/Singapore")
    rows = builder.targets(issues, horizon)
    assert rows.region.tolist() == REGIONS * 2
    assert (rows.target_time_sgt == rows.issue_time_sgt + horizon * HOUR).all()
    for row in rows.itertuples():
        assert (
            row.target_pm25_ugm3
            == builder.values[builder.times.get_loc(row.target_time_sgt), REGIONS.index(row.region)]
        )


def test_all_fold_chronology_and_embargo(protocol):
    splits = load_splits(ROOT, protocol)
    assert len(splits) == 18
    for (_, h), split in splits.items():
        intervals = stage_intervals(split)
        for stage in ("epoch", "inner", "outer"):
            assert (
                intervals[f"{stage}_training"][1] + 7 * HOUR == intervals[f"{stage}_validation"][0]
            )
            assert (
                intervals[f"{stage}_training"][1] + h * HOUR < intervals[f"{stage}_validation"][0]
            )
        assert intervals["epoch_validation"][1] - intervals["epoch_validation"][
            0
        ] + HOUR == pd.Timedelta(days=30)
        assert intervals["inner_validation"][1] - intervals["inner_validation"][
            0
        ] + HOUR == pd.Timedelta(days=90)


def test_scaler_deduplicates_windows_and_excludes_context(builder, training, split):
    scaler = fit_scaler(builder, training, split, "epoch", {})
    assert scaler.metadata["finite_count"] == [511] * 5
    assert scaler.metadata["min_source_time"] == "2017-01-01T00:00:00+08:00"
    expected = builder.values[
        (builder.times >= training.issue_time_sgt.min())
        & (builder.times < training.issue_time_sgt.max())
    ]
    np.testing.assert_allclose(scaler.metadata["mean"], expected.mean(0))
    np.testing.assert_allclose(scaler.metadata["std"], expected.std(0, ddof=0))


def test_future_tail_mutation_cannot_change_scaler(history, builder, training, split, protocol):
    before = fit_scaler(builder, training, split, "epoch", {}).metadata
    changed = history.copy()
    changed.loc[changed.timestamp_sgt >= training.issue_time_sgt.max(), REGIONS] = 99999999
    after = fit_scaler(SequenceBuilder(changed, protocol), training, split, "epoch", {}).metadata
    assert before == after


@pytest.mark.parametrize("role", ["epoch_validation", "inner_validation", "outer_validation"])
def test_validation_rows_rejected_from_scaler(builder, split, role):
    stamp = stage_intervals(split)[role][0]
    rows = builder.targets(pd.date_range(stamp, periods=2, freq="h"), 1)
    with pytest.raises(ValueError, match="Validation-only"):
        fit_scaler(builder, rows, split, "epoch", {})


def test_static_identity_calendar_shapes_and_shared_history(builder, training, split):
    scaler = fit_scaler(builder, training, split, "epoch", {})
    ds = SequenceDataset(builder, training, scaler)
    x, static, y = ds.batch(0, 5)
    assert x.shape == (5, 168, 10) and static.shape == (5, 12) and y.shape == (5, 1)
    np.testing.assert_array_equal(static[:, :5], np.eye(5))
    for i in range(1, 5):
        np.testing.assert_array_equal(x[0], x[i])
    # 2017-01-01 midnight Sunday: hour sine zero, cosine one, weekend true.
    assert static[0, 5] == 0 and static[0, 6] == 1 and static[0, 9] == 1


def test_gaps_masks_and_constant_channel(history, training, split, protocol):
    changed = history.copy()
    changed["north"] = 7.0
    changed.loc[180, "south"] = np.nan
    changed = changed.drop(index=200)
    builder = SequenceBuilder(changed, protocol)
    rows = builder.targets(
        pd.date_range("2017-01-01", periods=512, freq="h", tz="Asia/Singapore"), 1
    )
    assert len(rows) == len(training) - 6  # one cell plus a five-region missing timestamp
    scaler = fit_scaler(builder, rows, split, "epoch", {})
    assert scaler.metadata["constant_flag"][0] and scaler.metadata["effective_scale"][0] == 1
    transformed = scaler.transform(builder.values)
    assert transformed[180, 1] == 0 and transformed[180, 6] == 0
    assert (transformed[200] == 0).all()
    assert np.isfinite(transformed).all()


@pytest.mark.parametrize("failure", ["duplicate", "out_of_order", "missing_region", "infinite"])
def test_malformed_history_rejected(history, protocol, failure):
    changed = history.head(1000).copy()
    if failure == "duplicate":
        changed.loc[1, "timestamp_sgt"] = changed.loc[0, "timestamp_sgt"]
    elif failure == "out_of_order":
        changed = changed.iloc[::-1]
    elif failure == "missing_region":
        changed = changed.drop(columns="east")
    else:
        changed.loc[1, "east"] = np.inf
    with pytest.raises(ValueError):
        SequenceBuilder(changed, protocol)


def test_holdout_rejected_before_file_open(protocol):
    with patch.object(Path, "open", side_effect=AssertionError("File was opened")):
        with pytest.raises(ValueError, match="holdout"):
            load_development_history(ROOT, protocol["scope"]["holdout_start"], 1, protocol)
    with pytest.raises(ValueError):
        check_development_request("2023-01-01", 1, protocol)


def test_partition_individual_target_embargo(builder, split):
    intervals = stage_intervals(split)
    issues = pd.DatetimeIndex([intervals["epoch_training"][1], intervals["epoch_validation"][0]])
    rows = builder.targets(issues, 1)
    train, valid = partition_rows(rows, split, "epoch")
    assert len(train) == len(valid) == 5
    rows.loc[0, "target_time_sgt"] = intervals["epoch_validation"][0]
    with pytest.raises(ValueError, match="embargo"):
        partition_rows(rows, split, "epoch")

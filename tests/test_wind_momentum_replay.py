"""Verify real wind replay, timing rules, failure isolation and dashboard behavior."""

from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]

from pm25_forecasting.dashboard import wind_momentum as view
from pm25_forecasting.forecasting import wind_momentum_replay as replay
from research_extensions.wind_momentum import wind_momentum_proxy as proxy

PACK = Path("models/deployment") / replay.PACK_ID
ISSUE = "2024-10-15T14:00:00+08:00"


@pytest.fixture
def input_frame():
    frame = pd.read_csv(ROOT / PACK / "replay_inputs.csv", float_precision="round_trip")
    frame[replay.ISSUE] = pd.to_datetime(frame[replay.ISSUE], utc=True).dt.tz_convert(
        "Asia/Singapore"
    )
    return frame, replay.read_manifest(ROOT)["feature_names"][replay.BASE]


def test_real_boosters_receive_matched_inputs_and_computed_proxies(monkeypatch):
    original = replay.xgb.Booster
    matrices = []

    class RecordingBooster:
        def __init__(self, *args, **kwargs):
            self.booster = original(*args, **kwargs)

        def num_features(self):
            return self.booster.num_features()

        def __getattr__(self, name):
            return getattr(self.booster, name)

        def inplace_predict(self, matrix):
            matrices.append(matrix.copy())
            return self.booster.inplace_predict(matrix)

    monkeypatch.setattr(replay.xgb, "Booster", RecordingBooster)
    result = replay.run_replay(ROOT, ISSUE)
    assert len(result.forecasts) == 15
    assert set(result.forecasts.region) == set(replay.REGIONS)
    assert set(result.forecasts.horizon_hours) == {1, 3, 6}
    assert [matrix.shape for matrix in matrices] == [(5, 114), (5, 118)] * 3 + [(5, 96)] * 3
    for reference, candidate, fg0 in zip(matrices[:6:2], matrices[1:6:2], matrices[6:], strict=True):
        np.testing.assert_array_equal(fg0, reference[:, :96])
        np.testing.assert_array_equal(reference, candidate[:, :114])
        np.testing.assert_array_equal(
            candidate[:, 114:], result.inputs[proxy.EXTRA].to_numpy(np.float32)
        )
        assert np.isnan(candidate[0, 114:]).all()  # North's genuine missing wind.
        assert np.isfinite(candidate[3, 114:]).all()
    west = result.forecasts.loc[result.forecasts.region == "west"]
    assert west[replay.BASE].tolist() == pytest.approx([6.741879, 7.874826, 9.783292], abs=1e-6)
    assert west[replay.CANDIDATE].tolist() == pytest.approx(
        [6.878474, 7.626069, 9.979183], abs=1e-6
    )
    for row in result.forecasts.itertuples():
        assert pd.Timestamp(row.target_time_sgt) == result.issue_time + pd.Timedelta(
            hours=row.horizon_hours
        )


def test_two_replay_hours_have_deterministic_distinct_forecasts():
    first, second = replay.read_manifest(ROOT)["issue_times"]
    a = replay.run_replay(ROOT, first).forecasts
    b = replay.run_replay(ROOT, second).forecasts
    pd.testing.assert_frame_equal(a, replay.run_replay(ROOT, first).forecasts, check_exact=True)
    assert (a[replay.CANDIDATE] != b[replay.CANDIDATE]).any()
    assert len(b) == 15


@pytest.mark.parametrize("variable", replay.WIND_VARIABLES)
@pytest.mark.parametrize("suffix", replay.TIMESTAMP_SUFFIXES)
def test_rejects_wind_from_after_the_permitted_time(input_frame, variable, suffix):
    frame, features = input_frame
    issue = pd.Timestamp(ISSUE)
    west = (frame.region == "west") & (frame[replay.ISSUE] == issue)
    later = (
        issue + pd.Timedelta(minutes=1) if "update" in suffix else issue - pd.Timedelta(minutes=119)
    )
    frame.loc[west, f"weather_{variable}_{suffix}"] = later.isoformat()
    with pytest.raises(ValueError, match="Unavailable wind input"):
        replay.prepare_inputs(frame, issue, features)


def test_rejects_missing_native_provenance_when_speed_exists(input_frame):
    frame, features = input_frame
    frame.loc[frame.region == "west", "weather_wind_speed_latest_native_observation_time"] = None
    with pytest.raises(ValueError, match="Unavailable wind input"):
        replay.prepare_inputs(frame, pd.Timestamp(ISSUE), features)


@pytest.mark.parametrize("issue", ["2024-10-15T18:00:00+08:00", "2025-05-31T19:00:00+08:00"])
def test_rejects_unlisted_or_final_issue_without_reading_inputs(issue, monkeypatch):
    monkeypatch.setattr(replay, "_verified_bytes", lambda *_: pytest.fail("opened replay bytes"))
    with pytest.raises(ValueError, match="included development replay hour"):
        replay.run_replay(ROOT, issue)


@pytest.fixture
def copied_pack(tmp_path):
    shutil.copytree(ROOT / PACK, tmp_path / PACK)
    return tmp_path


@pytest.mark.parametrize("filename", ["replay_inputs.csv", "fg_wind_momentum_proxy_h6.ubj"])
def test_replay_fails_closed_for_modified_assets(copied_pack, filename):
    with (copied_pack / PACK / filename).open("ab") as file:
        file.write(b"\ncorruption")
    with pytest.raises(ValueError, match="Integrity check failed"):
        replay.run_replay(copied_pack, ISSUE)


def test_replay_fails_closed_when_candidate_model_is_missing(copied_pack):
    (copied_pack / PACK / "fg_wind_momentum_proxy_h1.ubj").unlink()
    with pytest.raises(FileNotFoundError, match="fg_wind_momentum_proxy_h1"):
        replay.run_replay(copied_pack, ISSUE)


def test_replay_rejects_incomplete_region_grid_even_with_matching_digest(copied_pack):
    pack = copied_pack / PACK
    csv = pack / "replay_inputs.csv"
    csv.write_bytes(
        b"\n".join(csv.read_bytes().splitlines()[0:1] + csv.read_bytes().splitlines()[2:])
    )
    manifest = replay.read_manifest(copied_pack)
    manifest["input_sha256"] = hashlib.sha256(csv.read_bytes()).hexdigest()
    (pack / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="one row per region"):
        replay.run_replay(copied_pack, ISSUE)


def test_replay_rejects_model_whose_training_target_reaches_issue(copied_pack):
    manifest = replay.read_manifest(copied_pack)
    manifest["models"]["1"][replay.CANDIDATE]["maximum_training_target"] = ISSUE
    (copied_pack / PACK / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="training cutoff failed"):
        replay.run_replay(copied_pack, ISSUE)


def test_dashboard_default_replay_run_and_selection_state():
    app = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=25).run()
    assert app.radio[0].value == "LIVE / CURRENT"
    app.radio[0].set_value("WIND MOMENTUM REPLAY").run()
    assert "LIVE Wind Momentum is unavailable" in app.warning[0].value
    assert not any("Model predictions" in item.value for item in app.subheader)
    app.button[0].click().run()
    assert not app.exception and not app.error
    assert len(app.dataframe) == 4
    assert replay.FG0 in app.dataframe[0].value.columns
    assert "Model predictions from this replay" in [item.value for item in app.subheader]
    assert "Published development MAE" in [item.value for item in app.subheader]
    app.selectbox[1].select("north").run()
    assert "Unavailable · missing" in app.dataframe[1].value["Issue-time rule"].tolist()
    app.selectbox[0].select_index(1).run()
    assert not any("Model predictions" in item.value for item in app.subheader)
    app.button[0].click().run()
    assert not app.exception and not app.error
    assert "Model predictions from this replay" in [item.value for item in app.subheader]


def test_dashboard_missing_pack_does_not_break_fg0_default(monkeypatch):
    def missing(_root):
        raise FileNotFoundError("manifest.json")

    monkeypatch.setattr(view, "read_manifest", missing)
    app = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=25).run()
    assert not app.error
    app.radio[0].set_value("WIND MOMENTUM REPLAY").run()
    assert not app.exception
    assert "replay is unavailable" in app.error[0].value
    assert not app.dataframe
    app.radio[0].set_value("LIVE / CURRENT").run()
    assert not app.error and not app.exception

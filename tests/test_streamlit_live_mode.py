"""Tests for Phase 7B live/current Streamlit presentation and separation."""

from __future__ import annotations

import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.config import load_json_config
from pm25_forecasting.dashboard.live_current import (
    build_live_chart_rows,
    build_live_display_rows,
    build_live_provenance_rows,
    build_live_status,
    live_error_view,
    request_live_forecast,
)
from pm25_forecasting.data.historical_pm25 import REGIONS
from pm25_forecasting.data.live_pm25 import LivePM25Capture, OfficialPM25Item
from pm25_forecasting.forecasting.live import (
    LivePM25RuntimeError,
    forecast_live_capture,
)

SGT = ZoneInfo("Asia/Singapore")
LIVE_CONFIG = ROOT / "configs" / "live_pm25_runtime_v1.json"


def _capture(*, stale: bool = False) -> LivePM25Capture:
    latest = datetime(2026, 9, 19, 0, 0, tzinfo=SGT)
    start = latest - timedelta(hours=167)
    history = tuple(
        OfficialPM25Item(
            observation_time=start + timedelta(hours=offset),
            updated_time=start + timedelta(hours=offset, minutes=15),
            values=tuple(
                (region, float(8 + index + offset % 11))
                for index, region in enumerate(REGIONS)
            ),
        )
        for offset in range(168)
    )
    return LivePM25Capture(
        source_id="data_gov_sg_nea_pm25_v2",
        source_name="Official data.gov.sg / NEA PM2.5 real-time API",
        source_url="https://api-open.data.gov.sg/v2/real-time/api/pm25",
        endpoint_identity="GET /v2/real-time/api/pm25",
        retrieved_at=latest + timedelta(hours=2 if stale else 0, minutes=15),
        source_status="OFFICIAL",
        fallback_status="NOT_USED",
        latest=history[-1],
        history=history,
        unit="ug/m3",
    )


@pytest.fixture(scope="module")
def live_config():
    return load_json_config(LIVE_CONFIG)


@pytest.fixture(scope="module")
def live_run(live_config):
    return forecast_live_capture(_capture(), live_config=live_config, root=ROOT)


def test_live_adapter_calls_runtime_once_and_returns_same_object(live_run) -> None:
    calls = []

    def fake_runtime():
        calls.append("called")
        return live_run

    assert request_live_forecast(fake_runtime) is live_run
    assert calls == ["called"]


def test_live_status_contains_source_times_age_freshness_and_model(live_run) -> None:
    status = build_live_status(live_run)
    assert status.source_status == "OFFICIAL"
    assert status.fallback_status == "NOT_USED"
    assert status.observation_time == "2026-09-19T00:00:00+08:00"
    assert status.issue_time == "2026-09-19T01:00:00+08:00"
    assert status.retrieval_time == "2026-09-19T00:15:00+08:00"
    assert status.age_minutes == pytest.approx(15.0)
    assert status.freshness == "FRESH"
    assert status.operational_model == "fg0_pm25_deployment_refit_v1"


def test_five_region_cards_keep_current_and_forecasts_separate(live_run) -> None:
    rows = build_live_display_rows(live_run)
    assert tuple(row.region for row in rows) == tuple(REGIONS)
    assert len(rows) == 5
    assert all(row.status == "AVAILABLE" for row in rows)
    assert all(row.trend_cue in {"RISING TREND", "STABLE TREND", "FALLING TREND"} for row in rows)
    assert all(row.confidence == "UNAVAILABLE_POINT_FORECAST_ONLY" for row in rows)
    assert len(live_run.current_observations) == 5
    assert len(live_run.forecast_result.forecasts) == 15


def test_region_detail_has_one_official_observation_and_three_project_forecasts(live_run) -> None:
    detail = build_live_chart_rows(live_run, "north")
    assert [row["Type"] for row in detail] == [
        "Official current observation",
        "Project forecast +1h",
        "Project forecast +3h",
        "Project forecast +6h",
    ]
    assert detail[0]["Timestamp (SGT)"] == "2026-09-19T00:00:00+08:00"
    assert detail[1]["Timestamp (SGT)"] == "2026-09-19T02:00:00+08:00"
    assert detail[3]["Timestamp (SGT)"] == "2026-09-19T07:00:00+08:00"


def test_scientific_and_operational_model_identities_are_explicit(live_run) -> None:
    provenance = dict(build_live_provenance_rows(live_run))
    assert provenance["Scientific final-evaluation model identity"] == (
        "phase6a_fg0_pm25_final_evaluation_v1"
    )
    assert provenance["Operational runtime model identity"] == (
        "fg0_pm25_deployment_refit_v1"
    )
    assert provenance["Same model artefacts"] == "False"
    assert provenance["Deployment refit performed"] == "True"


def test_stale_result_is_prominently_propagated(live_config) -> None:
    run = forecast_live_capture(_capture(stale=True), live_config=live_config, root=ROOT)
    assert build_live_status(run).freshness == "STALE"
    assert all(row.status == "STALE INPUT" for row in build_live_display_rows(run))


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        ("TIMEOUT", "timed out"),
        ("MALFORMED_RESPONSE", "malformed"),
        ("MISSING_REGION", "omitted"),
        ("DUPLICATE_REGION", "repeated"),
        ("DUPLICATE_OBSERVATION", "repeated"),
        ("INSUFFICIENT_HISTORY", "not enough"),
        ("TIMESTAMP_ERROR", "timestamp"),
        ("FEATURE_CONTRACT_MISMATCH", "feature contract"),
        ("MODEL_LOAD_FAILURE", "model pack"),
    ],
)
def test_failure_codes_have_visible_non_fabricating_messages(code, expected) -> None:
    returned_code, message = live_error_view(LivePM25RuntimeError(code, "technical detail"))
    assert returned_code == code
    assert expected in message.lower()
    assert "no " in message.lower()


def test_streamlit_entry_point_has_explicit_mode_separation_and_one_live_call() -> None:
    source = (ROOT / "streamlit_app.py").read_text(encoding="utf-8")
    assert 'HISTORICAL_MODE = "HISTORICAL REPLAY"' in source
    assert 'LIVE_MODE = "LIVE / CURRENT"' in source
    assert "HISTORICAL REPLAY — NOT LIVE SENSOR DATA" in source
    assert "run_live_forecast(root=ROOT)" in source
    assert source.count("run_live_forecast(root=ROOT)") == 1
    assert "check_live_source_latest(root=ROOT)" in source
    assert 'run_every="60s"' in source
    assert "No elevated forecast cue" in source
    assert 'x="Stage"' in source
    for forbidden in (
        "build_feature_table",
        "build_issue_feature_rows",
        "load_verified_model_pack",
        "xgboost",
        ".fit(",
    ):
        assert forbidden not in source


def test_live_ui_copy_omits_unsupported_intervals_and_health_claims() -> None:
    source = (ROOT / "streamlit_app.py").read_text(encoding="utf-8")
    assert "point forecasts only" in source
    assert "No `FG_WIND` residual bands" in source
    assert "not a warning threshold or causal interpretation" in source
    assert "not be used for medical or public-health decisions" in source
    assert "Rapid-rise and confidence cues fail closed as unavailable" in source


def test_streamlit_live_mode_renders_complete_mocked_result(live_run) -> None:
    app = AppTest.from_file(str(ROOT / "streamlit_app.py"))
    app.session_state["live_forecast_run"] = live_run
    app.run(timeout=30)
    app.radio[0].set_value("LIVE / CURRENT").run(timeout=30)

    assert len(app.exception) == 0
    visible_markdown = "\n".join(element.value for element in app.markdown)
    assert "North" in visible_markdown
    assert "South" in visible_markdown
    assert "East" in visible_markdown
    assert "West" in visible_markdown
    assert "Central" in visible_markdown
    assert "PROJECT FORECAST" in visible_markdown
    assert "fg0_pm25_deployment_refit_v1" in visible_markdown
    assert "phase6a_fg0_pm25_final_evaluation_v1" in visible_markdown


def test_streamlit_live_failure_renders_diagnostics_without_region_cards() -> None:
    app = AppTest.from_file(str(ROOT / "streamlit_app.py"))
    app.session_state["live_forecast_error"] = {
        "code": "TIMEOUT",
        "message": "The official PM2.5 source timed out. No live forecast was produced.",
        "detail": "timed out after 20 seconds",
        "exception_type": "LivePM25SourceError",
    }
    app.run(timeout=30)
    app.radio[0].set_value("LIVE / CURRENT").run(timeout=30)

    assert len(app.exception) == 0
    assert any("TIMEOUT" in element.value for element in app.error)
    visible_markdown = "\n".join(element.value for element in app.markdown)
    assert "#### North" not in visible_markdown

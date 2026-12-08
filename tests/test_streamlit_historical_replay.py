"""Tests for the Streamlit-facing strict replay presentation adapter."""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.dashboard.historical_replay import (
    EXPECTED_REGIONS,
    build_chart_rows,
    build_display_rows,
    build_issue_time,
    build_provenance_rows,
    forecast_json,
    load_replay_settings,
    request_historical_forecast,
    selectable_hours,
)
from pm25_forecasting.forecasting.contracts import ForecastRequest
from pm25_forecasting.forecasting.runtime import forecast_strict_replay

CONFIG_PATH = ROOT / "configs" / "forecast_vertical_slice_v0.json"


@pytest.fixture(scope="module")
def settings():
    return load_replay_settings(CONFIG_PATH)


@pytest.fixture(scope="module")
def result():
    request = ForecastRequest(issue_time="2024-10-15T14:00:00+08:00")
    return forecast_strict_replay(request, root=ROOT)


def test_adapter_passes_forecast_request_to_runtime_and_returns_same_result(result):
    received = []

    def fake_runtime(request):
        received.append(request)
        return result

    returned = request_historical_forecast(result.issue_time, fake_runtime)
    assert returned is result
    assert received == [ForecastRequest(issue_time=result.issue_time)]


def test_region_order_and_display_table(result):
    rows = build_display_rows(result)
    assert tuple(row.region for row in rows) == EXPECTED_REGIONS
    assert len(rows) == 5
    north = rows[0]
    assert north.current_pm25_ugm3 == 12.0
    assert north.forecast_1h_pm25_ugm3 == pytest.approx(9.23, abs=0.005)
    assert north.forecast_3h_pm25_ugm3 == pytest.approx(9.13, abs=0.005)
    assert north.forecast_6h_pm25_ugm3 == pytest.approx(10.00, abs=0.005)
    assert north.trend == "FALLING"
    assert north.status == "AVAILABLE"


def test_chart_data_uses_current_and_three_forecasts_per_region(result):
    rows = build_chart_rows(result)
    assert len(rows) == 20
    assert {row["Region"] for row in rows} == {
        "North",
        "South",
        "East",
        "West",
        "Central",
    }
    north = [row for row in rows if row["Region"] == "North"]
    assert [row["Stage"] for row in north] == ["Current (t-1)", "+1h", "+3h", "+6h"]
    assert [row["Hours relative to issue time"] for row in north] == [-1.0, 1.0, 3.0, 6.0]
    assert [row["Value type"] for row in north] == [
        "Historical observation",
        "Model forecast",
        "Model forecast",
        "Model forecast",
    ]


def test_json_export_remains_runtime_schema(result):
    payload = json.loads(forecast_json(result))
    assert payload == result.to_dict()
    assert payload["schema_version"] == "forecast_result_v1"
    assert len(payload["forecasts"]) == 15


def test_replay_bounds_default_and_boundary_hours(settings):
    assert settings.default.isoformat() == "2024-10-15T14:00:00+08:00"
    assert settings.start.isoformat() == "2024-09-03T13:00:00+08:00"
    assert settings.end.isoformat() == "2024-12-02T12:00:00+08:00"
    assert selectable_hours(settings.start.date(), settings) == tuple(range(13, 24))
    assert selectable_hours(settings.end.date(), settings) == tuple(range(0, 13))
    assert len(selectable_hours(date(2024, 10, 15), settings)) == 24


def test_no_final_holdout_date_or_out_of_window_hour_can_be_selected(settings):
    assert selectable_hours(date(2025, 5, 31), settings) == ()
    with pytest.raises(ValueError, match="outside the strict replay interval"):
        build_issue_time(date(2025, 5, 31), 19, settings)
    with pytest.raises(ValueError, match="outside the strict replay interval"):
        build_issue_time(settings.start.date(), 12, settings)


def test_ui_helpers_do_not_mutate_forecast_result(result):
    before = result.to_json()
    build_display_rows(result)
    build_chart_rows(result)
    build_provenance_rows(result)
    forecast_json(result)
    assert result.to_json() == before


def test_runtime_errors_propagate_from_adapter(settings):
    issue_time = build_issue_time(settings.default.date(), settings.default.hour, settings)

    def failing_runtime(_request):
        raise ValueError("checksum mismatch")

    with pytest.raises(ValueError, match="checksum mismatch"):
        request_historical_forecast(issue_time, failing_runtime)


def test_streamlit_entry_point_contains_no_second_forecasting_pipeline():
    source = (ROOT / "streamlit_app.py").read_text(encoding="utf-8")
    for forbidden in (
        "build_feature_table",
        "build_issue_feature_rows",
        "load_verified_model_pack",
        "build_direct_target",
        "xgboost",
        ".fit(",
    ):
        assert forbidden not in source
    assert "ForecastRequest" not in source
    assert "forecast_strict_replay" in source
    assert "HISTORICAL REPLAY — NOT LIVE SENSOR DATA" in source

"""Phase 7D dual-mode MQTT and presentation-cue closure tests."""

from __future__ import annotations

import copy
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.config import load_json_config
from pm25_forecasting.data.historical_pm25 import REGIONS
from pm25_forecasting.data.live_pm25 import LivePM25Capture, OfficialPM25Item
from pm25_forecasting.forecasting import ForecastRequest, forecast_strict_replay
from pm25_forecasting.forecasting.live import forecast_live_capture
from pm25_forecasting.transport import (
    MqttMessageValidationError,
    load_mqtt_config,
    parse_regional_message,
    regional_payloads,
    serialize_payload,
)

SGT = ZoneInfo("Asia/Singapore")
MQTT_CONFIG = ROOT / "configs" / "phase7d_mqtt_v1.json"
LIVE_CONFIG = ROOT / "configs" / "live_pm25_runtime_v1.json"


def _live_capture() -> LivePM25Capture:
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
        retrieved_at=latest + timedelta(minutes=15),
        source_status="OFFICIAL",
        fallback_status="NOT_USED",
        latest=history[-1],
        history=history,
        unit="ug/m3",
    )


@pytest.fixture(scope="module")
def config():
    return load_mqtt_config(MQTT_CONFIG)


@pytest.fixture(scope="module")
def live_run():
    return forecast_live_capture(
        _live_capture(),
        live_config=load_json_config(LIVE_CONFIG),
        root=ROOT,
    )


@pytest.fixture(scope="module")
def replay_result():
    return forecast_strict_replay(
        ForecastRequest(issue_time="2024-10-15T14:00:00+08:00"),
        root=ROOT,
    )


def test_phase7d_config_freezes_dual_mode_qos_and_non_retained_topics(config) -> None:
    assert config.supported_modes == ("LIVE", "HISTORICAL_REPLAY")
    assert config.qos == 1
    assert config.retain is False
    assert config.subscription_topic == "pm25/v1/forecast/+"


def test_live_payload_preserves_source_freshness_and_three_model_roles(
    config, live_run
) -> None:
    payloads = regional_payloads(
        live_run.forecast_result,
        config,
        live_run=live_run,
    )
    assert len(payloads) == 5
    assert {payload["mode"] for payload in payloads} == {"LIVE"}
    assert {payload["model_version"] for payload in payloads} == {
        "fg0_pm25_deployment_refit_v1"
    }
    for payload in payloads:
        assert payload["source_context"]["source_status"] == "OFFICIAL"
        assert payload["source_context"]["freshness"]["classification"] == "FRESH"
        assert payload["model_identity"]["scientific_final_evaluation_model"] == (
            "phase6a_fg0_pm25_final_evaluation_v1"
        )
        assert payload["model_identity"]["operational_runtime_model"] == (
            "fg0_pm25_deployment_refit_v1"
        )
        assert payload["current_pm25"]["value_type"] == "OFFICIAL_CURRENT_OBSERVATION"
        assert set(payload["forecasts"]) == {"1h", "3h", "6h"}
        assert payload["presentation_cue"]["confidence"] == (
            "UNAVAILABLE_POINT_FORECAST_ONLY"
        )
        assert payload["presentation_cue"]["rapid_rise"] == (
            "UNAVAILABLE_NO_FROZEN_OPERATIONAL_THRESHOLD"
        )


def test_replay_payload_is_isolated_and_uses_historical_model_identity(
    config, replay_result
) -> None:
    payloads = regional_payloads(replay_result, config)
    assert {payload["mode"] for payload in payloads} == {"HISTORICAL_REPLAY"}
    assert {payload["model_version"] for payload in payloads} == {
        "strict_replay_fg0_fold06_model_pack_v1"
    }
    for payload in payloads:
        assert payload["source_context"]["source_status"] == "HISTORICAL_REPLAY"
        assert payload["source_context"]["freshness"]["classification"] == (
            "HISTORICAL_REPLAY"
        )
        assert payload["model_identity"]["historical_replay_model"] == (
            "strict_replay_fg0_fold06_model_pack_v1"
        )
        assert payload["current_pm25"]["value_type"] == (
            "OFFICIAL_HISTORICAL_OBSERVATION"
        )


def test_qos_duplicate_identity_is_stable_but_publish_time_is_transport_metadata(
    config, replay_result
) -> None:
    first = regional_payloads(
        replay_result,
        config,
        published_at=datetime(2026, 9, 19, 12, 0, tzinfo=SGT),
    )
    duplicate = regional_payloads(
        replay_result,
        config,
        published_at=datetime(2026, 9, 19, 12, 1, tzinfo=SGT),
    )
    assert [payload["message_id"] for payload in first] == [
        payload["message_id"] for payload in duplicate
    ]
    assert [payload["dedupe_key"] for payload in first] == [
        payload["dedupe_key"] for payload in duplicate
    ]
    assert first[0]["published_at"] != duplicate[0]["published_at"]


def test_phase7d_parser_rejects_mode_or_identity_confusion(config, live_run) -> None:
    payload = regional_payloads(
        live_run.forecast_result,
        config,
        live_run=live_run,
    )[0]
    tampered = copy.deepcopy(payload)
    tampered["mode"] = "HISTORICAL_REPLAY"
    with pytest.raises(MqttMessageValidationError):
        parse_regional_message(tampered["topic"], serialize_payload(tampered), config)

    tampered = copy.deepcopy(payload)
    tampered["model_identity"]["operational_runtime_model"] = (
        "strict_replay_fg0_fold06_model_pack_v1"
    )
    with pytest.raises(MqttMessageValidationError, match="Operational model identity"):
        parse_regional_message(tampered["topic"], serialize_payload(tampered), config)

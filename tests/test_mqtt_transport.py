"""Tests for the D1 ForecastResult-to-MQTT transport projection."""

from __future__ import annotations

import copy
import json
import sys
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.forecasting import ForecastRequest, forecast_strict_replay
from pm25_forecasting.transport import (
    MqttConnectionError,
    MqttMessageValidationError,
    MqttPublishError,
    format_regional_message,
    load_mqtt_config,
    message_id_for,
    outbound_messages,
    parse_regional_message,
    publish_forecast_result,
    regional_payloads,
    run_debug_subscriber,
    serialize_payload,
)

CONFIG_PATH = ROOT / "configs" / "mqtt_v0.json"
PUBLISHED_AT = datetime(2026, 9, 5, 16, 0, tzinfo=ZoneInfo("Asia/Singapore"))
EXPECTED_REGIONS = ("north", "south", "east", "west", "central")


@pytest.fixture(scope="module")
def mqtt_config():
    return load_mqtt_config(CONFIG_PATH)


@pytest.fixture(scope="module")
def result():
    return forecast_strict_replay(
        ForecastRequest(issue_time="2024-10-15T14:00:00+08:00"),
        root=ROOT,
    )


@pytest.fixture(scope="module")
def payloads(result, mqtt_config):
    return regional_payloads(result, mqtt_config, published_at=PUBLISHED_AT)


class FakePublishInfo:
    def __init__(self, mid: int, *, rc: int = 0, acknowledged: bool = True):
        self.mid = mid
        self.rc = rc
        self.acknowledged = acknowledged
        self.wait_timeout = None

    def wait_for_publish(self, timeout=None):
        self.wait_timeout = timeout

    def is_published(self):
        return self.acknowledged


class FakePublisherClient:
    def __init__(self, *, publish_rc: int = 0, acknowledged: bool = True):
        self.on_connect = None
        self.on_connect_fail = None
        self.publish_rc = publish_rc
        self.acknowledged = acknowledged
        self.published = []
        self.connected_to = None
        self.disconnected = False
        self.loop_stopped = False

    def connect(self, host, port, *, keepalive):
        self.connected_to = (host, port, keepalive)
        return 0

    def loop_start(self):
        self.on_connect(self, None, None, 0, None)

    def publish(self, topic, *, payload, qos, retain):
        self.published.append((topic, payload, qos, retain))
        return FakePublishInfo(
            len(self.published),
            rc=self.publish_rc,
            acknowledged=self.acknowledged,
        )

    def disconnect(self):
        self.disconnected = True

    def loop_stop(self):
        self.loop_stopped = True


class UnavailableClient:
    def __init__(self):
        self.on_connect = None
        self.on_connect_fail = None
        self.on_disconnect = None
        self.on_message = None

    def connect(self, host, port, *, keepalive):
        raise ConnectionRefusedError("connection refused")


class FakeSubscriberClient:
    def __init__(self, messages):
        self.on_connect = None
        self.on_connect_fail = None
        self.on_disconnect = None
        self.on_message = None
        self.messages = messages
        self.subscription = None
        self.disconnected = False
        self.loop_stopped = False

    def connect(self, host, port, *, keepalive):
        return 0

    def subscribe(self, topic, *, qos):
        self.subscription = (topic, qos)
        return (0, 1)

    def loop_start(self):
        self.on_connect(self, None, None, 0, None)
        for topic, payload in self.messages:
            self.on_message(self, None, SimpleNamespace(topic=topic, payload=payload))

    def disconnect(self):
        self.disconnected = True

    def loop_stop(self):
        self.loop_stopped = True


def test_config_freezes_local_qos_one_non_retained_topics(mqtt_config):
    assert mqtt_config.host == "localhost"
    assert mqtt_config.port == 1883
    assert mqtt_config.qos == 1
    assert mqtt_config.retain is False
    assert mqtt_config.subscription_topic == "pm25/v0/forecast/+"


def test_forecast_result_projects_all_five_regions_and_topics(payloads):
    assert tuple(payload["region"] for payload in payloads) == EXPECTED_REGIONS
    assert tuple(payload["topic"] for payload in payloads) == tuple(
        f"pm25/v0/forecast/{region}" for region in EXPECTED_REGIONS
    )
    assert all(payload["deployment_node_type"] == "VIRTUAL_REGIONAL_NODE" for payload in payloads)


def test_payload_preserves_horizons_issue_time_and_values(payloads):
    north = payloads[0]
    assert north["issue_time"] == "2024-10-15T14:00:00+08:00"
    assert north["information_cutoff"] == "2024-10-15T13:00:00+08:00"
    assert set(north["forecasts"]) == {"1h", "3h", "6h"}
    assert north["current_pm25"]["value"] == 12.0
    assert north["forecasts"]["1h"]["value"] == pytest.approx(9.228096961975098)
    assert north["forecasts"]["3h"]["value"] == pytest.approx(9.13056755065918)
    assert north["forecasts"]["6h"]["value"] == pytest.approx(9.99501895904541)


def test_payload_schema_and_model_provenance_are_preserved(payloads, result):
    for payload in payloads:
        assert payload["schema_version"] == "pm25_forecast_message_v1"
        assert payload["mqtt_schema_version"] == "pm25_mqtt_transport_v0"
        assert payload["forecast_result_id"] == result.result_id
        assert payload["model_family"] == result.model_family
        assert payload["model_version"] == result.model_version
        assert payload["model_pack"] == result.model_pack
        assert payload["replay_fold"] == result.replay_fold
        assert payload["provenance"] == result.provenance.to_dict()
        assert payload["warnings"] == list(result.warnings)


def test_dedupe_identity_is_deterministic_and_publish_time_is_separate(
    result, mqtt_config
):
    first = regional_payloads(result, mqtt_config, published_at=PUBLISHED_AT)
    later = regional_payloads(
        result,
        mqtt_config,
        published_at=datetime(2026, 9, 5, 16, 5, tzinfo=ZoneInfo("Asia/Singapore")),
    )
    assert [payload["message_id"] for payload in first] == [
        payload["message_id"] for payload in later
    ]
    assert first[0]["message_id"] == message_id_for(
        "north", result.issue_time, result.model_version
    )
    assert first[0]["dedupe_key"] == (
        "north|2024-10-15T14:00:00+08:00|strict_replay_fg0_fold06_model_pack_v1"
    )
    assert first[0]["published_at"] != later[0]["published_at"]
    assert first[0]["issue_time"] == later[0]["issue_time"]


def test_payload_json_round_trip_and_subscriber_parser(payloads, mqtt_config):
    encoded = serialize_payload(payloads[1])
    parsed = parse_regional_message(payloads[1]["topic"], encoded.encode(), mqtt_config)
    assert parsed == payloads[1]
    output = format_regional_message(parsed)
    assert "South" in output
    assert "+1h 8.48" in output
    assert "+3h 10.33" in output
    assert "+6h 11.65" in output
    assert parsed["message_id"] in output


def test_malformed_payload_and_topic_mismatch_are_rejected(payloads, mqtt_config):
    with pytest.raises(MqttMessageValidationError, match="valid JSON"):
        parse_regional_message(payloads[0]["topic"], b"not-json", mqtt_config)
    with pytest.raises(MqttMessageValidationError, match="topic does not match"):
        parse_regional_message(
            "pm25/v0/forecast/south",
            serialize_payload(payloads[0]),
            mqtt_config,
        )


def test_missing_forecast_and_tampered_identity_are_rejected(payloads, mqtt_config):
    missing = copy.deepcopy(payloads[0])
    del missing["forecasts"]["6h"]
    with pytest.raises(MqttMessageValidationError, match="exactly 1h, 3h, and 6h"):
        parse_regional_message(missing["topic"], serialize_payload(missing), mqtt_config)

    tampered = copy.deepcopy(payloads[0])
    tampered["message_id"] = "sha256:" + "0" * 64
    with pytest.raises(MqttMessageValidationError, match="message_id is invalid"):
        parse_regional_message(tampered["topic"], serialize_payload(tampered), mqtt_config)


def test_incomplete_forecast_result_is_rejected_before_publication(result, mqtt_config):
    incomplete = replace(result, forecasts=result.forecasts[:-1])
    with pytest.raises(MqttMessageValidationError, match="missing"):
        regional_payloads(incomplete, mqtt_config, published_at=PUBLISHED_AT)


def test_publisher_uses_mocked_network_qos_one_and_waits_for_ack(result, mqtt_config):
    client = FakePublisherClient()
    published = publish_forecast_result(
        result,
        mqtt_config,
        client_factory=lambda _client_id: client,
        published_at=PUBLISHED_AT,
    )
    assert len(published) == 5
    assert [row[0] for row in client.published] == [
        f"pm25/v0/forecast/{region}" for region in EXPECTED_REGIONS
    ]
    assert all(qos == 1 and retain is False for _, _, qos, retain in client.published)
    assert client.connected_to == ("localhost", 1883, 60)
    assert client.disconnected and client.loop_stopped


def test_publish_failure_is_not_silently_discarded(result, mqtt_config):
    client = FakePublisherClient(publish_rc=4)
    with pytest.raises(MqttPublishError, match="Publish queue rejected"):
        publish_forecast_result(
            result,
            mqtt_config,
            client_factory=lambda _client_id: client,
            published_at=PUBLISHED_AT,
        )


def test_broker_unavailable_has_actionable_publisher_and_subscriber_errors(
    result, mqtt_config
):
    def factory(_client_id):
        return UnavailableClient()

    with pytest.raises(MqttConnectionError, match="Start an external local broker"):
        publish_forecast_result(
            result,
            mqtt_config,
            client_factory=factory,
            published_at=PUBLISHED_AT,
        )
    with pytest.raises(MqttConnectionError, match="Start an external local broker"):
        run_debug_subscriber(mqtt_config, client_factory=factory, max_messages=1)


def test_debug_subscriber_validates_and_prints_without_forecasting(payloads, mqtt_config):
    messages = [(payload["topic"], serialize_payload(payload).encode()) for payload in payloads]
    client = FakeSubscriberClient(messages)
    output = []
    count = run_debug_subscriber(
        mqtt_config,
        client_factory=lambda _client_id: client,
        output=output.append,
        max_messages=5,
    )
    assert count == 5
    assert len(output) == 5
    assert client.subscription == ("pm25/v0/forecast/+", 1)
    assert client.disconnected and client.loop_stopped


def test_debug_subscriber_ignores_qos_one_duplicates(payloads, mqtt_config):
    messages = [
        (payload["topic"], serialize_payload(payload).encode())
        for payload in (*payloads, *payloads)
    ]
    client = FakeSubscriberClient(messages)
    output = []
    count = run_debug_subscriber(
        mqtt_config,
        client_factory=lambda _client_id: client,
        output=output.append,
        max_messages=5,
    )
    assert count == 5
    assert len([line for line in output if line.startswith("TOPIC")]) == 5
    assert len([line for line in output if line.startswith("DUPLICATE IGNORED")]) == 5


def test_transport_and_subscriber_do_not_contain_a_second_forecasting_pipeline():
    transport_source = (SRC / "pm25_forecasting" / "transport" / "mqtt.py").read_text(
        encoding="utf-8"
    )
    subscriber_source = (ROOT / "scripts" / "subscribe_forecasts.py").read_text(
        encoding="utf-8"
    )
    for forbidden in (
        "build_feature_table",
        "build_issue_feature_rows",
        "load_issue_history_wide",
        "load_verified_model_pack",
        "xgboost",
        ".fit(",
        ".predict(",
        "forecast_strict_replay",
    ):
        assert forbidden not in transport_source
        assert forbidden not in subscriber_source


def test_outbound_messages_are_stable_json(payloads, result, mqtt_config):
    messages = outbound_messages(result, mqtt_config, published_at=PUBLISHED_AT)
    assert len(messages) == 5
    for message, payload in zip(messages, payloads, strict=True):
        assert json.loads(message.payload) == payload
        assert message.message_id == payload["message_id"]
        assert message.region == payload["region"]

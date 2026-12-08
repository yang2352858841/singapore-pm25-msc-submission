"""Validated MQTT projection and transport for canonical forecast results."""

from __future__ import annotations

import hashlib
import json
import math
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from pathlib import Path
from threading import Event
from typing import TYPE_CHECKING, Any, TextIO
from zoneinfo import ZoneInfo

import paho.mqtt.client as mqtt

from pm25_forecasting.config import load_json_config
from pm25_forecasting.forecasting.contracts import ForecastResult
from pm25_forecasting.forecasting.cues import build_presentation_cue

if TYPE_CHECKING:
    from pm25_forecasting.forecasting.live import LiveForecastRun

REGIONS = ("north", "south", "east", "west", "central")
HORIZONS = (1, 3, 6)
SGT = ZoneInfo("Asia/Singapore")
MESSAGE_TYPE = "REGIONAL_FORECAST"
DEPLOYMENT_NODE_TYPE = "VIRTUAL_REGIONAL_NODE"


class MqttTransportError(RuntimeError):
    """Base error for actionable MQTT transport failures."""


class MqttConnectionError(MqttTransportError):
    """Raised when an MQTT broker connection cannot be established or is lost."""


class MqttPublishError(MqttTransportError):
    """Raised when a message cannot be acknowledged at the configured QoS."""


class MqttMessageValidationError(ValueError):
    """Raised when an MQTT forecast payload violates its configured contract."""


@dataclass(frozen=True)
class MqttConfig:
    """Validated local-broker configuration for a supported MQTT profile."""

    config_version: str
    mqtt_schema_version: str
    message_schema_version: str
    supported_modes: tuple[str, ...]
    host: str
    port: int
    keepalive_seconds: int
    qos: int
    base_topic: str
    publisher_client_id: str
    subscriber_client_id: str
    retain: bool
    connect_timeout_seconds: float
    publish_timeout_seconds: float

    @property
    def subscription_topic(self) -> str:
        """Return the wildcard covering exactly the regional topic level."""
        return f"{self.base_topic}/+"


@dataclass(frozen=True)
class OutboundMessage:
    """One serialized regional message ready for MQTT publication."""

    topic: str
    payload: str
    message_id: str
    region: str


@dataclass(frozen=True)
class PublishedMessage:
    """Acknowledged MQTT publication metadata."""

    topic: str
    message_id: str
    region: str
    mqtt_mid: int


ClientFactory = Callable[[str], Any]


def load_mqtt_config(path: Path) -> MqttConfig:
    """Load and fail closed on an unsafe or incompatible MQTT config."""
    raw = load_json_config(path)
    client_ids = raw.get("client_ids")
    if not isinstance(client_ids, dict):
        raise ValueError("MQTT config client_ids must be an object")
    config = MqttConfig(
        config_version=str(raw.get("config_version", "")),
        mqtt_schema_version=str(raw.get("mqtt_schema_version", "")),
        message_schema_version=str(raw.get("message_schema_version", "")),
        supported_modes=tuple(str(mode) for mode in raw.get("supported_modes", [])),
        host=str(raw.get("host", "")).strip(),
        port=int(raw.get("port", 0)),
        keepalive_seconds=int(raw.get("keepalive_seconds", 0)),
        qos=int(raw.get("qos", -1)),
        base_topic=str(raw.get("base_topic", "")).strip().strip("/"),
        publisher_client_id=str(client_ids.get("publisher", "")).strip(),
        subscriber_client_id=str(client_ids.get("subscriber", "")).strip(),
        retain=raw.get("retain"),
        connect_timeout_seconds=float(raw.get("connect_timeout_seconds", 0.0)),
        publish_timeout_seconds=float(raw.get("publish_timeout_seconds", 0.0)),
    )
    profile = (
        config.config_version,
        config.mqtt_schema_version,
        config.message_schema_version,
    )
    legacy_profile = (
        "mqtt_transport_v0_config_v1",
        "pm25_mqtt_transport_v0",
        "pm25_forecast_message_v1",
    )
    phase7d_profile = (
        "phase7d_mqtt_transport_v1_config_v1",
        "pm25_mqtt_transport_v1",
        "pm25_forecast_message_v2",
    )
    if profile == legacy_profile:
        config = replace(config, supported_modes=("HISTORICAL_REPLAY",))
    elif profile == phase7d_profile:
        if config.supported_modes != ("LIVE", "HISTORICAL_REPLAY"):
            raise ValueError("Phase 7D MQTT config must support LIVE and HISTORICAL_REPLAY")
    else:
        raise ValueError("Unsupported MQTT config/schema profile")
    if not config.host or not 1 <= config.port <= 65535:
        raise ValueError("MQTT host and port must identify a valid broker endpoint")
    if config.keepalive_seconds <= 0:
        raise ValueError("MQTT keepalive_seconds must be positive")
    if config.qos != 1:
        raise ValueError("D1 MQTT v0 requires QoS 1")
    if not config.base_topic or "+" in config.base_topic or "#" in config.base_topic:
        raise ValueError("MQTT base_topic must be non-empty and contain no wildcards")
    if not config.publisher_client_id or not config.subscriber_client_id:
        raise ValueError("MQTT publisher and subscriber client IDs are required")
    if type(config.retain) is not bool or config.retain:
        raise ValueError("MQTT forecast transport requires retain=false")
    if config.connect_timeout_seconds <= 0 or config.publish_timeout_seconds <= 0:
        raise ValueError("MQTT connection and publish timeouts must be positive")
    return config


def topic_for_region(config: MqttConfig, region: str) -> str:
    """Return one deterministic topic for a canonical virtual regional node."""
    if region not in REGIONS:
        raise ValueError(f"Unknown MQTT forecast region: {region}")
    return f"{config.base_topic}/{region}"


def dedupe_key(region: str, issue_time: datetime, model_version: str) -> str:
    """Return the frozen human-auditable deployment identity."""
    if region not in REGIONS:
        raise ValueError(f"Unknown MQTT forecast region: {region}")
    if issue_time.tzinfo is None or issue_time.utcoffset() is None:
        raise ValueError("MQTT dedupe issue_time must be timezone-aware")
    if not model_version:
        raise ValueError("MQTT dedupe model_version cannot be empty")
    return f"{region}|{issue_time.isoformat()}|{model_version}"


def message_id_for(region: str, issue_time: datetime, model_version: str) -> str:
    """Hash the frozen deployment identity without introducing randomness."""
    identity = dedupe_key(region, issue_time, model_version)
    return f"sha256:{hashlib.sha256(identity.encode('utf-8')).hexdigest()}"


def _regional_status(observation_status: str, forecast_statuses: list[str]) -> str:
    return (
        "AVAILABLE"
        if observation_status == "AVAILABLE"
        and all(status == "AVAILABLE" for status in forecast_statuses)
        else "PARTIAL"
    )


def _result_indexes(
    result: ForecastResult,
    config: MqttConfig,
) -> tuple[dict[str, Any], dict[Any, Any], dict[str, Any]]:
    if result.schema_version != "forecast_result_v1":
        raise MqttMessageValidationError("MQTT transport requires forecast_result_v1")
    if result.mode not in config.supported_modes:
        raise MqttMessageValidationError(
            f"MQTT config does not support ForecastResult mode {result.mode}"
        )
    if result.regions != REGIONS or result.forecast_horizons_hours != HORIZONS:
        raise MqttMessageValidationError("ForecastResult must contain five regions and 1h/3h/6h")
    observations = {row.region: row for row in result.current_historical_pm25}
    forecasts = {(row.region, row.horizon_hours): row for row in result.forecasts}
    trends = {row.region: row for row in result.derived_trend}
    expected_forecasts = {(region, horizon) for region in REGIONS for horizon in HORIZONS}
    if set(observations) != set(REGIONS) or set(forecasts) != expected_forecasts:
        raise MqttMessageValidationError("ForecastResult is missing a regional observation or forecast")
    if set(trends) != set(REGIONS):
        raise MqttMessageValidationError("ForecastResult is missing a regional trend")
    return observations, forecasts, trends


def regional_payloads(
    result: ForecastResult,
    config: MqttConfig,
    *,
    published_at: datetime | None = None,
    live_run: LiveForecastRun | None = None,
) -> tuple[dict[str, Any], ...]:
    """Project one canonical ForecastResult into five regional MQTT payloads."""
    observations, forecasts, trends = _result_indexes(result, config)
    is_phase7d = config.message_schema_version == "pm25_forecast_message_v2"
    if result.mode == "LIVE":
        if not is_phase7d or live_run is None:
            raise MqttMessageValidationError(
                "LIVE MQTT publication requires the Phase 7D schema and LiveForecastRun context"
            )
        if live_run.forecast_result != result or live_run.mode != "LIVE":
            raise MqttMessageValidationError("LiveForecastRun does not match ForecastResult")
    elif live_run is not None:
        raise MqttMessageValidationError("LiveForecastRun context is invalid for historical replay")
    transport_time = published_at or datetime.now(tz=SGT)
    if transport_time.tzinfo is None or transport_time.utcoffset() is None:
        raise ValueError("published_at must be timezone-aware")
    transport_time = transport_time.astimezone(SGT)

    payloads: list[dict[str, Any]] = []
    for region in REGIONS:
        observation = observations[region]
        region_forecasts = {horizon: forecasts[(region, horizon)] for horizon in HORIZONS}
        identity = dedupe_key(region, result.issue_time, result.model_version)
        message_id = message_id_for(region, result.issue_time, result.model_version)
        topic = topic_for_region(config, region)
        freshness = (
            live_run.freshness.classification
            if live_run is not None
            else "HISTORICAL_REPLAY"
        )
        cue = build_presentation_cue(
            observation,
            tuple(region_forecasts[horizon] for horizon in HORIZONS),
            trends[region],
            freshness=freshness,
        )
        payload = {
            "schema_version": config.message_schema_version,
            "mqtt_schema_version": config.mqtt_schema_version,
            "message_type": MESSAGE_TYPE,
            "message_id": message_id,
            "dedupe_key": identity,
            "forecast_result_id": result.result_id,
            "mode": result.mode,
            "deployment_node_type": DEPLOYMENT_NODE_TYPE,
            "region": region,
            "region_label": region.title(),
            "issue_time": result.issue_time.isoformat(),
            "information_cutoff": result.information_cutoff.isoformat(),
            "model_family": result.model_family,
            "model_version": result.model_version,
            "model_pack": result.model_pack,
            "replay_fold": result.replay_fold,
            "current_pm25": {
                "observation_time": observation.observation_time.isoformat(),
                "value": observation.pm25_ugm3,
                "unit": observation.unit,
                "status": observation.status,
                "value_type": (
                    "OFFICIAL_CURRENT_OBSERVATION"
                    if result.mode == "LIVE"
                    else "OFFICIAL_HISTORICAL_OBSERVATION"
                ),
            },
            "forecasts": {
                f"{horizon}h": {
                    "horizon_hours": horizon,
                    "target_time": region_forecasts[horizon].target_time.isoformat(),
                    "value": region_forecasts[horizon].predicted_pm25_ugm3,
                    "unit": observation.unit,
                    "status": region_forecasts[horizon].status,
                    "value_type": "PROJECT_MODEL_FORECAST",
                }
                for horizon in HORIZONS
            },
            "trend": trends[region].to_dict(),
            "status": _regional_status(
                observation.status,
                [region_forecasts[horizon].status for horizon in HORIZONS],
            ),
            "forecast_result_status": result.status,
            "warnings": list(result.warnings),
            "provenance": result.provenance.to_dict(),
            "published_at": transport_time.isoformat(),
            "topic": topic,
            "qos": config.qos,
            "retain": config.retain,
        }
        if is_phase7d:
            if live_run is not None:
                source_context = {
                    "source_id": live_run.source["source_id"],
                    "source_name": live_run.source["source_name"],
                    "source_observation_timestamp": live_run.source[
                        "source_observation_timestamp"
                    ],
                    "source_updated_timestamp": live_run.source[
                        "source_updated_timestamp"
                    ],
                    "retrieval_timestamp": live_run.source["retrieval_timestamp"],
                    "source_status": live_run.source["source_status"],
                    "fallback_status": live_run.source["fallback_status"],
                    "freshness": live_run.freshness.to_dict(),
                }
                model_identity = dict(live_run.model_identity)
            else:
                source_context = {
                    "source_id": result.provenance.source_dataset_id,
                    "source_name": "Official historical five-region PM2.5",
                    "source_observation_timestamp": observation.observation_time.isoformat(),
                    "source_updated_timestamp": None,
                    "retrieval_timestamp": None,
                    "source_status": "HISTORICAL_REPLAY",
                    "fallback_status": "NOT_APPLICABLE",
                    "freshness": {
                        "classification": "HISTORICAL_REPLAY",
                        "policy_status": "NOT_APPLICABLE",
                    },
                }
                model_identity = {
                    "historical_replay_model": result.model_version,
                    "operational_runtime_model": None,
                    "scientific_final_evaluation_model": (
                        "phase6a_fg0_pm25_final_evaluation_v1"
                    ),
                    "same_model_artifacts": False,
                }
            payload["source_context"] = source_context
            payload["model_identity"] = model_identity
            payload["presentation_cue"] = cue.to_dict()
        validate_regional_payload(payload, config, expected_topic=topic)
        payloads.append(payload)
    return tuple(payloads)


def serialize_payload(payload: Mapping[str, Any]) -> str:
    """Serialize a validated payload deterministically without NaN values."""
    return json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )


def outbound_messages(
    result: ForecastResult,
    config: MqttConfig,
    *,
    published_at: datetime | None = None,
    live_run: LiveForecastRun | None = None,
) -> tuple[OutboundMessage, ...]:
    """Create the five topic/payload pairs accepted by the publisher."""
    return tuple(
        OutboundMessage(
            topic=str(payload["topic"]),
            payload=serialize_payload(payload),
            message_id=str(payload["message_id"]),
            region=str(payload["region"]),
        )
        for payload in regional_payloads(
            result,
            config,
            published_at=published_at,
            live_run=live_run,
        )
    )


def _parse_timestamp(value: Any, field: str) -> datetime:
    if not isinstance(value, str):
        raise MqttMessageValidationError(f"{field} must be an ISO-8601 string")
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as error:
        raise MqttMessageValidationError(f"{field} is not a valid ISO-8601 timestamp") from error
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise MqttMessageValidationError(f"{field} must include a timezone offset")
    return parsed


def _require_nonempty_string(payload: Mapping[str, Any], field: str) -> str:
    value = payload.get(field)
    if not isinstance(value, str) or not value:
        raise MqttMessageValidationError(f"{field} must be a non-empty string")
    return value


def _require_finite_number(value: Any, field: str, *, nullable: bool = False) -> None:
    if value is None and nullable:
        return
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise MqttMessageValidationError(f"{field} must be numeric")
    if not math.isfinite(float(value)):
        raise MqttMessageValidationError(f"{field} must be finite")


def validate_regional_payload(
    payload: Mapping[str, Any],
    config: MqttConfig,
    *,
    expected_topic: str | None = None,
) -> None:
    """Fail closed on malformed, incomplete, or scientifically inconsistent messages."""
    required = {
        "schema_version", "mqtt_schema_version", "message_type", "message_id",
        "dedupe_key", "forecast_result_id", "mode", "deployment_node_type", "region",
        "region_label", "issue_time", "information_cutoff", "model_family",
        "model_version", "model_pack", "replay_fold", "current_pm25", "forecasts",
        "trend", "status", "forecast_result_status", "warnings", "provenance",
        "published_at", "topic", "qos", "retain",
    }
    missing = required.difference(payload)
    if missing:
        raise MqttMessageValidationError(f"MQTT payload is missing fields: {sorted(missing)}")
    is_phase7d = config.message_schema_version == "pm25_forecast_message_v2"
    if is_phase7d:
        phase7d_required = {"source_context", "model_identity", "presentation_cue"}
        phase7d_missing = phase7d_required.difference(payload)
        if phase7d_missing:
            raise MqttMessageValidationError(
                f"Phase 7D MQTT payload is missing fields: {sorted(phase7d_missing)}"
            )
    if payload["schema_version"] != config.message_schema_version:
        raise MqttMessageValidationError("Regional message schema version is invalid")
    if payload["mqtt_schema_version"] != config.mqtt_schema_version:
        raise MqttMessageValidationError("MQTT transport schema version is invalid")
    if payload["message_type"] != MESSAGE_TYPE:
        raise MqttMessageValidationError("MQTT message type is invalid")
    mode = payload["mode"]
    if mode not in config.supported_modes:
        raise MqttMessageValidationError("MQTT payload mode is not supported by the config")
    if payload["deployment_node_type"] != DEPLOYMENT_NODE_TYPE:
        raise MqttMessageValidationError("Payload does not identify a virtual regional node")

    region = _require_nonempty_string(payload, "region")
    if region not in REGIONS or payload["region_label"] != region.title():
        raise MqttMessageValidationError("Payload region is not canonical")
    topic = topic_for_region(config, region)
    if payload["topic"] != topic or (expected_topic is not None and expected_topic != topic):
        raise MqttMessageValidationError("MQTT topic does not match payload region")
    if payload["qos"] != config.qos or payload["retain"] is not config.retain:
        raise MqttMessageValidationError("MQTT QoS or retain metadata differs from config")

    issue_time = _parse_timestamp(payload["issue_time"], "issue_time")
    information_cutoff = _parse_timestamp(payload["information_cutoff"], "information_cutoff")
    if issue_time.utcoffset() != timedelta(hours=8) or issue_time.minute or issue_time.second:
        raise MqttMessageValidationError("issue_time must be an exact Asia/Singapore hour")
    if information_cutoff != issue_time - timedelta(hours=1):
        raise MqttMessageValidationError("information_cutoff must preserve Scenario B t-1")
    _parse_timestamp(payload["published_at"], "published_at")

    model_version = _require_nonempty_string(payload, "model_version")
    for field in ("forecast_result_id", "model_family", "model_pack", "replay_fold"):
        _require_nonempty_string(payload, field)
    identity = dedupe_key(region, issue_time, model_version)
    if payload["dedupe_key"] != identity:
        raise MqttMessageValidationError("MQTT dedupe identity is invalid")
    if payload["message_id"] != message_id_for(region, issue_time, model_version):
        raise MqttMessageValidationError("MQTT message_id is invalid")

    current = payload["current_pm25"]
    if not isinstance(current, dict):
        raise MqttMessageValidationError("current_pm25 must be an object")
    if _parse_timestamp(current.get("observation_time"), "current_pm25.observation_time") != information_cutoff:
        raise MqttMessageValidationError("Current observation must be the t-1 information cutoff")
    _require_finite_number(current.get("value"), "current_pm25.value", nullable=True)
    expected_value_type = (
        "OFFICIAL_CURRENT_OBSERVATION"
        if mode == "LIVE"
        else "OFFICIAL_HISTORICAL_OBSERVATION"
    )
    if current.get("unit") != "ug/m3" or current.get("value_type") != expected_value_type:
        raise MqttMessageValidationError("Current value metadata is invalid")
    _require_nonempty_string(current, "status")

    forecasts = payload["forecasts"]
    if not isinstance(forecasts, dict) or set(forecasts) != {"1h", "3h", "6h"}:
        raise MqttMessageValidationError("Forecasts must contain exactly 1h, 3h, and 6h")
    for horizon in HORIZONS:
        point = forecasts[f"{horizon}h"]
        if not isinstance(point, dict) or point.get("horizon_hours") != horizon:
            raise MqttMessageValidationError(f"Forecast {horizon}h horizon metadata is invalid")
        target = _parse_timestamp(point.get("target_time"), f"forecasts.{horizon}h.target_time")
        if target != issue_time + timedelta(hours=horizon):
            raise MqttMessageValidationError(f"Forecast {horizon}h target time is misaligned")
        _require_finite_number(point.get("value"), f"forecasts.{horizon}h.value")
        if point.get("unit") != "ug/m3" or point.get("value_type") != "PROJECT_MODEL_FORECAST":
            raise MqttMessageValidationError(f"Forecast {horizon}h metadata is invalid")
        _require_nonempty_string(point, "status")

    trend = payload["trend"]
    if not isinstance(trend, dict) or trend.get("region") != region:
        raise MqttMessageValidationError("Trend does not match the payload region")
    if trend.get("comparison_horizon_hours") != 6:
        raise MqttMessageValidationError("Trend must preserve the v0 +6h comparison")
    if not isinstance(payload["warnings"], list) or not all(
        isinstance(warning, str) for warning in payload["warnings"]
    ):
        raise MqttMessageValidationError("warnings must be a list of strings")

    provenance = payload["provenance"]
    if not isinstance(provenance, dict):
        raise MqttMessageValidationError("provenance must be an object")
    expected_provenance = {
        "feature_group": "FG0_PM25",
        "development_period": mode == "HISTORICAL_REPLAY",
        "out_of_sample_for_loaded_fold_model": mode == "HISTORICAL_REPLAY",
        "final_holdout_accessed_by_runtime": False,
        "eligible_for_final_holdout_claim": False,
    }
    for field, expected in expected_provenance.items():
        if provenance.get(field) != expected:
            raise MqttMessageValidationError(f"Forecast provenance is invalid for {field}")
    if payload["status"] not in {"AVAILABLE", "PARTIAL"}:
        raise MqttMessageValidationError("Regional availability status is invalid")
    valid_result_statuses = {"SUCCESS"} if mode == "HISTORICAL_REPLAY" else {"SUCCESS", "STALE"}
    if payload["forecast_result_status"] not in valid_result_statuses:
        raise MqttMessageValidationError("ForecastResult status is invalid for the payload mode")

    if is_phase7d:
        source = payload["source_context"]
        identity_block = payload["model_identity"]
        cue = payload["presentation_cue"]
        if not isinstance(source, dict) or not isinstance(identity_block, dict):
            raise MqttMessageValidationError("Phase 7D source/model context must be objects")
        if not isinstance(cue, dict):
            raise MqttMessageValidationError("Phase 7D presentation cue must be an object")
        if source.get("source_observation_timestamp") != current.get("observation_time"):
            raise MqttMessageValidationError("Source timestamp does not match current observation")
        freshness = source.get("freshness")
        if not isinstance(freshness, dict):
            raise MqttMessageValidationError("Phase 7D freshness context must be an object")
        expected_freshness = (
            "HISTORICAL_REPLAY"
            if mode == "HISTORICAL_REPLAY"
            else ("FRESH" if payload["forecast_result_status"] == "SUCCESS" else "STALE")
        )
        if freshness.get("classification") != expected_freshness:
            raise MqttMessageValidationError("MQTT freshness classification is inconsistent")
        if mode == "LIVE":
            if identity_block.get("operational_runtime_model") != model_version:
                raise MqttMessageValidationError("Operational model identity is inconsistent")
            if identity_block.get("scientific_final_evaluation_model") != (
                "phase6a_fg0_pm25_final_evaluation_v1"
            ):
                raise MqttMessageValidationError("Scientific model identity is missing")
        elif identity_block.get("historical_replay_model") != model_version:
            raise MqttMessageValidationError("Historical replay model identity is inconsistent")
        if cue.get("trend") != trend.get("direction"):
            raise MqttMessageValidationError("Presentation cue trend is inconsistent")
        if cue.get("confidence") != "UNAVAILABLE_POINT_FORECAST_ONLY":
            raise MqttMessageValidationError("Unsupported confidence claim in presentation cue")
        if cue.get("rapid_rise") != "UNAVAILABLE_NO_FROZEN_OPERATIONAL_THRESHOLD":
            raise MqttMessageValidationError("Unsupported rapid-rise claim in presentation cue")
        if cue.get("claim_boundary") != "INFORMATION_ONLY_NOT_WARNING_OR_HEALTH_GUIDANCE":
            raise MqttMessageValidationError("Presentation cue claim boundary is missing")


def parse_regional_message(topic: str, payload: bytes | str, config: MqttConfig) -> dict[str, Any]:
    """Decode and validate one subscriber message against its MQTT topic."""
    try:
        text = payload.decode("utf-8") if isinstance(payload, bytes) else payload
    except UnicodeDecodeError as error:
        raise MqttMessageValidationError("MQTT payload is not valid UTF-8") from error
    try:
        decoded = json.loads(text)
    except (json.JSONDecodeError, TypeError) as error:
        raise MqttMessageValidationError("MQTT payload is not valid JSON") from error
    if not isinstance(decoded, dict):
        raise MqttMessageValidationError("MQTT payload root must be an object")
    validate_regional_payload(decoded, config, expected_topic=topic)
    return decoded


def format_regional_message(payload: Mapping[str, Any]) -> str:
    """Render one concise debug-subscriber line after schema validation."""
    forecasts = payload["forecasts"]
    freshness = payload.get("source_context", {}).get("freshness", {}).get(
        "classification", "N/A"
    )
    caution = payload.get("presentation_cue", {}).get("caution", "N/A")
    return (
        f"TOPIC {payload['topic']} | {payload['mode']} | {payload['region_label']} | "
        f"issue {payload['issue_time']} | +1h {forecasts['1h']['value']:.2f} | "
        f"+3h {forecasts['3h']['value']:.2f} | +6h {forecasts['6h']['value']:.2f} | "
        f"trend {payload['trend'].get('direction') or 'N/A'} | "
        f"freshness {freshness} | caution {caution} | "
        f"status {payload['status']} | id {payload['message_id']}"
    )


def _default_client(client_id: str) -> mqtt.Client:
    return mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id=client_id,
        protocol=mqtt.MQTTv311,
        reconnect_on_failure=False,
    )


def _mqtt_code(value: Any) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return -1


def publish_forecast_result(
    result: ForecastResult,
    config: MqttConfig,
    *,
    client_factory: ClientFactory | None = None,
    published_at: datetime | None = None,
    live_run: LiveForecastRun | None = None,
) -> tuple[PublishedMessage, ...]:
    """Publish five validated ForecastResult projections and await QoS 1 acknowledgements."""
    messages = outbound_messages(
        result,
        config,
        published_at=published_at,
        live_run=live_run,
    )
    client = (client_factory or _default_client)(config.publisher_client_id)
    connection_event = Event()
    connection_failures: list[str] = []
    loop_started = False

    def on_connect(_client, _userdata, _flags, reason_code, _properties) -> None:
        if reason_code != 0:
            connection_failures.append(f"broker rejected connection: {reason_code}")
        connection_event.set()

    def on_connect_fail(_client, _userdata) -> None:
        connection_failures.append("broker connection failed")
        connection_event.set()

    client.on_connect = on_connect
    client.on_connect_fail = on_connect_fail
    try:
        try:
            connect_code = client.connect(config.host, config.port, keepalive=config.keepalive_seconds)
        except OSError as error:
            raise MqttConnectionError(
                f"Cannot connect to MQTT broker at {config.host}:{config.port}: {error}. "
                "Start an external local broker and retry."
            ) from error
        if _mqtt_code(connect_code) != mqtt.MQTT_ERR_SUCCESS:
            raise MqttConnectionError(
                f"MQTT connect call failed for {config.host}:{config.port} with code {connect_code}"
            )
        client.loop_start()
        loop_started = True
        if not connection_event.wait(config.connect_timeout_seconds):
            raise MqttConnectionError(
                f"Timed out waiting for MQTT broker acknowledgement at {config.host}:{config.port}"
            )
        if connection_failures:
            raise MqttConnectionError(
                f"MQTT connection to {config.host}:{config.port} failed: {connection_failures[-1]}"
            )

        published: list[PublishedMessage] = []
        for message in messages:
            try:
                info = client.publish(
                    message.topic, payload=message.payload, qos=config.qos, retain=config.retain
                )
                if _mqtt_code(info.rc) != mqtt.MQTT_ERR_SUCCESS:
                    raise MqttPublishError(
                        f"Publish queue rejected {message.topic} with code {info.rc}"
                    )
                info.wait_for_publish(timeout=config.publish_timeout_seconds)
                if not info.is_published():
                    raise MqttPublishError(
                        f"Timed out waiting for QoS 1 acknowledgement on {message.topic}"
                    )
            except MqttPublishError:
                raise
            except (RuntimeError, ValueError, OSError) as error:
                raise MqttPublishError(f"Failed to publish {message.topic}: {error}") from error
            published.append(
                PublishedMessage(
                    topic=message.topic,
                    message_id=message.message_id,
                    region=message.region,
                    mqtt_mid=int(info.mid),
                )
            )
        return tuple(published)
    finally:
        if loop_started:
            try:
                client.disconnect()
            finally:
                client.loop_stop()


def run_debug_subscriber(
    config: MqttConfig,
    *,
    client_factory: ClientFactory | None = None,
    output: Callable[[str], None] = print,
    error_stream: TextIO = sys.stderr,
    max_messages: int | None = None,
) -> int:
    """Subscribe, validate, and print regional forecasts without performing inference."""
    if max_messages is not None and max_messages <= 0:
        raise ValueError("max_messages must be positive when supplied")
    client = (client_factory or _default_client)(config.subscriber_client_id)
    connection_event = Event()
    stop_event = Event()
    stopping = Event()
    failures: list[str] = []
    seen_payloads: dict[str, str] = {}
    received_count = 0
    loop_started = False

    def on_connect(active_client, _userdata, _flags, reason_code, _properties) -> None:
        if reason_code != 0:
            failures.append(f"broker rejected connection: {reason_code}")
            connection_event.set()
            stop_event.set()
            return
        subscribe_code, _mid = active_client.subscribe(config.subscription_topic, qos=config.qos)
        if _mqtt_code(subscribe_code) != mqtt.MQTT_ERR_SUCCESS:
            failures.append(f"subscription failed with code {subscribe_code}")
            stop_event.set()
        connection_event.set()

    def on_connect_fail(_client, _userdata) -> None:
        failures.append("broker connection failed")
        connection_event.set()
        stop_event.set()

    def on_disconnect(_client, _userdata, _disconnect_flags, reason_code, _properties) -> None:
        if not stopping.is_set() and reason_code != 0:
            failures.append(f"subscriber disconnected unexpectedly: {reason_code}")
            stop_event.set()

    def on_message(_client, _userdata, message) -> None:
        nonlocal received_count
        try:
            parsed = parse_regional_message(message.topic, message.payload, config)
        except MqttMessageValidationError as error:
            print(f"REJECTED {message.topic}: {error}", file=error_stream, flush=True)
            return
        dedupe_identity = str(parsed["message_id"])
        semantic_payload = dict(parsed)
        semantic_payload.pop("published_at", None)
        semantic_json = serialize_payload(semantic_payload)
        previous = seen_payloads.get(dedupe_identity)
        if previous is not None:
            if previous == semantic_json:
                output(f"DUPLICATE IGNORED {message.topic} | id {dedupe_identity}")
            else:
                print(
                    f"REJECTED CONFLICTING DUPLICATE {message.topic}: id {dedupe_identity}",
                    file=error_stream,
                    flush=True,
                )
            return
        seen_payloads[dedupe_identity] = semantic_json
        output(format_regional_message(parsed))
        received_count += 1
        if max_messages is not None and received_count >= max_messages:
            stop_event.set()

    client.on_connect = on_connect
    client.on_connect_fail = on_connect_fail
    client.on_disconnect = on_disconnect
    client.on_message = on_message
    try:
        try:
            connect_code = client.connect(config.host, config.port, keepalive=config.keepalive_seconds)
        except OSError as error:
            raise MqttConnectionError(
                f"Cannot connect subscriber to MQTT broker at {config.host}:{config.port}: "
                f"{error}. Start an external local broker and retry."
            ) from error
        if _mqtt_code(connect_code) != mqtt.MQTT_ERR_SUCCESS:
            raise MqttConnectionError(f"MQTT subscriber connect call failed with code {connect_code}")
        client.loop_start()
        loop_started = True
        if not connection_event.wait(config.connect_timeout_seconds):
            raise MqttConnectionError(
                f"Timed out waiting for MQTT broker acknowledgement at {config.host}:{config.port}"
            )
        if failures:
            raise MqttConnectionError(f"MQTT subscriber failed: {failures[-1]}")
        while not stop_event.wait(0.25):
            pass
        if failures:
            raise MqttConnectionError(f"MQTT subscriber stopped: {failures[-1]}")
        return received_count
    finally:
        stopping.set()
        if loop_started:
            try:
                client.disconnect()
            finally:
                client.loop_stop()

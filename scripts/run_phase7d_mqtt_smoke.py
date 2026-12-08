"""Run a controlled real-broker Phase 7D MQTT round-trip smoke."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from threading import Event, Lock
from time import monotonic
from zoneinfo import ZoneInfo

import paho.mqtt.client as mqtt

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.data.live_pm25 import LivePM25SourceError
from pm25_forecasting.forecasting import ForecastRequest, forecast_strict_replay
from pm25_forecasting.forecasting.live import LivePM25RuntimeError, run_live_forecast
from pm25_forecasting.forecasting.runtime import normalize_issue_time
from pm25_forecasting.transport import (
    MqttTransportError,
    load_mqtt_config,
    parse_regional_message,
    publish_forecast_result,
    regional_payloads,
)

SGT = ZoneInfo("Asia/Singapore")
DEFAULT_CONFIG = ROOT / "configs" / "phase7d_mqtt_v1.json"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the Phase 7D local MQTT smoke")
    parser.add_argument("mode", choices=("live", "replay"))
    parser.add_argument(
        "--issue-time",
        default="2024-10-15T14:00:00+08:00",
        help="Replay issue time; ignored in live mode",
    )
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output", type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    client = None
    loop_started = False
    try:
        config = load_mqtt_config(args.config.resolve())
        if args.mode == "live":
            live_run = run_live_forecast(root=ROOT)
            result = live_run.forecast_result
        else:
            result = forecast_strict_replay(
                ForecastRequest(issue_time=normalize_issue_time(args.issue_time)),
                root=ROOT,
            )
            live_run = None

        published_at = datetime.now(tz=SGT)
        expected = regional_payloads(
            result,
            config,
            published_at=published_at,
            live_run=live_run,
        )
        received: list[dict[str, object]] = []
        received_lock = Lock()
        connected = Event()
        complete = Event()
        subscriber_errors: list[str] = []
        client = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
            client_id=f"{config.subscriber_client_id}-smoke",
            protocol=mqtt.MQTTv311,
            reconnect_on_failure=False,
        )

        def on_connect(active_client, _userdata, _flags, reason_code, _properties):
            if reason_code != 0:
                subscriber_errors.append(f"broker rejected subscriber: {reason_code}")
                connected.set()
                return
            code, _mid = active_client.subscribe(config.subscription_topic, qos=config.qos)
            if int(code) != mqtt.MQTT_ERR_SUCCESS:
                subscriber_errors.append(f"subscribe failed: {code}")
            connected.set()

        def on_message(_client, _userdata, message):
            try:
                payload = parse_regional_message(message.topic, message.payload, config)
            except Exception as error:  # Evidence captures any validation failure.
                subscriber_errors.append(str(error))
                complete.set()
                return
            with received_lock:
                received.append(payload)
                if len(received) >= 10:
                    complete.set()

        client.on_connect = on_connect
        client.on_message = on_message
        client.connect(config.host, config.port, keepalive=config.keepalive_seconds)
        client.loop_start()
        loop_started = True
        if not connected.wait(config.connect_timeout_seconds) or subscriber_errors:
            raise RuntimeError(subscriber_errors[-1] if subscriber_errors else "subscriber timeout")

        started = monotonic()
        first = publish_forecast_result(
            result,
            config,
            published_at=published_at,
            live_run=live_run,
        )
        duplicate = publish_forecast_result(
            result,
            config,
            published_at=published_at,
            live_run=live_run,
        )
        if not complete.wait(config.publish_timeout_seconds * 2):
            raise RuntimeError(f"Timed out after receiving {len(received)} of 10 messages")
        elapsed_ms = (monotonic() - started) * 1000.0
        if subscriber_errors:
            raise RuntimeError(subscriber_errors[-1])

        expected_by_id = {str(row["message_id"]): row for row in expected}
        delivery_counts: dict[str, int] = {}
        payloads_match = True
        for row in received:
            message_id = str(row["message_id"])
            delivery_counts[message_id] = delivery_counts.get(message_id, 0) + 1
            payloads_match = payloads_match and row == expected_by_id.get(message_id)
        duplicate_identity_pass = (
            set(delivery_counts) == set(expected_by_id)
            and set(delivery_counts.values()) == {2}
        )
        acknowledgement_pass = len(first) == 5 and len(duplicate) == 5
        passed = (
            len(received) == 10
            and payloads_match
            and duplicate_identity_pass
            and acknowledgement_pass
        )
        evidence = {
            "schema_version": "phase7d_mqtt_smoke_v1",
            "status": "PASS" if passed else "FAIL",
            "mode": result.mode,
            "broker": f"{config.host}:{config.port}",
            "mqtt_protocol": "3.1.1",
            "qos": config.qos,
            "retain": config.retain,
            "topic_pattern": config.subscription_topic,
            "issue_time": result.issue_time.isoformat(),
            "forecast_result_id": result.result_id,
            "model_version": result.model_version,
            "regions": list(result.regions),
            "horizons_hours": list(result.forecast_horizons_hours),
            "publish_acknowledgements": len(first) + len(duplicate),
            "valid_messages_received": len(received),
            "unique_message_ids": len(delivery_counts),
            "deliveries_per_message_id": delivery_counts,
            "payloads_match_runtime_projection": payloads_match,
            "duplicate_identity_pass": duplicate_identity_pass,
            "qos_acknowledgement_pass": acknowledgement_pass,
            "round_trip_elapsed_ms": elapsed_ms,
            "messages": list(expected),
        }
        rendered = json.dumps(evidence, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
        if args.output is not None:
            output = args.output.resolve()
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(rendered, encoding="utf-8")
            print(
                f"PHASE 7D MQTT SMOKE {evidence['status']}: "
                f"{len(received)} deliveries / {len(delivery_counts)} unique IDs; "
                f"evidence={output}"
            )
        else:
            print(json.dumps(evidence, ensure_ascii=True, sort_keys=True, indent=2))
        return 0 if passed else 1
    except (
        FileNotFoundError,
        ValueError,
        OSError,
        RuntimeError,
        LivePM25SourceError,
        LivePM25RuntimeError,
        MqttTransportError,
    ) as error:
        print(f"PHASE 7D MQTT SMOKE ERROR: {error}", file=sys.stderr)
        return 2
    finally:
        if client is not None and loop_started:
            client.disconnect()
            client.loop_stop()


if __name__ == "__main__":
    raise SystemExit(main())

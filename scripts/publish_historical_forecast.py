"""Publish one verified strict-replay ForecastResult to five MQTT topics."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.forecasting import ForecastRequest, forecast_strict_replay
from pm25_forecasting.forecasting.runtime import normalize_issue_time
from pm25_forecasting.transport import (
    MqttTransportError,
    load_mqtt_config,
    publish_forecast_result,
)

DEFAULT_CONFIG = ROOT / "configs" / "mqtt_v0.json"


def parse_args() -> argparse.Namespace:
    """Parse the bounded D1 historical-replay publisher interface."""
    parser = argparse.ArgumentParser(
        description="Publish strict fold-06 historical forecasts to a local MQTT broker."
    )
    parser.add_argument("--issue-time", required=True, help="Exact ISO-8601 SGT hour")
    parser.add_argument(
        "--config",
        type=Path,
        default=DEFAULT_CONFIG,
        help="MQTT config path (default: configs/mqtt_v0.json)",
    )
    parser.add_argument(
        "--model-pack",
        help="Optional model pack path; it must pass the existing strict-replay validation",
    )
    return parser.parse_args()


def main() -> int:
    """Run the existing forecast runtime once, then publish its result unchanged."""
    args = parse_args()
    try:
        issue_time = normalize_issue_time(args.issue_time)
        result = forecast_strict_replay(
            ForecastRequest(issue_time=issue_time, model_pack=args.model_pack),
            root=ROOT,
        )
        config = load_mqtt_config(args.config.resolve())
        published = publish_forecast_result(result, config)
    except (FileNotFoundError, ValueError, MqttTransportError) as error:
        print(f"MQTT PUBLISH ERROR: {error}", file=sys.stderr)
        return 2

    print("MODE: HISTORICAL REPLAY — NOT LIVE SENSOR DATA")
    print("VIRTUAL REGIONAL DEPLOYMENT NODES — NOT SENSORS")
    print(f"ISSUE TIME: {result.issue_time.isoformat()}")
    print(f"BROKER: {config.host}:{config.port} · QoS {config.qos} · retain={config.retain}")
    for message in published:
        print(f"PUBLISHED {message.topic} · {message.message_id} · mid={message.mqtt_mid}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


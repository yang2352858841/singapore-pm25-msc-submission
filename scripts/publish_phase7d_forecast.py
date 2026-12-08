"""Publish one Phase 7D LIVE or HISTORICAL_REPLAY forecast to MQTT."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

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
    publish_forecast_result,
)

DEFAULT_CONFIG = ROOT / "configs" / "phase7d_mqtt_v1.json"


def parse_args() -> argparse.Namespace:
    """Parse the bounded dual-mode publisher interface."""
    parser = argparse.ArgumentParser(
        description="Publish one Phase 7D forecast to five local MQTT topics."
    )
    parser.add_argument("mode", choices=("live", "replay"))
    parser.add_argument(
        "--issue-time",
        help="Exact ISO-8601 SGT hour; required for replay and ignored for live",
    )
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    return parser.parse_args()


def main() -> int:
    """Call exactly one existing runtime, then publish its canonical result."""
    args = parse_args()
    try:
        config = load_mqtt_config(args.config.resolve())
        if args.mode == "live":
            if args.issue_time:
                raise ValueError("--issue-time is not valid in live mode")
            live_run = run_live_forecast(root=ROOT)
            result = live_run.forecast_result
        else:
            if not args.issue_time:
                raise ValueError("--issue-time is required in replay mode")
            issue_time = normalize_issue_time(args.issue_time)
            result = forecast_strict_replay(ForecastRequest(issue_time=issue_time), root=ROOT)
            live_run = None
        published = publish_forecast_result(
            result,
            config,
            live_run=live_run,
        )
    except (
        FileNotFoundError,
        ValueError,
        LivePM25SourceError,
        LivePM25RuntimeError,
        MqttTransportError,
    ) as error:
        print(f"PHASE 7D MQTT PUBLISH ERROR: {error}", file=sys.stderr)
        return 2

    label = (
        "LIVE / CURRENT — OFFICIAL OBSERVATIONS + PROJECT FORECASTS"
        if result.mode == "LIVE"
        else "HISTORICAL REPLAY — NOT LIVE SENSOR DATA"
    )
    print(f"MODE: {label}")
    print("VIRTUAL REGIONAL DEPLOYMENT NODES — NOT SENSORS")
    print(f"ISSUE TIME: {result.issue_time.isoformat()}")
    print(f"MODEL: {result.model_version}")
    print(f"BROKER: {config.host}:{config.port} · QoS {config.qos} · retain={config.retain}")
    for message in published:
        print(f"PUBLISHED {message.topic} · {message.message_id} · mid={message.mqtt_mid}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

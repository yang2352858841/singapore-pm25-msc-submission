"""Validate and print MQTT regional forecast messages without forecasting."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.transport import (
    MqttTransportError,
    load_mqtt_config,
    run_debug_subscriber,
)

DEFAULT_CONFIG = ROOT / "configs" / "mqtt_v0.json"


def parse_args() -> argparse.Namespace:
    """Parse the minimal debug-subscriber interface."""
    parser = argparse.ArgumentParser(
        description="Subscribe to and validate D1 regional forecast messages."
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=DEFAULT_CONFIG,
        help="MQTT config path (default: configs/mqtt_v0.json)",
    )
    parser.add_argument(
        "--max-messages",
        type=int,
        help="Exit after this many valid messages; default is to run until Ctrl+C",
    )
    return parser.parse_args()


def main() -> int:
    """Run the subscriber and surface connection or schema failures."""
    args = parse_args()
    try:
        config = load_mqtt_config(args.config.resolve())
        if config.supported_modes == ("HISTORICAL_REPLAY",):
            print("MODE: HISTORICAL REPLAY — NOT LIVE SENSOR DATA")
        else:
            print("MODES: LIVE / CURRENT + HISTORICAL REPLAY (PAYLOAD-LABELLED)")
        print("VIRTUAL REGIONAL DEPLOYMENT NODES — NOT SENSORS")
        print(
            f"SUBSCRIBING {config.subscription_topic} at "
            f"{config.host}:{config.port} · QoS {config.qos}"
        )
        count = run_debug_subscriber(config, max_messages=args.max_messages)
        print(f"SUBSCRIBER COMPLETE: {count} valid message(s)")
    except KeyboardInterrupt:
        print("SUBSCRIBER STOPPED BY USER")
        return 0
    except (FileNotFoundError, ValueError, MqttTransportError) as error:
        print(f"MQTT SUBSCRIBER ERROR: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

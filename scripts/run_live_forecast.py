"""Run official-source live PM2.5 with the configured operational FG0 pack."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.data.live_pm25 import LivePM25SourceError
from pm25_forecasting.forecasting.live import LivePM25RuntimeError, run_live_forecast


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Run live/current five-region PM2.5 ingestion and the configured "
            "operational FG0 inference path."
        )
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    live = subparsers.add_parser("live", help="Fetch official current PM2.5 and forecast")
    live.add_argument(
        "--config",
        type=Path,
        default=ROOT / "configs" / "live_pm25_runtime_v1.json",
    )
    live.add_argument(
        "--compact",
        action="store_true",
        help="Emit compact JSON instead of indented JSON",
    )
    return parser.parse_args()


def _error_payload(code: str, message: str) -> dict[str, object]:
    return {
        "schema_version": "live_pm25_runtime_v1",
        "mode": "LIVE",
        "status": "ERROR",
        "source": None,
        "current_observations": [],
        "forecast_result": None,
        "error": {"code": code, "message": message},
    }


def main() -> int:
    args = parse_args()
    try:
        result = run_live_forecast(config_path=args.config, root=ROOT)
        print(result.to_json(indent=None if args.compact else 2))
        return 0
    except (LivePM25SourceError, LivePM25RuntimeError) as error:
        print(
            json.dumps(
                _error_payload(error.code, str(error)),
                ensure_ascii=False,
                sort_keys=True,
                indent=None if args.compact else 2,
            )
        )
        return 2
    except (FileNotFoundError, ValueError) as error:
        print(
            json.dumps(
                _error_payload("CONFIGURATION_ERROR", str(error)),
                ensure_ascii=False,
                sort_keys=True,
                indent=None if args.compact else 2,
            )
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

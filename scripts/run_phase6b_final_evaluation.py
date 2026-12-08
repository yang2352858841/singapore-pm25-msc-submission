"""Run the metadata-only Phase 6B preflight or a separately authorised final action."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.evaluation.final_holdout import (
    DEFAULT_CONFIG,
    build_preflight,
    execute_once,
    recover_publication,
    write_preflight,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / DEFAULT_CONFIG)
    actions = parser.add_mutually_exclusive_group(required=True)
    actions.add_argument("--dry-run", action="store_true")
    actions.add_argument("--execute", action="store_true")
    actions.add_argument("--recover-publication", action="store_true")
    parser.add_argument("--acknowledge")
    parser.add_argument("--acknowledge-recovery")
    parser.add_argument("--preflight-output", type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    config_path = args.config.resolve()
    if args.dry_run:
        result = build_preflight(ROOT, config_path)
        output = write_preflight(ROOT, result, args.preflight_output)
        print(json.dumps({"preflight": str(output), "readiness": result["readiness"]}, indent=2))
        return 0
    if args.execute:
        release = execute_once(ROOT, config_path, args.acknowledge)
        print(json.dumps({"final_release": str(release)}, indent=2))
        return 0
    release = recover_publication(ROOT, config_path, args.acknowledge_recovery)
    print(json.dumps({"recovered_publication": str(release)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

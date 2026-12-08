"""Train the one authorised Phase 7C FG0 operational deployment pack."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.forecasting.deployment_refit import (  # noqa: E402
    DeploymentRefitError,
    train_deployment_refit,
    validate_deployment_config,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate or execute the deployment-only FG0 Phase 7C refit."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    for command in ("validate", "train"):
        child = subparsers.add_parser(command)
        child.add_argument(
            "--config",
            type=Path,
            default=ROOT / "configs" / "phase7c_fg0_deployment_refit_v1.json",
        )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        if args.command == "validate":
            validated = validate_deployment_config(ROOT, args.config)
            print(
                "PHASE 7C CONFIG VALID: "
                f"{validated['config']['deployment_model_identity']} / "
                f"{len(validated['feature_names'])} features"
            )
            return 0
        output = train_deployment_refit(ROOT, args.config)
        print(f"PHASE 7C DEPLOYMENT PACK CREATED: {output}")
        return 0
    except (DeploymentRefitError, FileNotFoundError, KeyError, ValueError) as error:
        print(f"PHASE 7C BLOCKED: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

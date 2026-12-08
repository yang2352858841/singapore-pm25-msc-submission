"""Run one verified fold-06 FG0 strict historical replay."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.forecasting.contracts import ForecastRequest, ForecastResult
from pm25_forecasting.forecasting.runtime import forecast_strict_replay, normalize_issue_time


def parse_args() -> argparse.Namespace:
    """Parse the narrow v0 command-line contract."""
    parser = argparse.ArgumentParser(
        description="Run strict FG0 historical replay inside validation_fold_06."
    )
    parser.add_argument("--issue-time", required=True, help="Exact ISO-8601 SGT hour")
    parser.add_argument("--model", choices=("fg0",), default="fg0")
    parser.add_argument(
        "--model-pack",
        help="Optional path to a pack that must satisfy the verified fold-06 manifest",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="json_stdout",
        help="Write only canonical ForecastResult JSON to stdout",
    )
    parser.add_argument(
        "--output-json",
        type=Path,
        help="Also write canonical ForecastResult JSON to this path",
    )
    return parser.parse_args()


def render_human(result: ForecastResult) -> str:
    """Render a clear terminal view without changing the service contract."""
    observations = {row.region: row for row in result.current_historical_pm25}
    forecasts = {
        (point.region, point.horizon_hours): point for point in result.forecasts
    }
    trends = {row.region: row for row in result.derived_trend}
    lines = [
        "STRICT HISTORICAL REPLAY",
        "HISTORICAL REPLAY - DEVELOPMENT PERIOD",
        "OUT-OF-SAMPLE FOR THE LOADED FOLD MODEL",
        "NOT LIVE",
        "NOT AN OFFICIAL NEA FORECAST",
        "NOT FINAL-HOLDOUT EVIDENCE",
        "",
        f"ISSUE TIME: {result.issue_time.isoformat()}",
        f"MODEL FAMILY: {result.model_family} / {result.provenance.feature_group}",
        f"MODEL PACK: {result.model_pack}",
        f"REPLAY FOLD: {result.replay_fold}",
        f"TRAINING CUTOFF: {result.model_training_cutoff.isoformat()}",
        f"INFORMATION CUTOFF: {result.information_cutoff.isoformat()}",
        "",
        "Region  | Current | +1h   | +3h   | +6h   | Trend   | Status",
        "--------+---------+-------+-------+-------+---------+--------",
    ]
    for region in result.regions:
        observation = observations[region]
        current = "N/A" if observation.pm25_ugm3 is None else f"{observation.pm25_ugm3:.2f}"
        trend = trends[region].direction or "N/A"
        status = (
            "AVAILABLE"
            if observation.status == "AVAILABLE"
            and all(forecasts[(region, horizon)].status == "AVAILABLE" for horizon in (1, 3, 6))
            else "PARTIAL"
        )
        lines.append(
            f"{region.title():<8}| {current:>7} | "
            f"{forecasts[(region, 1)].predicted_pm25_ugm3:>5.2f} | "
            f"{forecasts[(region, 3)].predicted_pm25_ugm3:>5.2f} | "
            f"{forecasts[(region, 6)].predicted_pm25_ugm3:>5.2f} | "
            f"{trend:<7} | {status}"
        )
    lines.extend(
        [
            "",
            "Current = historical official PM2.5 observation at the t-1 information cutoff.",
            "Forecasts = model-generated concentrations from the verified fold-06 FG0 boosters.",
            "Trend = presentation-only +6h direction versus Current; no classifier or alert threshold.",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    """Execute inference and render human or machine output."""
    args = parse_args()
    try:
        issue_time = normalize_issue_time(args.issue_time)
        request = ForecastRequest(
            issue_time=issue_time,
            model_family="XGBOOST",
            model_pack=args.model_pack,
        )
        result = forecast_strict_replay(request, root=ROOT)
        payload = result.to_json(indent=2) + "\n"
        if args.output_json is not None:
            output_path = args.output_json.resolve()
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(payload, encoding="utf-8")
        if args.json_stdout:
            sys.stdout.write(payload)
        else:
            print(render_human(result))
            if args.output_json is not None:
                print(f"JSON OUTPUT: {args.output_json.resolve()}")
    except (FileNotFoundError, ValueError) as error:
        print(f"STRICT REPLAY ERROR: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

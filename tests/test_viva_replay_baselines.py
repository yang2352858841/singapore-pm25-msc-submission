"""Regression against the accepted Viva development-replay outputs."""

from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path

from pm25_forecasting.forecasting import ForecastRequest, forecast_strict_replay
from pm25_forecasting.forecasting.wind_momentum_replay import BASE, CANDIDATE, FG0, run_replay

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures"


def test_strict_replay_matches_all_accepted_viva_predictions():
    issue_time = datetime.fromisoformat("2024-10-15T14:00:00+08:00")
    result = forecast_strict_replay(ForecastRequest(issue_time=issue_time), root=ROOT)
    actual = {(row.region, row.horizon_hours): row.predicted_pm25_ugm3 for row in result.forecasts}
    with (FIXTURES / "viva_strict_replay_baseline.csv").open(newline="", encoding="utf-8") as file:
        expected = {
            (row["region"], int(row["horizon_hours"])): float(row["predicted_pm25_ugm3"])
            for row in csv.DictReader(file)
        }
    assert len(expected) == 15
    assert actual == expected


def test_wind_replay_matches_all_accepted_viva_predictions():
    with (FIXTURES / "viva_wind_replay_baseline.csv").open(newline="", encoding="utf-8") as file:
        expected = {
            (row["issue_time_sgt"], row["region"], int(row["horizon_hours"]), row["model"]): float(
                row["original_ugm3"]
            )
            for row in csv.DictReader(file)
        }
    assert len(expected) == 90
    actual = {}
    for issue_time in sorted({key[0] for key in expected}):
        result = run_replay(ROOT, issue_time)
        for row in result.forecasts.to_dict(orient="records"):
            for model in (FG0, BASE, CANDIDATE):
                actual[issue_time, row["region"], row["horizon_hours"], model] = row[model]
    assert actual == expected

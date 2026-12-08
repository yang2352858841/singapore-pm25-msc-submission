from __future__ import annotations

import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.data.historical_pm25 import REGIONS, SGT
from pm25_forecasting.evaluation.baselines import build_horizon_baseline_frame


class TargetAlignmentTests(unittest.TestCase):
    def test_direct_horizon_target_alignment(self) -> None:
        timestamps = pd.date_range("2026-01-01 00:00", periods=60, freq="h", tz=SGT)
        wide = pd.DataFrame({"timestamp_sgt": timestamps})
        for region in REGIONS:
            wide[region] = range(len(timestamps))
        frame = build_horizon_baseline_frame(wide, horizon_hours=3, rolling_window_hours=24)
        north = frame[frame["region"] == "north"].reset_index(drop=True)
        self.assertEqual(north.loc[10, "target_pm25_ugm3"], 13)
        self.assertEqual(north.loc[30, "prediction_previous_day_same_hour"], 9)
        self.assertEqual(north.loc[10, "target_time_sgt"], timestamps[13])

    def test_previous_day_same_hour_uses_target_time_minus_24_hours(self) -> None:
        """Hand-check the source index and value for every configured horizon."""
        timestamps = pd.date_range("2026-01-01 00:00", periods=80, freq="h", tz=SGT)
        wide = pd.DataFrame({"timestamp_sgt": timestamps})
        for region in REGIONS:
            wide[region] = [1000 + index for index in range(len(timestamps))]

        issue_index = 30
        for horizon in (1, 3, 6):
            frame = build_horizon_baseline_frame(
                wide, horizon_hours=horizon, rolling_window_hours=24
            )
            north = frame[frame["region"] == "north"].reset_index(drop=True)
            expected_source_index = issue_index + horizon - 24
            row = north.loc[issue_index]

            self.assertEqual(row["issue_time_sgt"], timestamps[issue_index])
            self.assertEqual(row["target_time_sgt"], timestamps[issue_index + horizon])
            self.assertEqual(
                row["previous_day_source_time_sgt"], timestamps[expected_source_index]
            )
            self.assertEqual(
                row["previous_day_source_time_sgt"],
                row["target_time_sgt"] - pd.Timedelta(hours=24),
            )
            self.assertEqual(
                row["prediction_previous_day_same_hour"], 1000 + expected_source_index
            )
            self.assertEqual(row["target_pm25_ugm3"], 1000 + issue_index + horizon)


if __name__ == "__main__":
    unittest.main()

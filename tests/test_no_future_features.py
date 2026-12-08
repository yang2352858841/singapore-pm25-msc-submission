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
from pm25_forecasting.evaluation.baselines import (
    assert_no_future_feature_usage,
    build_horizon_baseline_frame,
)


class NoFutureFeatureTests(unittest.TestCase):
    def test_baseline_features_are_available_at_issue_time(self) -> None:
        timestamps = pd.date_range("2026-01-01 00:00", periods=80, freq="h", tz=SGT)
        wide = pd.DataFrame({"timestamp_sgt": timestamps})
        for region in REGIONS:
            wide[region] = range(len(timestamps))
        frame = build_horizon_baseline_frame(wide, horizon_hours=6, rolling_window_hours=24).dropna()
        self.assertTrue((frame["feature_source_time_max_sgt"] <= frame["issue_time_sgt"]).all())
        self.assertTrue((frame["target_time_sgt"] > frame["issue_time_sgt"]).all())
        self.assertTrue((frame["feature_source_time_max_sgt"] < frame["target_time_sgt"]).all())

    def test_injected_future_feature_timestamp_is_rejected(self) -> None:
        timestamps = pd.date_range("2026-01-01 00:00", periods=80, freq="h", tz=SGT)
        wide = pd.DataFrame({"timestamp_sgt": timestamps})
        for region in REGIONS:
            wide[region] = range(len(timestamps))
        frame = build_horizon_baseline_frame(
            wide, horizon_hours=6, rolling_window_hours=24
        ).dropna()
        frame.loc[frame.index[0], "feature_source_time_max_sgt"] = (
            frame.loc[frame.index[0], "issue_time_sgt"] + pd.Timedelta(hours=1)
        )
        with self.assertRaisesRegex(ValueError, "after issue_time"):
            assert_no_future_feature_usage(frame)


if __name__ == "__main__":
    unittest.main()

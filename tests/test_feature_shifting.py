from __future__ import annotations

import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.data.historical_pm25 import (
    REGIONS,
    SGT,
    build_auditable_hourly_pm25_table,
)
from pm25_forecasting.evaluation.baselines import (
    _common_evaluation_rows,
    build_horizon_baseline_frame,
)


class FeatureShiftingTests(unittest.TestCase):
    def test_rolling_median_does_not_use_future_target_values(self) -> None:
        timestamps = pd.date_range(
            "2026-01-01 00:00", periods=50, freq="h", tz=SGT
        )
        base = pd.DataFrame({"timestamp_sgt": timestamps})
        changed_future = pd.DataFrame({"timestamp_sgt": timestamps})
        for region in REGIONS:
            base[region] = 10
            changed_future[region] = 10
        changed_future.loc[25, REGIONS] = 9999

        base_frame = build_horizon_baseline_frame(base, horizon_hours=1, rolling_window_hours=24)
        changed_frame = build_horizon_baseline_frame(changed_future, horizon_hours=1, rolling_window_hours=24)
        base_north = base_frame[base_frame["region"] == "north"].reset_index(drop=True)
        changed_north = changed_frame[changed_frame["region"] == "north"].reset_index(drop=True)

        self.assertEqual(
            base_north.loc[24, "prediction_shifted_rolling_median"],
            changed_north.loc[24, "prediction_shifted_rolling_median"],
        )
        self.assertNotEqual(
            base_north.loc[25, "prediction_persistence"],
            changed_north.loc[25, "prediction_persistence"],
        )

    def test_inserted_gap_stays_missing_and_breaks_rolling_window(self) -> None:
        timestamps = pd.date_range(
            "2026-01-01 00:00", periods=50, freq="h", tz=SGT
        )
        parsed = pd.DataFrame(
            {
                "timestamp_sgt": timestamps.delete(10),
                "timestamp_raw": [item.isoformat() for item in timestamps.delete(10)],
                "timestamp_parse_note": "",
                "source_dataset_id": "test",
                "source_snapshot_id": "test",
                "retrieved_at_sgt": "2026-01-03T00:00:00+08:00",
            }
        )
        for region in REGIONS:
            parsed[region] = 5.0

        wide = build_auditable_hourly_pm25_table(parsed)
        gap_row = wide.loc[wide["timestamp_sgt"] == timestamps[10]].iloc[0]
        self.assertEqual(gap_row["quality_flag"], "missing_source_timestamp")
        self.assertEqual(gap_row["source_record_count"], 0)
        self.assertTrue(gap_row[REGIONS].isna().all())
        self.assertFalse((gap_row[REGIONS] == 0).any())

        frame = build_horizon_baseline_frame(
            wide, horizon_hours=1, rolling_window_hours=24
        )
        north = frame[frame["region"] == "north"].reset_index(drop=True)
        self.assertTrue(pd.isna(north.loc[33, "prediction_shifted_rolling_median"]))
        self.assertEqual(north.loc[34, "prediction_shifted_rolling_median"], 5.0)

    def test_missing_targets_and_features_are_excluded_from_common_metrics_rows(self) -> None:
        timestamps = pd.date_range("2026-01-01 00:00", periods=50, freq="h", tz=SGT)
        wide = pd.DataFrame({"timestamp_sgt": timestamps})
        for region in REGIONS:
            wide[region] = 5.0
        wide.loc[30, REGIONS] = pd.NA

        frame = build_horizon_baseline_frame(
            wide, horizon_hours=1, rolling_window_hours=24
        )
        common = _common_evaluation_rows(frame)
        required = [
            "target_pm25_ugm3",
            "prediction_persistence",
            "prediction_previous_day_same_hour",
            "prediction_shifted_rolling_median",
        ]
        self.assertFalse(common[required].isna().any().any())
        self.assertFalse(
            (
                (common["region"] == "north")
                & (common["target_time_sgt"] == timestamps[30])
            ).any()
        )


if __name__ == "__main__":
    unittest.main()

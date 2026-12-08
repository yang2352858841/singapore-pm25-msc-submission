from __future__ import annotations

import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.data.historical_pm25 import SGT, validate_pm25_wide


class TimeAlignmentTests(unittest.TestCase):
    def test_timestamp_ordering_and_timezone_validation(self) -> None:
        timestamps = pd.date_range("2026-01-01 00:00", periods=4, freq="h", tz=SGT)
        wide = pd.DataFrame(
            {
                "timestamp_sgt": timestamps,
                "north": [1, 2, 3, 4],
                "south": [1, 2, 3, 4],
                "east": [1, 2, 3, 4],
                "west": [1, 2, 3, 4],
                "central": [1, 2, 3, 4],
            }
        )
        report = validate_pm25_wide(
            wide,
            {
                "source_name": "test",
                "dataset_id": "test",
                "official_source_url": "test",
                "licence": "test",
                "unit": "ug/m3",
                "timezone": "Asia/Singapore",
            },
        )
        self.assertEqual(report["status"], "pass")
        self.assertTrue(report["timestamp_validation"]["monotonic_increasing"])
        self.assertEqual(report["timestamp_validation"]["duplicate_timestamp_count"], 0)

    def test_negative_values_remain_blocking_when_missing_values_also_exist(self) -> None:
        timestamps = pd.date_range("2026-01-01 00:00", periods=4, freq="h", tz=SGT)
        wide = pd.DataFrame(
            {
                "timestamp_sgt": timestamps,
                "north": [1, -1, 3, 4],
                "south": [1, None, 3, 4],
                "east": [1, 2, 3, 4],
                "west": [1, 2, 3, 4],
                "central": [1, 2, 3, 4],
            }
        )
        report = validate_pm25_wide(
            wide,
            {
                "source_name": "test",
                "dataset_id": "test",
                "official_source_url": "test",
                "licence": "test",
                "unit": "ug/m3",
                "timezone": "Asia/Singapore",
            },
        )
        self.assertEqual(report["status"], "fail")
        self.assertEqual(report["negative_values_by_region"]["north"], 1)
        self.assertEqual(report["missing_values_by_region"]["south"], 1)


if __name__ == "__main__":
    unittest.main()

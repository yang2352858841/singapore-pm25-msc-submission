from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.data.historical_pm25 import REGIONS, SGT
from pm25_forecasting.features.pm25_features import (
    build_direct_target,
    build_feature_table,
    create_feature_manifest,
    dataframe_sha256,
    feature_columns,
    load_pre_holdout_wide,
    source_time_for_feature,
)


def phase3_config() -> dict:
    return json.loads((ROOT / "configs" / "phase3_xgboost.json").read_text())


def synthetic_wide(periods: int = 300) -> pd.DataFrame:
    timestamps = pd.date_range("2025-01-01", periods=periods, freq="h", tz=SGT)
    frame = pd.DataFrame(
        {
            "timestamp_sgt": timestamps,
            "quality_flag": ["ok"] * periods,
        }
    )
    for offset, region in enumerate(REGIONS):
        frame[region] = [float(index + offset * 1000) for index in range(periods)]
    return frame


class Phase3FeatureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.config = phase3_config()
        cls.wide = synthetic_wide()
        cls.features = build_feature_table(cls.wide, cls.config)

    def test_direct_target_alignment_for_all_horizons(self) -> None:
        for horizon in (1, 3, 6):
            dataset = build_direct_target(self.features, self.wide, horizon)
            self.assertTrue(
                (
                    dataset["target_time_sgt"]
                    == dataset["issue_time_sgt"] + pd.Timedelta(hours=horizon)
                ).all()
            )
            north = dataset[dataset["region"] == "north"].reset_index(drop=True)
            self.assertEqual(north.loc[200, "target_pm25_ugm3"], 200 + horizon)

    def test_own_region_lag_alignment_for_every_configured_lag(self) -> None:
        north = self.features[self.features["region"] == "north"].reset_index(drop=True)
        issue_index = 200
        for lag in self.config["own_region_lags_hours"]:
            self.assertEqual(north.loc[issue_index, f"own_pm25_lag_{lag}h"], issue_index - lag)

    def test_shift_before_roll_has_hand_calculated_value(self) -> None:
        north = self.features[self.features["region"] == "north"].reset_index(drop=True)
        # At issue index 4, shift(1) then rolling(3) uses values at indices 1, 2, 3.
        self.assertEqual(north.loc[4, "own_pm25_roll_3h_mean"], 2.0)
        self.assertEqual(north.loc[4, "own_pm25_roll_3h_median"], 2.0)
        self.assertEqual(north.loc[4, "own_pm25_roll_3h_min"], 1.0)
        self.assertEqual(north.loc[4, "own_pm25_roll_3h_max"], 3.0)

    def test_cross_region_features_use_only_other_regions_and_past_times(self) -> None:
        north = self.features[self.features["region"] == "north"].reset_index(drop=True)
        self.assertTrue(north["cross_north_pm25_lag_1h"].isna().all())
        self.assertEqual(north.loc[200, "cross_south_pm25_lag_1h"], 1199.0)

        manifest = create_feature_manifest(self.config)
        issue_time = pd.Timestamp("2025-02-01T00:00:00+08:00")
        cross_entries = [
            entry
            for entry in manifest["features"]
            if entry["feature_family"] == "cross_region_lag"
        ]
        self.assertTrue(
            all(source_time_for_feature(issue_time, entry) <= issue_time for entry in cross_entries)
        )

    def test_feature_generation_is_deterministic(self) -> None:
        second = build_feature_table(self.wide, self.config)
        names = list(
            dict.fromkeys(
                feature_columns(self.config, "D", "raw")
                + feature_columns(self.config, "D", "cyclical")
            )
        )
        columns = ["issue_time_sgt", "region", *names]
        self.assertEqual(
            dataframe_sha256(self.features, columns),
            dataframe_sha256(second, columns),
        )

    def test_pre_holdout_loader_requests_only_rows_before_boundary(self) -> None:
        wide = synthetic_wide(periods=12).copy()
        wide["timestamp_sgt"] = wide["timestamp_sgt"].dt.strftime("%Y-%m-%dT%H:%M:%S%z")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "wide.csv"
            wide.to_csv(path, index=False)
            manifest = {
                "data_start": "2025-01-01T00:00:00+08:00",
                "final_holdout": {"start": "2025-01-01T08:00:00+08:00"},
            }
            loaded = load_pre_holdout_wide(path, manifest)
            self.assertEqual(len(loaded), 8)
            self.assertEqual(loaded["timestamp_sgt"].max(), pd.Timestamp("2025-01-01T07:00:00+08:00"))


if __name__ == "__main__":
    unittest.main()


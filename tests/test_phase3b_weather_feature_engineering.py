from __future__ import annotations

import hashlib
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.data.weather_asof import (
    latest_eligible_weather_hour,
    resolve_station_observation_asof,
    weather_hour_bounds,
    weather_hour_is_eligible,
)
from pm25_forecasting.data.weather_audit import map_to_nearest_region
from pm25_forecasting.data.weather_gate_review import (
    canonical_station_alias,
    historical_coordinate_for_observation,
)
from pm25_forecasting.features.weather_features import (
    APPROVED_VARIABLES,
    VALUE_FEATURES,
    aggregate_numeric_region_hours,
    aggregate_numeric_station_hours,
    aggregate_wind_direction_station_hours,
    aggregate_wind_region_hours,
    canonical_feature_list_hash,
    classify_actual_coverage,
    clean_weather_value,
    feature_group_columns,
)

CONFIG_PATH = ROOT / "configs/phase3b_weather_feature_engineering.json"


class Phase3BWeatherFeatureEngineeringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))

    def test_new_config_removes_ambiguous_w2_identifier(self) -> None:
        self.assertNotIn('"W2"', CONFIG_PATH.read_text(encoding="utf-8"))
        self.assertEqual(self.config["weather_timing"]["rule_id"], "LATENCY_T_MINUS_2")

    def test_rainfall_group_is_non_executable(self) -> None:
        rain = self.config["feature_groups"]["FG_RAIN_DOC_ONLY"]
        self.assertFalse(rain["executable"])
        self.assertFalse(rain["modelled"])
        self.assertFalse(self.config["scope"]["rainfall_prediction_feature_allowed"])

    def test_fg0_reference_is_exact_source_group_d_cyclical(self) -> None:
        source = json.loads(
            (ROOT / self.config["source_controls"]["phase3_feature_manifest"]).read_text(
                encoding="utf-8"
            )
        )
        features = source["feature_groups"]["D"]["cyclical"]
        self.assertEqual(len(features), 96)
        self.assertEqual(
            canonical_feature_list_hash(features),
            self.config["pm25_reference"]["pm25_reference_feature_manifest_hash"],
        )

    def test_left_labelled_hour_bounds(self) -> None:
        start, end = weather_hour_bounds("2024-01-01T09:37:00+08:00")
        self.assertEqual(start, pd.Timestamp("2024-01-01T09:00:00+08:00"))
        self.assertEqual(end, pd.Timestamp("2024-01-01T10:00:00+08:00"))

    def test_hour_end_cutoff_has_no_one_hour_off_by_one(self) -> None:
        issue = pd.Timestamp("2024-01-01T12:00:00+08:00")
        self.assertTrue(weather_hour_is_eligible(issue, "2024-01-01T09:00:00+08:00"))
        self.assertFalse(weather_hour_is_eligible(issue, "2024-01-01T10:00:00+08:00"))
        self.assertEqual(
            latest_eligible_weather_hour(issue), pd.Timestamp("2024-01-01T09:00:00+08:00")
        )

    def test_native_observation_cutoff(self) -> None:
        candidates = [
            {
                "observation_time": "2024-01-01T10:00:01+08:00",
                "reading_update_timestamp": "2024-01-01T10:10:00+08:00",
                "value": 25,
            }
        ]
        result = resolve_station_observation_asof(candidates, "2024-01-01T12:00:00+08:00")
        self.assertTrue(result.unavailable_as_of_issue_flag)

    def test_update_timestamp_cutoff_rejects_post_issue_revision(self) -> None:
        candidates = [
            {
                "observation_time": "2024-01-01T09:30:00+08:00",
                "reading_update_timestamp": "2024-01-01T09:40:00+08:00",
                "value": 10,
            },
            {
                "observation_time": "2024-01-01T09:30:00+08:00",
                "reading_update_timestamp": "2024-01-01T12:01:00+08:00",
                "value": 99,
            },
        ]
        result = resolve_station_observation_asof(candidates, "2024-01-01T12:00:00+08:00")
        self.assertEqual(result.selected_value, 10)
        self.assertEqual(result.rejected_post_issue_count, 1)

    def test_negative_update_timestamp_fails_closed(self) -> None:
        candidates = [
            {
                "observation_time": "2024-01-01T09:30:00+08:00",
                "reading_update_timestamp": "2024-01-01T09:29:59+08:00",
                "value": 10,
            }
        ]
        result = resolve_station_observation_asof(candidates, "2024-01-01T12:00:00+08:00")
        self.assertTrue(result.unavailable_as_of_issue_flag)
        self.assertEqual(result.invalid_update_count, 1)

    def test_asof_duplicate_resolution_is_permutation_independent(self) -> None:
        candidates = [
            {
                "observation_time": "2024-01-01T09:30:00+08:00",
                "reading_update_timestamp": "2024-01-01T09:40:00+08:00",
                "value": 10,
            },
            {
                "observation_time": "2024-01-01T09:30:00+08:00",
                "reading_update_timestamp": "2024-01-01T09:50:00+08:00",
                "value": 11,
            },
        ]
        forward = resolve_station_observation_asof(candidates, "2024-01-01T12:00:00+08:00")
        reverse = resolve_station_observation_asof(list(reversed(candidates)), "2024-01-01T12:00:00+08:00")
        self.assertEqual(forward, reverse)
        self.assertEqual(forward.selected_value, 11)

    def test_conflict_at_latest_update_returns_missing(self) -> None:
        candidates = [
            {
                "observation_time": "2024-01-01T09:30:00+08:00",
                "reading_update_timestamp": "2024-01-01T09:50:00+08:00",
                "value": 10,
            },
            {
                "observation_time": "2024-01-01T09:30:00+08:00",
                "reading_update_timestamp": "2024-01-01T09:50:00+08:00",
                "value": 11,
            },
        ]
        result = resolve_station_observation_asof(candidates, "2024-01-01T12:00:00+08:00")
        self.assertIsNone(result.selected_value)
        self.assertTrue(result.duplicate_conflict_flag)

    def test_invalid_humidity_is_missing_not_clipped(self) -> None:
        value, invalid, reason = clean_weather_value("relative_humidity", 100.1)
        self.assertTrue(math.isnan(value))
        self.assertTrue(invalid)
        self.assertEqual(reason, "outside_0_100")
        self.assertEqual(clean_weather_value("relative_humidity", 100)[0], 100)

    def test_zero_wind_speed_remains_valid(self) -> None:
        value, invalid, _ = clean_weather_value("wind_speed", 0)
        self.assertEqual(value, 0)
        self.assertFalse(invalid)

    @staticmethod
    def _native(values: list[float], station: str = "S1", region: str = "north") -> pd.DataFrame:
        start = pd.Timestamp("2024-01-01T09:00:00+08:00")
        times = pd.date_range(start, periods=len(values), freq="min")
        return pd.DataFrame(
            {
                "station_id": station,
                "assigned_region": region,
                "observation_time": times,
                "update_time": times + pd.Timedelta(minutes=10),
                "weather_hour_start": start,
                "value": values,
                "invalid_value_flag": False,
                "latitude": 1.4,
                "longitude": 103.8,
                "duplicate_conflict_flag": False,
            }
        )

    def test_minimum_30_native_readings(self) -> None:
        insufficient = aggregate_numeric_station_hours(
            self._native(list(range(29))), pd.DataFrame(), "air_temperature"
        )
        sufficient = aggregate_numeric_station_hours(
            self._native(list(range(30))), pd.DataFrame(), "air_temperature"
        )
        self.assertTrue(math.isnan(insufficient.loc[0, "station_hour_value"]))
        self.assertFalse(math.isnan(sufficient.loc[0, "station_hour_value"]))

    def test_minimum_two_stations_and_missing_stays_nan(self) -> None:
        one = aggregate_numeric_station_hours(
            self._native([25.0] * 30), pd.DataFrame(), "air_temperature"
        )
        region_one = aggregate_numeric_region_hours(one, "air_temperature")
        self.assertTrue(math.isnan(region_one.loc[0, "regional_value"]))
        two_native = pd.concat(
            [self._native([25.0] * 30, "S1"), self._native([27.0] * 30, "S2")]
        )
        two = aggregate_numeric_station_hours(two_native, pd.DataFrame(), "air_temperature")
        region_two = aggregate_numeric_region_hours(two, "air_temperature")
        self.assertEqual(region_two.loc[0, "regional_value"], 26.0)

    def test_calm_pairs_excluded_and_circular_wind_used(self) -> None:
        speeds = self._native([0.0] + [2.0] * 30)
        directions = self._native([180.0] + [359.0] * 15 + [1.0] * 15)
        station = aggregate_wind_direction_station_hours(
            speeds, directions, pd.DataFrame(), pd.DataFrame()
        )
        self.assertEqual(station.loc[0, "native_valid_reading_count"], 30)
        self.assertEqual(station.loc[0, "calm_pair_count"], 1)
        self.assertAlmostEqual(station.loc[0, "station_hour_sin"], 0.0, places=6)
        self.assertGreater(station.loc[0, "station_hour_cos"], 0.99)

    def test_regional_wind_requires_two_stations(self) -> None:
        speeds = pd.concat([self._native([2.0] * 30, "S1"), self._native([3.0] * 30, "S2")])
        directions = pd.concat([self._native([359.0] * 30, "S1"), self._native([1.0] * 30, "S2")])
        station = aggregate_wind_direction_station_hours(
            speeds, directions, pd.DataFrame(), pd.DataFrame()
        )
        region = aggregate_wind_region_hours(station)
        self.assertFalse(region.loc[0, "missing_flag"])
        self.assertGreater(region.loc[0, "regional_resultant_magnitude"], 0.99)

    def test_s113_historical_coordinate_versions(self) -> None:
        versions = [
            {
                "first_timestamp": "2017-01-01T00:00:00+08:00",
                "last_timestamp": "2017-04-25T11:19:59+08:00",
                "latitude": 1.30655,
                "longitude": 103.91074,
            },
            {
                "first_timestamp": "2017-04-25T11:20:00+08:00",
                "last_timestamp": "2024-12-31T23:59:00+08:00",
                "latitude": 1.30648,
                "longitude": 103.91040,
            },
        ]
        old = historical_coordinate_for_observation(
            pd.Timestamp("2017-03-01T00:00:00+08:00"), None, None, versions
        )
        new = historical_coordinate_for_observation(
            pd.Timestamp("2018-03-01T00:00:00+08:00"), None, None, versions
        )
        self.assertNotEqual(old[:2], new[:2])

    def test_station_alias_does_not_change_identity(self) -> None:
        station_id, name, unknown = canonical_station_alias(
            "S06", "Paya Lebar", {"S06": ["S06", "Paya Lebar"]}
        )
        self.assertEqual(station_id, "S06")
        self.assertEqual(name, "Paya Lebar")
        self.assertFalse(unknown)

    def test_mapping_is_deterministic(self) -> None:
        source = json.loads((ROOT / "configs/weather_sources.json").read_text(encoding="utf-8"))
        thresholds = source["feasibility_thresholds"]["mapping_uncertainty"]
        centroids = {
            key: value
            for key, value in source["official_pm25_region_centroids"].items()
            if isinstance(value, dict)
        }
        arguments = (
            1.3764,
            103.8492,
            centroids,
            thresholds["maximum_nearest_centroid_distance_km"],
            thresholds["minimum_first_to_second_centroid_margin_km"],
        )
        first = map_to_nearest_region(*arguments)
        second = map_to_nearest_region(*arguments)
        self.assertEqual(first, second)

    def test_flags_only_group_contains_no_weather_values(self) -> None:
        groups = feature_group_columns(list(APPROVED_VARIABLES))
        all_values = {value for values in VALUE_FEATURES.values() for value in values}
        self.assertTrue(groups["FG_FLAGS_ONLY"])
        self.assertFalse(all_values.intersection(groups["FG_FLAGS_ONLY"]))

    def test_actual_coverage_classification(self) -> None:
        primary = {region: 80.0 for region in ("north", "south", "east", "west", "central")}
        conditional = dict(primary)
        conditional["north"] = 60.0
        rejected = dict(primary)
        rejected["north"] = 59.9
        self.assertTrue(classify_actual_coverage(primary).startswith("ELIGIBLE"))
        self.assertTrue(classify_actual_coverage(conditional).startswith("CONDITIONALLY"))
        self.assertTrue(classify_actual_coverage(rejected).startswith("SENSITIVITY"))

    def test_nested_splits_are_within_outer_training_and_embargoed(self) -> None:
        path = ROOT / "experiments/manifests/phase3b1_nested_split_manifest.json"
        if not path.exists():
            self.skipTest("Generated nested manifest is checked after the feature build")
        manifest = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(manifest["approved_outer_folds"], [f"validation_fold_{i:02d}" for i in range(1, 7)])
        self.assertFalse(manifest["outer_validation_used_for_selection"])
        for row in manifest["splits"]:
            self.assertLessEqual(pd.Timestamp(row["inner_validation_end"]), pd.Timestamp(row["outer_training_end"]))
            self.assertLess(pd.Timestamp(row["inner_maximum_training_target_time"]), pd.Timestamp(row["inner_validation_start"]))
            self.assertLess(pd.Timestamp(row["outer_maximum_training_target_time"]), pd.Timestamp(row["outer_validation_start"]))

    def test_identical_target_row_hashes_across_executable_groups(self) -> None:
        path = ROOT / "experiments/manifests/phase3b1_weather_feature_manifest.json"
        if not path.exists():
            self.skipTest("Generated feature manifest is checked after the feature build")
        manifest = json.loads(path.read_text(encoding="utf-8"))
        hashes = [
            group["row_hash_by_horizon"]
            for group in manifest["feature_groups"].values()
            if group["executable"]
        ]
        self.assertTrue(all(value == hashes[0] for value in hashes[1:]))

    def test_rainfall_decision_is_isolated_from_prediction(self) -> None:
        path = ROOT / "reports/tables/phase3b1_rainfall_evaluation_only_decision.csv"
        if not path.exists():
            self.skipTest("Generated rainfall decision is checked after the feature build")
        row = pd.read_csv(path).iloc[0]
        self.assertFalse(bool(row["prediction_feature_allowed"]))
        self.assertFalse(bool(row["model_selection_use_allowed"]))

    def test_final_holdout_remains_isolated(self) -> None:
        split = json.loads(
            (ROOT / self.config["source_controls"]["phase2_split_manifest"]).read_text(
                encoding="utf-8"
            )
        )
        self.assertFalse(split["final_holdout"]["evaluated_in_phase2"])
        self.assertFalse(self.config["scope"]["final_holdout_access_allowed"])

    def test_raw_weather_archives_are_git_ignored_and_untracked(self) -> None:
        ignored = subprocess.run(
            ["git", "check-ignore", "data/raw/weather"], cwd=ROOT, capture_output=True
        )
        tracked = subprocess.run(
            ["git", "ls-files", "data/raw/weather"], cwd=ROOT, capture_output=True, text=True
        )
        self.assertEqual(ignored.returncode, 0)
        self.assertEqual(tracked.stdout.strip(), "")

    def test_pm25_raw_checksum_unchanged(self) -> None:
        digest = hashlib.sha256()
        with (ROOT / self.config["source_controls"]["raw_pm25_path"]).open("rb") as handle:
            while block := handle.read(8 * 1024 * 1024):
                digest.update(block)
        self.assertEqual(digest.hexdigest(), self.config["source_controls"]["raw_pm25_sha256"])

    def test_canonical_output_hash_is_deterministic(self) -> None:
        frame = pd.DataFrame({"b": [2, 1], "a": ["x", "y"]}).sort_values("b")
        with tempfile.TemporaryDirectory() as directory:
            first = Path(directory) / "first.csv"
            second = Path(directory) / "second.csv"
            frame.to_csv(first, index=False, lineterminator="\n")
            frame.to_csv(second, index=False, lineterminator="\n")
            self.assertEqual(hashlib.sha256(first.read_bytes()).digest(), hashlib.sha256(second.read_bytes()).digest())


if __name__ == "__main__":
    unittest.main()

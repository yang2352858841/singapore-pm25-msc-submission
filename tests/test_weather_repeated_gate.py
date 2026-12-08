from __future__ import annotations

import itertools
import json
import math
import subprocess
import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.data.weather_gate_review import (
    assert_mapping_reason_completeness,
    canonical_station_alias,
    circular_wind_direction,
    classify_update_delay,
    common_six_fold_definition,
    coverage_thresholds,
    historical_coordinate_for_observation,
    hourly_label,
    humidity_cleaning_rule,
    mapping_reason_codes,
    rainfall_station_hour,
    regional_median,
    resolve_conflicting_duplicates,
    weather_record_available_for_w2,
)
from pm25_forecasting.data.weather_ingestion import load_json, verify_pm25_controls


class WeatherRepeatedGateTests(unittest.TestCase):
    def test_variable_specific_coverage_calculation(self) -> None:
        summary = coverage_thresholds([0, 1, 2, 3])
        self.assertEqual(summary["region_hours"], 4)
        self.assertEqual(summary["at_least_1_percentage"], 75.0)
        self.assertEqual(summary["at_least_2_percentage"], 50.0)
        self.assertEqual(summary["at_least_3_percentage"], 25.0)

    def test_invalid_humidity_is_missing_and_never_clipped(self) -> None:
        self.assertEqual(humidity_cleaning_rule(50), (50.0, False, "valid_0_to_100_inclusive"))
        for value, reason in ((-0.1, "below_zero"), (100.1, "above_100")):
            cleaned, invalid, actual_reason = humidity_cleaning_rule(value)
            self.assertTrue(math.isnan(cleaned))
            self.assertTrue(invalid)
            self.assertEqual(actual_reason, reason)
        self.assertEqual(humidity_cleaning_rule(float("inf"))[2], "non_finite")

    def test_conflicting_duplicate_resolution_is_order_independent(self) -> None:
        candidates = [
            {
                "observation_timestamp": "2020-01-01T00:00:00+08:00",
                "reading_update_timestamp": "2020-01-01T00:05:00+08:00",
                "value": 20,
            },
            {
                "observation_timestamp": "2020-01-01T00:00:00+08:00",
                "reading_update_timestamp": "2020-01-01T00:06:00+08:00",
                "value": 21,
            },
        ]
        outcomes = {
            resolve_conflicting_duplicates(list(order))
            for order in itertools.permutations(candidates)
        }
        self.assertEqual(len(outcomes), 1)
        result = outcomes.pop()
        self.assertEqual(result.status, "resolved_latest_usable_update")
        self.assertEqual(result.selected_value, 21)

    def test_negative_update_delay_classification(self) -> None:
        classification, delay = classify_update_delay(
            "2020-01-01T00:00:00+08:00", "2019-12-31T23:59:00+08:00"
        )
        self.assertEqual(classification, "negative_recorded_delay")
        self.assertEqual(delay, -1.0)
        self.assertEqual(
            classify_update_delay("2020-01-01T00:00:00+08:00", None)[0],
            "missing_update_timestamp",
        )

    def test_station_alias_handling_keeps_station_id_identity(self) -> None:
        result = canonical_station_alias("S06", "Paya Lebar", {"S06": ["S06", "Paya Lebar"]})
        self.assertEqual(result, ("S06", "Paya Lebar", False))
        self.assertTrue(canonical_station_alias("S06", "Unknown", {"S06": ["S06"]})[2])

    def test_historical_coordinate_does_not_automatically_use_latest(self) -> None:
        versions = [
            {
                "first_timestamp": "2020-01-01T00:00:00+08:00",
                "last_timestamp": "2020-12-31T23:59:00+08:00",
                "latitude": 1.30,
                "longitude": 103.80,
            },
            {
                "first_timestamp": "2021-01-01T00:00:00+08:00",
                "last_timestamp": "2021-12-31T23:59:00+08:00",
                "latitude": 1.40,
                "longitude": 103.90,
            },
        ]
        result = historical_coordinate_for_observation(
            pd.Timestamp("2020-06-01T00:00:00+08:00"), None, None, versions
        )
        self.assertEqual(result, (1.30, 103.80, "historical_effective_version"))

    def test_mapping_reason_completeness_and_determinism(self) -> None:
        row = {
            "station_id": "S1",
            "manual_review": True,
            "boundary_uncertainty": True,
            "exact_manual_review_reason": "multiple_coordinate_versions",
            "distance_to_region_reference_km": 1.0,
        }
        first = mapping_reason_codes(row)
        second = mapping_reason_codes(row)
        self.assertEqual(first, second)
        self.assertEqual(first, ("boundary_margin_small", "coordinate_version_changed"))
        assert_mapping_reason_completeness([row])

    def test_hourly_boundary_rule_is_left_labelled_floor(self) -> None:
        self.assertEqual(
            hourly_label(pd.Timestamp("2024-01-01T12:59:59+08:00")),
            pd.Timestamp("2024-01-01T12:00:00+08:00"),
        )

    def test_missing_rainfall_is_not_zero(self) -> None:
        self.assertEqual(rainfall_station_hour([0.0] * 12), 0.0)
        self.assertTrue(math.isnan(rainfall_station_hour([0.0] * 11 + [None])))

    def test_circular_wind_direction_and_minimum_pairs(self) -> None:
        result = circular_wind_direction([359, 1], [5, 5], minimum_valid_pairs=2)
        self.assertLess(min(result["direction_degrees"], 360 - result["direction_degrees"]), 2)
        self.assertTrue(circular_wind_direction([90], [5], minimum_valid_pairs=2)["missing"])

    def test_minimum_regional_station_count(self) -> None:
        self.assertTrue(math.isnan(regional_median([1.0], minimum_station_count=2)))
        self.assertEqual(regional_median([1.0, 3.0], minimum_station_count=2), 2.0)

    def test_w2_and_update_time_cutoffs_fail_closed(self) -> None:
        issue = pd.Timestamp("2024-01-01T12:00:00+08:00")
        observation = pd.Timestamp("2024-01-01T10:00:00+08:00")
        self.assertTrue(
            weather_record_available_for_w2(
                issue, observation, pd.Timestamp("2024-01-01T11:00:00+08:00")
            )
        )
        self.assertFalse(
            weather_record_available_for_w2(
                issue,
                pd.Timestamp("2024-01-01T10:01:00+08:00"),
                pd.Timestamp("2024-01-01T11:00:00+08:00"),
            )
        )
        self.assertFalse(weather_record_available_for_w2(issue, observation, None))
        self.assertFalse(
            weather_record_available_for_w2(
                issue, observation, pd.Timestamp("2024-01-01T09:59:00+08:00")
            )
        )

    def test_common_six_fold_definition(self) -> None:
        manifest = load_json(
            ROOT / "experiments" / "manifests" / "phase2_chronological_splits.json"
        )
        folds = common_six_fold_definition(manifest)
        self.assertEqual([fold["split_id"] for fold in folds], [f"validation_fold_{i:02d}" for i in range(1, 7)])
        self.assertTrue(all(pd.Timestamp(fold["test_end"]).year <= 2024 for fold in folds))

    def test_no_raw_weather_data_is_tracked_by_git(self) -> None:
        output = subprocess.run(
            ["git", "ls-files", "data/raw/weather"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
        self.assertEqual(output, "")

    def test_sealed_holdout_and_unchanged_pm25_checksum(self) -> None:
        source_config = load_json(ROOT / "configs" / "weather_sources.json")
        self.assertEqual(
            verify_pm25_controls(ROOT, source_config),
            source_config["pm25_controls"]["immutable_raw_sha256"],
        )
        split = json.loads(
            (ROOT / "experiments" / "manifests" / "phase2_chronological_splits.json").read_text()
        )
        self.assertFalse(split["final_holdout"]["evaluated_in_phase2"])

    def test_generated_gate_outputs_reconcile_and_preserve_scope(self) -> None:
        manifest = load_json(
            ROOT / "experiments" / "manifests" / "weather_repeated_gate_manifest.json"
        )
        self.assertEqual(
            manifest["overall_verdict"],
            "CONDITIONAL GO FOR SELECTED WEATHER FEATURES",
        )
        self.assertEqual(manifest["archive_integrity"]["files"], 40)
        self.assertEqual(manifest["archive_integrity"]["records"], 274_052_576)
        self.assertTrue(
            manifest["archive_integrity"][
                "independent_sha256_and_record_count_recomputed"
            ]
        )
        self.assertEqual(manifest["qc_reconciliation"]["invalid_humidity_records"], 70_380)
        self.assertEqual(
            manifest["qc_reconciliation"]["conflicting_duplicate_extra_rows"], 186
        )
        self.assertEqual(
            manifest["qc_reconciliation"]["negative_update_delay_records"], 4_082
        )
        for key in (
            "weather_models_run",
            "final_weather_features_generated",
            "final_pm25_holdout_evaluated",
            "final_pm25_holdout_values_requested",
            "shap_run",
            "streamlit_built",
            "raw_weather_tracked_by_git",
        ):
            self.assertFalse(manifest[key])

    def test_generated_variable_decisions_and_experiment_authorisation(self) -> None:
        decisions = pd.read_csv(
            ROOT / "reports" / "tables" / "weather_variable_final_gate_decisions.csv"
        ).set_index("variable")
        self.assertEqual(decisions.loc["rainfall", "decision"], "REJECTED")
        for variable in (
            "air_temperature",
            "relative_humidity",
            "wind_speed",
            "wind_direction",
        ):
            self.assertEqual(
                decisions.loc[variable, "decision"],
                "CONDITIONALLY APPROVED FOR FEATURE ENGINEERING",
            )

        design = pd.read_csv(
            ROOT / "reports" / "tables" / "weather_phase3b_experiment_design.csv"
        )
        self.assertEqual(len(design), 30)
        self.assertEqual(design["fold"].nunique(), 6)
        self.assertEqual(
            set(design.loc[design["feature_group_id"] == "W2", "gate_execution_status"]),
            {"NOT_AUTHORISED_RAINFALL_REJECTED"},
        )
        all_approved = " ".join(
            design.loc[design["feature_group_id"] == "W4", "features"].unique()
        )
        self.assertIn("rainfall excluded", all_approved)

    def test_generated_duplicate_and_mapping_evidence_is_complete(self) -> None:
        duplicates = pd.read_csv(
            ROOT / "reports" / "tables" / "weather_duplicate_resolution.csv"
        )
        self.assertEqual(len(duplicates), 171)
        self.assertEqual(int((duplicates["candidate_count"] - 1).sum()), 186)
        self.assertFalse(duplicates["physical_row_order_used"].all())

        mapping = pd.read_csv(
            ROOT / "reports" / "tables" / "weather_mapping_reason_codes.csv"
        )
        reviewed = mapping[mapping["manual_review"]]
        self.assertFalse(reviewed.empty)
        self.assertTrue(reviewed["reason_codes"].fillna("").str.len().gt(0).all())


if __name__ == "__main__":
    unittest.main()

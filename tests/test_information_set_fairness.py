from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.data.historical_pm25 import REGIONS, SGT
from pm25_forecasting.evaluation.information_set import (
    SCENARIO_A,
    SCENARIO_B,
    assert_feature_manifest_cutoff,
    assert_information_cutoff,
    assert_metric_scenario_integrity,
    assert_single_scenario,
    build_scenario_baseline_frame,
    evaluate_scenario_baselines,
)
from pm25_forecasting.features.pm25_features import (
    build_feature_table,
    create_feature_manifest,
    feature_columns,
    source_time_for_feature,
)


def synthetic_wide(periods: int = 300) -> pd.DataFrame:
    timestamps = pd.date_range("2025-01-01", periods=periods, freq="h", tz=SGT)
    frame = pd.DataFrame({"timestamp_sgt": timestamps, "quality_flag": "ok"})
    for offset, region in enumerate(REGIONS):
        frame[region] = [float(index + offset * 1000) for index in range(periods)]
    return frame


class InformationSetFairnessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.config = json.loads((ROOT / "configs" / "phase3_xgboost.json").read_text())
        cls.wide = synthetic_wide()

    def test_scenario_a_current_value_source_equals_issue_time(self) -> None:
        features = build_feature_table(
            self.wide, self.config, include_current_own=True
        )
        north = features[features["region"] == "north"].reset_index(drop=True)
        self.assertEqual(north.loc[200, "own_pm25_current"], 200.0)
        entry = next(
            item
            for item in create_feature_manifest(
                self.config, include_current_own=True
            )["features"]
            if item["feature_name"] == "own_pm25_current"
        )
        issue = pd.Timestamp("2025-01-10T00:00:00+08:00")
        self.assertEqual(source_time_for_feature(issue, entry), issue)

    def test_scenario_a_current_value_is_in_every_feature_group(self) -> None:
        for group in self.config["feature_groups"]:
            names = feature_columns(
                self.config, group, "cyclical", include_current_own=True
            )
            self.assertIn("own_pm25_current", names)
        self.assertFalse(
            any(
                name.endswith("lag_0h") and name.startswith("cross_")
                for name in feature_columns(
                    self.config, "D", "cyclical", include_current_own=True
                )
            )
        )

    def test_scenario_a_persistence_source_equals_issue_time(self) -> None:
        frame = build_scenario_baseline_frame(self.wide, 6, 24, SCENARIO_A)
        self.assertTrue(
            (frame["persistence_source_time_sgt"] == frame["issue_time_sgt"]).all()
        )

    def test_scenario_b_latest_observation_is_one_hour_old(self) -> None:
        frame = build_scenario_baseline_frame(self.wide, 6, 24, SCENARIO_B)
        expected = frame["issue_time_sgt"] - pd.Timedelta(hours=1)
        self.assertTrue(
            (frame["latest_available_observation_time_sgt"] == expected).all()
        )

    def test_scenario_b_persistence_source_is_one_hour_old(self) -> None:
        frame = build_scenario_baseline_frame(self.wide, 3, 24, SCENARIO_B)
        expected = frame["issue_time_sgt"] - pd.Timedelta(hours=1)
        self.assertTrue((frame["persistence_source_time_sgt"] == expected).all())

    def test_observation_newer_than_cutoff_is_rejected(self) -> None:
        frame = build_scenario_baseline_frame(self.wide, 1, 24, SCENARIO_B)
        frame.loc[0, "feature_source_time_max_sgt"] = frame.loc[0, "issue_time_sgt"]
        with self.assertRaisesRegex(ValueError, "newer than"):
            assert_information_cutoff(frame)

    def test_target_time_must_equal_issue_time_plus_horizon(self) -> None:
        frame = build_scenario_baseline_frame(self.wide, 3, 24, SCENARIO_A)
        frame.loc[0, "target_time_sgt"] += pd.Timedelta(hours=1)
        with self.assertRaisesRegex(ValueError, "plus horizon"):
            assert_information_cutoff(frame)

    def test_all_scenario_feature_observation_times_respect_cutoffs(self) -> None:
        manifest_a = create_feature_manifest(self.config, include_current_own=True)
        manifest_b = create_feature_manifest(self.config, include_current_own=False)
        audit_a = assert_feature_manifest_cutoff(manifest_a, SCENARIO_A)
        audit_b = assert_feature_manifest_cutoff(manifest_b, SCENARIO_B)
        self.assertEqual(audit_a["latest_observation_feature_offset_hours"], 0)
        self.assertEqual(audit_b["latest_observation_feature_offset_hours"], -1)
        self.assertEqual(audit_a["violation_count"], 0)
        self.assertEqual(audit_b["violation_count"], 0)

    def test_scenario_b_rejects_a_current_observation_feature(self) -> None:
        invalid = create_feature_manifest(self.config, include_current_own=False)
        current = next(
            item
            for item in create_feature_manifest(
                self.config, include_current_own=True
            )["features"]
            if item["feature_family"] == "own_region_current"
        )
        invalid["features"].append(copy.deepcopy(current))
        with self.assertRaisesRegex(ValueError, "information cutoff"):
            assert_feature_manifest_cutoff(invalid, SCENARIO_B)

    def test_metric_inputs_cannot_mix_scenario_labels(self) -> None:
        frame = pd.DataFrame({"scenario": [SCENARIO_A, SCENARIO_B]})
        with self.assertRaisesRegex(ValueError, "mixes scenario labels"):
            assert_single_scenario(frame)

    def test_metric_skill_cannot_use_persistence_from_another_scenario(self) -> None:
        rows = []
        for scenario, persistence_mae in ((SCENARIO_A, 2.0), (SCENARIO_B, 4.0)):
            rows.extend(
                [
                    {
                        "scenario": scenario,
                        "model": "persistence",
                        "horizon_hours": 1,
                        "region": "north",
                        "fold": "validation_fold_01",
                        "mae": persistence_mae,
                        "mae_skill_vs_persistence": 0.0,
                    },
                    {
                        "scenario": scenario,
                        "model": "xgboost",
                        "horizon_hours": 1,
                        "region": "north",
                        "fold": "validation_fold_01",
                        "mae": 1.0,
                        "mae_skill_vs_persistence": 1 - 1 / persistence_mae,
                    },
                ]
            )
        valid = pd.DataFrame(rows)
        assert_metric_scenario_integrity(valid)
        invalid = valid.copy()
        invalid.loc[
            (invalid["scenario"] == SCENARIO_A) & (invalid["model"] == "xgboost"),
            "mae_skill_vs_persistence",
        ] = 0.75
        with self.assertRaisesRegex(ValueError, "same scenario"):
            assert_metric_scenario_integrity(invalid)

    def test_scenario_metric_inputs_remain_outside_holdout(self) -> None:
        manifest = {
            "split_version": "phase2_chronological_v2_horizon_purged",
            "validation_folds": [
                {
                    "split_id": "validation_fold_01",
                    "test_start": "2025-01-08T00:00:00+08:00",
                    "test_end": "2025-01-09T00:00:00+08:00",
                }
            ],
            "final_holdout": {"start": "2025-01-10T00:00:00+08:00"},
        }
        predictions, _ = evaluate_scenario_baselines(
            self.wide, manifest, [1, 3, 6], 24, SCENARIO_B
        )
        holdout = pd.Timestamp(manifest["final_holdout"]["start"])
        self.assertTrue((predictions["issue_time_sgt"] < holdout).all())
        self.assertTrue((predictions["target_time_sgt"] < holdout).all())

    def test_scenario_outputs_are_deterministic(self) -> None:
        manifest = {
            "split_version": "phase2_chronological_v2_horizon_purged",
            "validation_folds": [
                {
                    "split_id": "validation_fold_01",
                    "test_start": "2025-01-08T00:00:00+08:00",
                    "test_end": "2025-01-09T00:00:00+08:00",
                }
            ],
            "final_holdout": {"start": "2025-01-10T00:00:00+08:00"},
        }
        first = evaluate_scenario_baselines(
            self.wide, manifest, [1, 3, 6], 24, SCENARIO_A
        )
        second = evaluate_scenario_baselines(
            self.wide, manifest, [1, 3, 6], 24, SCENARIO_A
        )
        self.assertEqual(first[0].to_csv(index=False), second[0].to_csv(index=False))
        self.assertEqual(first[1].to_csv(index=False), second[1].to_csv(index=False))

    def test_all_real_fold_horizon_embargoes_and_six_hour_purge_are_active(self) -> None:
        manifest = json.loads(
            (ROOT / "experiments" / "manifests" / "phase2_chronological_splits.json").read_text()
        )
        checks = 0
        for fold in manifest["validation_folds"]:
            for horizon in (1, 3, 6):
                self.assertLess(
                    pd.Timestamp(fold["train_end"]) + pd.Timedelta(hours=horizon),
                    pd.Timestamp(fold["test_start"]),
                )
                checks += 1
        self.assertEqual(checks, 24)
        self.assertEqual(
            manifest["purge_policy"]["training_to_validation_embargo_issue_rows"], 6
        )
        self.assertEqual(
            manifest["purge_policy"]["validation_to_holdout_embargo_issue_rows"], 6
        )

    def test_generated_fold_table_uses_scenario_matched_persistence(self) -> None:
        path = ROOT / "reports" / "tables" / "phase3_information_set_fold_metrics.csv"
        self.assertTrue(path.exists())
        metrics = pd.read_csv(path)
        self.assertEqual(set(metrics["scenario"]), {SCENARIO_A, SCENARIO_B})
        assert_metric_scenario_integrity(metrics)

    def test_generated_manifest_keeps_every_holdout_role_at_zero(self) -> None:
        path = (
            ROOT
            / "experiments"
            / "manifests"
            / "phase3_information_set_manifest.json"
        )
        self.assertTrue(path.exists())
        manifest = json.loads(path.read_text(encoding="utf-8"))
        self.assertFalse(manifest["final_holdout_evaluated"])
        self.assertFalse(manifest["final_holdout_values_requested_by_loader"])
        for scenario in ("scenario_a", "scenario_b"):
            counts = manifest[scenario]["holdout_audit"]["counts"]
            self.assertTrue(all(value == 0 for value in counts.values()))


if __name__ == "__main__":
    unittest.main()

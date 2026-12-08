"""Focused controls for the frozen Phase 3.3B-2 model comparison."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.config import load_json_config
from pm25_forecasting.evaluation.phase3b2_weather_comparison import (
    EXECUTABLE_GROUPS,
    CheckpointKey,
    CheckpointStore,
    candidate_variables,
    deterministic_select,
    feature_groups_from_frozen_spec,
    fit_or_resume,
    horizon_dataset,
    nested_split_lookup,
    split_training_validation,
    stable_frame_hash,
    validate_frozen_controls,
)


class Phase3B2FrozenControlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.config = load_json_config(
            ROOT / "configs" / "phase3b2_weather_model_comparison.json"
        )
        cls.preflight = validate_frozen_controls(ROOT, cls.config)
        cls.groups = feature_groups_from_frozen_spec(
            ROOT, cls.config, cls.preflight["fg0_feature_names"]
        )
        cls.nested = load_json_config(
            ROOT / cls.config["frozen_controls"]["nested_split_manifest"]
        )

    def test_frozen_fg0_hash_and_count(self) -> None:
        self.assertTrue(self.preflight["fg0_ordered_feature_hash_pass"])
        self.assertEqual(len(self.groups["FG0_PM25"]), 96)

    def test_source_manifest_and_pm25_checksum_unchanged(self) -> None:
        self.assertTrue(self.preflight["phase3_feature_manifest_sha256_pass"])
        self.assertTrue(self.preflight["raw_pm25_sha256_pass"])

    def test_required_feature_groups_exist(self) -> None:
        self.assertEqual(set(EXECUTABLE_GROUPS), set(self.groups))
        self.assertIn("FG_TEMP_HUMIDITY", self.groups)
        self.assertIn("FG_WIND", self.groups)
        self.assertIn("FG_ALL_APPROVED_WEATHER", self.groups)

    def test_flags_only_has_no_pm25_or_weather_values(self) -> None:
        flags = self.groups["FG_FLAGS_ONLY"]
        self.assertTrue(flags)
        self.assertTrue(all("pm25" not in name for name in flags))
        forbidden = ("latest_completed_hour", "_deg_c", "_pct", "_knots", "_sin", "_cos")
        self.assertFalse(any(token in name for name in flags for token in forbidden))

    def test_rain_group_is_non_executable_and_rain_absent(self) -> None:
        self.assertFalse(self.config["feature_groups"]["FG_RAIN_DOC_ONLY"]["executable"])
        self.assertNotIn("FG_RAIN_DOC_ONLY", EXECUTABLE_GROUPS)
        self.assertFalse(any("rain" in name.lower() for names in self.groups.values() for name in names))

    def test_only_six_outer_folds(self) -> None:
        self.assertEqual(len(self.nested["approved_outer_folds"]), 6)
        self.assertEqual(self.nested["approved_outer_folds"], self.config["scope"]["approved_outer_folds"])

    def test_nested_window_and_embargo_are_frozen(self) -> None:
        self.assertEqual(self.nested["inner_validation_days"], 90)
        self.assertEqual(self.nested["minimum_inner_training_days"], 730)
        self.assertEqual(self.nested["shared_embargo_hours"], 6)
        self.assertTrue(all(row["inner_embargo_pass"] for row in self.nested["splits"]))
        self.assertTrue(all(row["outer_embargo_pass"] for row in self.nested["splits"]))

    def test_outer_validation_never_selects_parameters(self) -> None:
        self.assertFalse(self.nested["outer_validation_used_for_selection"])
        self.assertTrue(
            all(not row["outer_validation_used_for_parameter_selection"] for row in self.nested["splits"])
        )

    def test_only_three_frozen_parameter_configurations(self) -> None:
        model = load_json_config(ROOT / self.config["model"]["parameter_config"])
        self.assertEqual(
            [row["parameter_set_id"] for row in model["parameter_sets"]],
            self.config["model"]["parameter_set_ids"],
        )

    def test_deterministic_tie_breaking(self) -> None:
        rows = [
            {"parameter_set_id": name, "macro_mae": 1.0, "macro_rmse": 2.0}
            for name in self.config["model"]["parameter_set_ids"]
        ]
        selected = deterministic_select(rows, self.config["model"]["parameter_set_ids"])
        self.assertEqual(selected["parameter_set_id"], "xgb_p01_balanced")

    def test_holdout_and_future_weather_boundaries(self) -> None:
        self.assertTrue(self.preflight["holdout_sealed_pass"])
        self.assertFalse(self.config["scope"]["weather_2025_2026_acquisition_allowed"])

    def test_raw_weather_paths_are_git_ignored(self) -> None:
        for path in (
            "data/raw/weather/probe.csv",
            "data/interim/weather/probe.csv",
            "data/processed/weather/probe.csv",
        ):
            result = subprocess.run(
                ["git", "check-ignore", "-q", path], cwd=ROOT, check=False
            )
            self.assertEqual(result.returncode, 0, path)

    def test_mapping_sensitivity_candidate_variables_are_fixed(self) -> None:
        self.assertEqual(candidate_variables("FG_TEMP_HUMIDITY"), ("air_temperature", "relative_humidity"))
        self.assertEqual(candidate_variables("FG_WIND"), ("wind_speed", "wind_direction"))


class Phase3B2SyntheticModelTests(unittest.TestCase):
    def setUp(self) -> None:
        self.config = load_json_config(
            ROOT / "configs" / "phase3b2_weather_model_comparison.json"
        )
        times = pd.date_range("2020-01-01", periods=30, freq="h", tz="Asia/Singapore")
        self.dataset = pd.DataFrame(
            {
                "issue_time_sgt": times,
                "target_time_sgt": times + pd.Timedelta(hours=1),
                "region": ["north", "south", "east", "west", "central", "north"] * 5,
                "horizon_hours": 1,
                "target_pm25_ugm3": np.linspace(5.0, 15.0, len(times)),
                "feature_a": np.linspace(1.0, 4.0, len(times)),
                "feature_b": np.where(np.arange(len(times)) % 4 == 0, np.nan, 2.0),
            }
        )
        self.split = {
            "inner_training_start": times[0].isoformat(),
            "inner_training_end": times[12].isoformat(),
            "inner_validation_start": times[14].isoformat(),
            "inner_validation_end": times[19].isoformat(),
            "outer_training_start": times[0].isoformat(),
            "outer_training_end": times[18].isoformat(),
            "outer_validation_start": times[20].isoformat(),
            "outer_validation_end": times[-1].isoformat(),
        }

    def test_inner_and_outer_slicing_excludes_validation_from_training(self) -> None:
        for stage in ("inner", "outer"):
            training, validation = split_training_validation(self.dataset, self.split, stage)
            self.assertLess(training["target_time_sgt"].max(), validation["issue_time_sgt"].min())
            self.assertTrue(set(training.index).isdisjoint(validation.index))

    def test_weather_nan_does_not_drop_rows(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            store = CheckpointStore(Path(directory) / "checkpoints.sqlite", "test_v1")
            parameter = {
                "parameter_set_id": "test",
                "n_estimators": 5,
                "max_depth": 2,
                "learning_rate": 0.1,
                "subsample": 1.0,
                "colsample_bytree": 1.0,
                "min_child_weight": 1,
                "reg_alpha": 0.0,
                "reg_lambda": 1.0,
            }
            result = fit_or_resume(
                store,
                CheckpointKey("run1", "outer", "TEST", 1, "fold", "test"),
                self.dataset,
                ["feature_a", "feature_b"],
                self.split,
                parameter,
                self.config,
                stable_frame_hash(self.dataset, ["issue_time_sgt", "region", "feature_a", "feature_b"]),
            )
            self.assertEqual(result["metadata"]["validation_rows"], 10)
            self.assertEqual(len(result["predictions"]), 10)
            store.close()

    def test_checkpoint_resume_validates_and_does_not_repeat(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            store = CheckpointStore(Path(directory) / "checkpoints.sqlite", "test_v1")
            key = CheckpointKey("run", "inner", "TEST", 1, "fold", "p01")
            predictions = self.dataset.iloc[:5][
                ["issue_time_sgt", "target_time_sgt", "region", "target_pm25_ugm3"]
            ].copy()
            predictions["prediction"] = predictions["target_pm25_ugm3"]
            store.save(key, "input", predictions, [], {"completion_status": "complete"})
            restored = store.load(key, "input")
            self.assertIsNotNone(restored)
            self.assertTrue(restored["checkpoint_reused"])
            with self.assertRaises(ValueError):
                store.load(key, "changed-input")
            store.close()

    def test_horizon_join_retains_target_rows(self) -> None:
        reference = self.dataset[["issue_time_sgt", "region", "feature_a"]].copy()
        modelling = self.dataset.drop(columns=["feature_a", "feature_b"])
        joined = horizon_dataset(reference, modelling, 1)
        self.assertEqual(len(joined), len(modelling))
        self.assertTrue(joined["target_pm25_ugm3"].equals(modelling["target_pm25_ugm3"]))

    def test_nested_lookup_has_exact_fold_horizon_pairs(self) -> None:
        nested = json.loads(
            (ROOT / self.config["frozen_controls"]["nested_split_manifest"]).read_text(
                encoding="utf-8"
            )
        )
        lookup = nested_split_lookup(nested)
        self.assertEqual(len(lookup), 18)


if __name__ == "__main__":
    unittest.main()

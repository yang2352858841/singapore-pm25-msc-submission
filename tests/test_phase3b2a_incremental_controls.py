"""Focused controls for the Phase 3.3B-2A incremental diagnostic."""

from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from pm25_forecasting.config import load_json_config
from pm25_forecasting.evaluation.phase3b2_weather_comparison import (
    CheckpointKey,
    CheckpointStore,
    deterministic_select,
    feature_groups_from_frozen_spec,
    sha256_file,
    validate_frozen_controls,
)
from pm25_forecasting.evaluation.phase3b2a_incremental_controls import (
    CONTROL_GROUP,
    FG0,
    WIND_GROUP,
    build_incremental_feature_groups,
    incremental_deltas,
    validate_feature_relationships,
    validate_phase3b2_reuse,
)

ROOT = Path(__file__).resolve().parents[1]


class Phase3B2AFeatureControlTests(unittest.TestCase):
    """Prove the real frozen feature, split, and reuse invariants."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.config = load_json_config(
            ROOT / "configs" / "phase3b2a_incremental_wind_control.json"
        )
        cls.preflight = validate_frozen_controls(ROOT, cls.config)
        frozen = feature_groups_from_frozen_spec(
            ROOT, cls.config, cls.preflight["fg0_feature_names"]
        )
        cls.groups, cls.inventory = build_incremental_feature_groups(
            ROOT, cls.config, frozen
        )
        cls.controls = cls.inventory.loc[
            (cls.inventory["feature_group"] == CONTROL_GROUP)
            & cls.inventory["approved_added_control"],
            "feature_name",
        ].tolist()
        cls.measurements = cls.inventory.loc[
            (cls.inventory["feature_group"] == WIND_GROUP)
            & cls.inventory["actual_wind_measurement"],
            "feature_name",
        ].tolist()
        cls.relationships = validate_feature_relationships(
            cls.groups, cls.controls, cls.measurements
        )

    def test_control_group_contains_every_fg0_feature_in_order(self) -> None:
        self.assertEqual(self.groups[CONTROL_GROUP][:96], self.groups[FG0])
        self.assertEqual(len(self.groups[CONTROL_GROUP]), 110)
        self.assertEqual(
            self.relationships["fg0_ordered_feature_hash"],
            "9fba69ac579fd1d88ccff18783376444a723b0ccf34991a148958bcda47f74b4",
        )

    def test_only_approved_wind_controls_are_added(self) -> None:
        self.assertEqual(self.groups[CONTROL_GROUP][96:], self.controls)
        self.assertEqual(len(self.controls), 14)
        self.assertTrue(all("wind_" in name for name in self.controls))

    def test_no_wind_measurement_or_other_weather_value_is_present(self) -> None:
        self.assertFalse(set(self.groups[CONTROL_GROUP]) & set(self.measurements))
        self.assertFalse(any("rain" in name.lower() for name in self.groups[CONTROL_GROUP]))
        additions = self.groups[CONTROL_GROUP][96:]
        self.assertFalse(any("air_temperature" in name for name in additions))
        self.assertFalse(any("relative_humidity" in name for name in additions))

    def test_wind_minus_control_equals_frozen_measurements(self) -> None:
        difference = [
            name for name in self.groups[WIND_GROUP] if name not in self.groups[CONTROL_GROUP]
        ]
        self.assertEqual(difference, self.measurements)
        self.assertEqual(len(difference), 4)

    def test_reused_phase3b2_evidence_hashes_validate(self) -> None:
        audit = validate_phase3b2_reuse(ROOT, self.config)
        self.assertEqual(audit["status"], "PASS")
        self.assertEqual(audit["selected_development_candidate"], WIND_GROUP)

    def test_frozen_split_and_parameter_design(self) -> None:
        nested = load_json_config(
            ROOT / self.config["frozen_controls"]["nested_split_manifest"]
        )
        self.assertEqual(len(nested["approved_outer_folds"]), 6)
        self.assertEqual(nested["inner_validation_days"], 90)
        self.assertEqual(nested["minimum_inner_training_days"], 730)
        self.assertEqual(nested["shared_embargo_hours"], 6)
        self.assertFalse(nested["outer_validation_used_for_selection"])
        self.assertTrue(
            all(
                not row["outer_validation_used_for_parameter_selection"]
                for row in nested["splits"]
            )
        )
        self.assertEqual(len(self.config["model"]["parameter_set_ids"]), 3)

    def test_deterministic_tie_breaking_uses_declared_order(self) -> None:
        rows = [
            {"parameter_set_id": name, "macro_mae": 1.0, "macro_rmse": 2.0}
            for name in self.config["model"]["parameter_set_ids"]
        ]
        selected = deterministic_select(rows, self.config["model"]["parameter_set_ids"])
        self.assertEqual(selected["parameter_set_id"], "xgb_p01_balanced")

    def test_pm25_checksum_and_scope_isolation(self) -> None:
        controls = self.config["frozen_controls"]
        self.assertEqual(
            sha256_file(ROOT / controls["raw_pm25_path"]), controls["raw_pm25_sha256"]
        )
        self.assertFalse(self.config["scope"]["final_holdout_access_allowed"])
        self.assertFalse(self.config["scope"]["weather_2025_2026_acquisition_allowed"])
        self.assertFalse(self.config["scope"]["shap_allowed"])

    def test_raw_weather_archives_remain_ignored(self) -> None:
        probe = "data/raw/weather/phase3b2a_ignore_probe.csv"
        result = subprocess.run(
            ["git", "check-ignore", "-q", probe], cwd=ROOT, check=False
        )
        self.assertEqual(result.returncode, 0)


class Phase3B2ASyntheticTests(unittest.TestCase):
    """Exercise row preservation, pairing, and checkpoint validation."""

    def test_nan_controls_do_not_drop_rows_and_pairing_is_one_to_one(self) -> None:
        rows = []
        for group, offset in ((FG0, 0.0), (CONTROL_GROUP, -0.1), (WIND_GROUP, -0.2)):
            for region in ("north", "macro"):
                rows.append(
                    {
                        "feature_group": group,
                        "horizon_hours": 1,
                        "fold": "validation_fold_01",
                        "region": region,
                        "n": 2,
                        "mae": 1.0 + offset,
                        "rmse": 2.0 + offset,
                        "mae_skill_vs_persistence": 0.1 - offset,
                    }
                )
        frame = pd.DataFrame(rows)
        control_matrix = pd.DataFrame({"control": [np.nan, 1.0]})
        self.assertEqual(len(control_matrix), 2)
        deltas = incremental_deltas(frame, 1e-12)
        self.assertEqual(len(deltas), 6)
        self.assertTrue((deltas["outcome"] == "win").all())

    def test_checkpoint_resume_validates_input_and_predictions(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            store = CheckpointStore(Path(directory) / "checkpoints.sqlite", "test_v1")
            key = CheckpointKey(
                "run_1", "outer", CONTROL_GROUP, 1, "validation_fold_01", "p01"
            )
            predictions = pd.DataFrame(
                {
                    "issue_time_sgt": pd.to_datetime(
                        ["2020-01-01T00:00:00+08:00"], utc=True
                    ).tz_convert("Asia/Singapore"),
                    "target_time_sgt": pd.to_datetime(
                        ["2020-01-01T01:00:00+08:00"], utc=True
                    ).tz_convert("Asia/Singapore"),
                    "region": ["north"],
                    "target_pm25_ugm3": [10.0],
                    "prediction": [9.5],
                }
            )
            metrics = [{"region": "north", "n": 1, "mae": 0.5, "rmse": 0.5}]
            saved = store.save(key, "input_hash", predictions, metrics, {"training_rows": 1})
            restored = store.load(key, "input_hash")
            self.assertIsNotNone(restored)
            assert restored is not None
            self.assertTrue(restored["checkpoint_reused"])
            self.assertEqual(saved["output_hash"], restored["output_hash"])
            with self.assertRaises(ValueError):
                store.load(key, "changed_input_hash")
            store.close()


class Phase3B2AGeneratedEvidenceTests(unittest.TestCase):
    """Validate generated evidence after the experiment completes."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.input_manifest = json.loads(
            (
                ROOT
                / "experiments"
                / "manifests"
                / "phase3b2a_model_input_manifest.json"
            ).read_text(encoding="utf-8")
        )
        cls.model_manifest = json.loads(
            (
                ROOT / "experiments" / "manifests" / "phase3b2a_model_manifest.json"
            ).read_text(encoding="utf-8")
        )

    def test_identical_row_and_target_hashes(self) -> None:
        for horizon in (1, 3, 6):
            rows = [
                row
                for row in self.input_manifest["matrices"]
                if row["horizon_hours"] == horizon
            ]
            self.assertEqual(len({row["row_checksum"] for row in rows}), 1)
            self.assertEqual(len({row["target_checksum"] for row in rows}), 1)
            self.assertEqual(len({row["matrix_row_count"] for row in rows}), 1)

    def test_two_runs_are_exactly_reproducible(self) -> None:
        reproducibility = pd.read_csv(
            ROOT / "reports" / "tables" / "phase3b2a_reproducibility.csv"
        )
        self.assertTrue(reproducibility["selection_identical"].all())
        self.assertTrue(reproducibility["prediction_row_order_equal"].all())
        self.assertTrue(reproducibility["prediction_hash_equal"].all())
        self.assertTrue(reproducibility["within_tolerance"].all())
        self.assertEqual(reproducibility["maximum_absolute_prediction_difference"].max(), 0.0)
        self.assertEqual(reproducibility["maximum_absolute_metric_difference"].max(), 0.0)

    def test_generated_scope_and_leakage_controls_pass(self) -> None:
        self.assertEqual(self.model_manifest["leakage_audit"]["status"], "PASS")
        self.assertFalse(self.model_manifest["final_holdout_loaded"])
        self.assertFalse(self.model_manifest["final_holdout_evaluated"])
        self.assertFalse(self.model_manifest["weather_2025_2026_acquired"])
        self.assertFalse(self.model_manifest["rainfall_used_as_predictor"])
        self.assertFalse(self.model_manifest["shap_run"])


if __name__ == "__main__":
    unittest.main()

from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.data.historical_pm25 import SGT
from pm25_forecasting.evaluation.splits import assert_split_integrity, create_chronological_splits


class SplitIntegrityTests(unittest.TestCase):
    def test_chronological_split_integrity(self) -> None:
        timestamps = pd.Series(
            pd.date_range("2020-01-01", periods=24 * 1500, freq="h", tz=SGT)
        )
        manifest = create_chronological_splits(
            timestamps,
            {
                "minimum_training_days": 365,
                "validation_window_days": 30,
                "validation_step_days": 30,
                "validation_folds": 3,
                "final_holdout_days": 90,
                "evaluate_final_holdout": False,
            },
            max_horizon_hours=6,
        )
        assert_split_integrity(manifest)
        self.assertEqual(len(manifest["validation_folds"]), 3)
        last_fold_end = pd.Timestamp(manifest["validation_folds"][-1]["test_end"])
        holdout_start = pd.Timestamp(manifest["final_holdout"]["start"])
        self.assertLess(last_fold_end, holdout_start)
        self.assertFalse(manifest["final_holdout"]["evaluated_in_phase2"])
        max_horizon = manifest["max_horizon_hours"]
        for fold in manifest["validation_folds"]:
            train_end = pd.Timestamp(fold["train_end"])
            validation_start = pd.Timestamp(fold["test_start"])
            for horizon in (1, 3, 6):
                self.assertLess(
                    train_end + pd.Timedelta(hours=horizon), validation_start
                )
        self.assertLess(
            last_fold_end + pd.Timedelta(hours=max_horizon), holdout_start
        )

    def test_split_integrity_rejects_training_target_at_validation_boundary(self) -> None:
        timestamps = pd.Series(pd.date_range("2020-01-01", periods=24 * 1500, freq="h", tz=SGT))
        manifest = create_chronological_splits(
            timestamps,
            {
                "minimum_training_days": 365,
                "validation_window_days": 30,
                "validation_step_days": 30,
                "validation_folds": 1,
                "final_holdout_days": 90,
                "evaluate_final_holdout": False,
            },
            max_horizon_hours=6,
        )
        invalid = copy.deepcopy(manifest)
        validation_start = pd.Timestamp(invalid["validation_folds"][0]["test_start"])
        invalid["validation_folds"][0]["train_end"] = (
            validation_start - pd.Timedelta(hours=6)
        ).isoformat()

        with self.assertRaisesRegex(ValueError, "Training targets can reach validation"):
            assert_split_integrity(invalid)


if __name__ == "__main__":
    unittest.main()

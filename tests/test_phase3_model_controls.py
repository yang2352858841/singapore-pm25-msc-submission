from __future__ import annotations

import json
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

from pm25_forecasting.data.historical_pm25 import REGIONS, SGT
from pm25_forecasting.models.xgboost_validation import (
    build_xgboost_model,
    evaluate_fold_models,
    load_phase2_v2_baselines,
)


class Phase3ModelControlTests(unittest.TestCase):
    def test_training_validation_embargo_for_every_phase2_fold_and_horizon(self) -> None:
        manifest = json.loads(
            (ROOT / "experiments" / "manifests" / "phase2_chronological_splits.json").read_text()
        )
        for fold in manifest["validation_folds"]:
            for horizon in (1, 3, 6):
                maximum_training_target = pd.Timestamp(fold["train_end"]) + pd.Timedelta(
                    hours=horizon
                )
                self.assertLess(maximum_training_target, pd.Timestamp(fold["test_start"]))

    def test_model_training_is_reproducible_with_fixed_seed(self) -> None:
        parameter_set = {
            "parameter_set_id": "test",
            "n_estimators": 10,
            "max_depth": 2,
            "learning_rate": 0.1,
            "min_child_weight": 1,
            "subsample": 1.0,
            "colsample_bytree": 1.0,
            "reg_alpha": 0.0,
            "reg_lambda": 1.0,
        }
        x = pd.DataFrame({"a": np.arange(100, dtype=float), "b": np.arange(100) % 7})
        y = pd.Series(np.arange(100, dtype=float) * 0.5)
        first = build_xgboost_model(parameter_set, 42, 1, "hist")
        second = build_xgboost_model(parameter_set, 42, 1, "hist")
        first.fit(x, y)
        second.fit(x, y)
        np.testing.assert_allclose(first.predict(x), second.predict(x), rtol=0, atol=1e-12)

    def test_missing_targets_are_excluded_from_metric_inputs(self) -> None:
        timestamps = pd.date_range("2025-01-01", periods=60, freq="h", tz=SGT)
        rows = []
        for region in REGIONS:
            for index, timestamp in enumerate(timestamps):
                rows.append(
                    {
                        "issue_time_sgt": timestamp,
                        "target_time_sgt": timestamp + pd.Timedelta(hours=1),
                        "target_pm25_ugm3": np.nan if index == 45 else float(index),
                        "region": region,
                        "feature": float(index - 1),
                        "issue_quality_flag": "ok",
                        "target_quality_flag": "ok",
                    }
                )
        dataset = pd.DataFrame(rows)
        manifest = {
            "split_version": "phase2_chronological_v2_horizon_purged",
            "final_holdout": {"start": "2025-01-04T00:00:00+08:00"},
            "validation_folds": [
                {
                    "split_id": "validation_fold_01",
                    "train_start": "2025-01-01T00:00:00+08:00",
                    "train_end": "2025-01-02T12:00:00+08:00",
                    "test_start": "2025-01-02T14:00:00+08:00",
                    "test_end": "2025-01-02T23:00:00+08:00",
                }
            ],
        }
        baselines = pd.DataFrame(
            [
                {
                    "split_id": "validation_fold_01",
                    "horizon_hours": 1,
                    "region": region,
                    "baseline": "persistence",
                    "mae": 2.0,
                    "rmse": 3.0,
                }
                for region in REGIONS
            ]
        )
        parameter_set = {
            "parameter_set_id": "test",
            "n_estimators": 5,
            "max_depth": 2,
            "learning_rate": 0.1,
            "min_child_weight": 1,
            "subsample": 1.0,
            "colsample_bytree": 1.0,
            "reg_alpha": 0.0,
            "reg_lambda": 1.0,
        }
        metrics, _ = evaluate_fold_models(
            dataset,
            ["feature"],
            manifest,
            1,
            "A",
            "raw",
            parameter_set,
            baselines,
            42,
            1,
            "hist",
        )
        region_metrics = metrics[metrics["region"] != "macro"]
        self.assertTrue((region_metrics["n"] == 9).all())

    def test_superseded_phase2_inputs_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            directory_path = Path(directory)
            v1_path = directory_path / "phase2_v1_metrics.csv"
            v1_path.write_text("unused\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Superseded"):
                load_phase2_v2_baselines(v1_path, "phase2_chronological_v2_horizon_purged")

            wrong_path = directory_path / "baseline_metrics_by_split.csv"
            pd.DataFrame(
                {
                    "split_version": ["wrong"] * 3,
                    "baseline": [
                        "persistence",
                        "previous_day_same_hour",
                        "shifted_rolling_median",
                    ],
                }
            ).to_csv(wrong_path, index=False)
            with self.assertRaisesRegex(ValueError, "Expected only"):
                load_phase2_v2_baselines(
                    wrong_path, "phase2_chronological_v2_horizon_purged"
                )


if __name__ == "__main__":
    unittest.main()

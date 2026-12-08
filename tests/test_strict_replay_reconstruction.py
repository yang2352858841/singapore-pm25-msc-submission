"""Focused tests for strict-replay FG0 reconstruction evidence helpers."""

from __future__ import annotations

import hashlib
import json
import sqlite3
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.forecasting.reconstruction import (
    compare_metric_rows,
    compare_predictions,
    load_historical_checkpoint_readonly,
    validate_validation_identity,
)


class StrictReplayReconstructionTests(unittest.TestCase):
    def test_prediction_comparison_reports_exact_and_tolerance_results(self) -> None:
        exact = compare_predictions(np.array([1.0, 2.0]), np.array([1.0, 2.0]), 1e-12)
        self.assertTrue(exact["exactly_equal"])
        self.assertTrue(exact["all_rows_pass"])
        close = compare_predictions(
            np.array([1.0, 2.0 + 5e-13]), np.array([1.0, 2.0]), 1e-12
        )
        self.assertFalse(close["exactly_equal"])
        self.assertEqual(close["differing_row_count"], 1)
        self.assertTrue(close["all_rows_pass"])

    def test_metric_comparison_preserves_support_and_definition(self) -> None:
        historical = [{"region": "macro", "n": 2, "mae": 1.0, "rmse": 2.0}]
        recreated = [{"region": "macro", "n": 2, "mae": 1.0, "rmse": 2.0}]
        result = compare_metric_rows(recreated, historical, 1e-12)
        self.assertTrue(result["all_metrics_pass"])
        with self.assertRaisesRegex(ValueError, "support differs"):
            compare_metric_rows(
                [{"region": "macro", "n": 3, "mae": 1.0, "rmse": 2.0}],
                historical,
                1e-12,
            )

    def test_validation_identity_is_exact_and_order_sensitive(self) -> None:
        times = pd.date_range("2024-01-01", periods=2, freq="h", tz="Asia/Singapore")
        frame = pd.DataFrame(
            {
                "issue_time_sgt": times,
                "target_time_sgt": times + pd.Timedelta(hours=1),
                "region": ["north", "south"],
                "target_pm25_ugm3": [10.0, 11.0],
            }
        )
        self.assertTrue(validate_validation_identity(frame, frame)["keys_targets_and_order_identical"])
        with self.assertRaisesRegex(ValueError, "validation population"):
            validate_validation_identity(frame, frame.iloc[::-1].reset_index(drop=True))

    def test_checkpoint_loader_validates_payload_hash_read_only(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "checkpoint.sqlite"
            connection = sqlite3.connect(database)
            connection.execute(
                """
                CREATE TABLE completed_fits (
                    run_id TEXT, stage TEXT, feature_group TEXT, horizon_hours INTEGER,
                    outer_fold TEXT, parameter_set_id TEXT, mapping_scenario TEXT,
                    schema_version TEXT, input_hash TEXT, output_hash TEXT,
                    metrics_json TEXT, metadata_json TEXT, predictions_zlib BLOB,
                    completion_status TEXT
                )
                """
            )
            payload = (
                b"issue_time_sgt,target_time_sgt,region,target_pm25_ugm3,prediction\n"
                b"2024-09-03T13:00:00+08:00,2024-09-03T14:00:00+08:00,north,10.0,9.5\n"
            )
            metadata_payload = {"input_hash": "input", "feature_count": 96}
            connection.execute(
                "INSERT INTO completed_fits VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    "primary",
                    "outer",
                    "FG0_PM25",
                    1,
                    "validation_fold_06",
                    "xgb_p03_deeper_regularized",
                    "primary",
                    "phase3b2_checkpoint_v1",
                    "input",
                    hashlib.sha256(payload).hexdigest(),
                    json.dumps([{"region": "macro", "n": 1, "mae": 0.5, "rmse": 0.5}]),
                    json.dumps(metadata_payload),
                    zlib.compress(payload),
                    "complete",
                ),
            )
            connection.commit()
            connection.close()
            before = database.read_bytes()
            checkpoint = load_historical_checkpoint_readonly(
                database,
                schema_version="phase3b2_checkpoint_v1",
                horizon_hours=1,
                outer_fold="validation_fold_06",
                parameter_set_id="xgb_p03_deeper_regularized",
            )
            self.assertEqual(checkpoint.metadata["feature_count"], 96)
            self.assertEqual(before, database.read_bytes())


if __name__ == "__main__":
    unittest.main()

"""Integration and safety tests for the strict FG0 historical replay CLI engine."""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.config import load_json_config
from pm25_forecasting.data.historical_pm25 import REGIONS
from pm25_forecasting.features.pm25_features import build_issue_feature_rows
from pm25_forecasting.forecasting.contracts import ForecastRequest
from pm25_forecasting.forecasting.reconstruction import load_historical_checkpoint_readonly
from pm25_forecasting.forecasting.runtime import (
    canonical_feature_hash,
    forecast_strict_replay,
    load_verified_model_pack,
    normalize_issue_time,
    validate_replay_request,
)

CONFIG_PATH = ROOT / "configs" / "forecast_vertical_slice_v0.json"
PACK_PATH = ROOT / "models" / "strict_replay" / "fg0_validation_fold_06"
CHECKPOINT_DB = ROOT / "experiments" / "checkpoints" / "phase3b2" / "checkpoints.sqlite"


class HistoricalForecastTests(unittest.TestCase):
    """Exercise the complete inference path and every fail-closed boundary."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.config = load_json_config(CONFIG_PATH)
        cls.split_manifest = load_json_config(
            ROOT / cls.config["historical_input"]["split_manifest_path"]
        )
        cls.issue = normalize_issue_time("2024-10-15T14:00:00+08:00")
        cls.request = ForecastRequest(issue_time=cls.issue)
        cls.result = forecast_strict_replay(cls.request, root=ROOT)

    @unittest.skipUnless(CHECKPOINT_DB.is_file(), "Authorised development checkpoints are local")
    def test_valid_strict_replay_request_matches_historical_checkpoints(self) -> None:
        self.assertEqual(self.result.status, "SUCCESS")
        self.assertEqual(self.result.replay_fold, "validation_fold_06")
        self.assertTrue(self.result.provenance.out_of_sample_for_loaded_fold_model)
        actual = {
            (point.region, point.horizon_hours): point.predicted_pm25_ugm3
            for point in self.result.forecasts
        }
        for horizon in (1, 3, 6):
            checkpoint = load_historical_checkpoint_readonly(
                CHECKPOINT_DB,
                schema_version="phase3b2_checkpoint_v1",
                horizon_hours=horizon,
                outer_fold="validation_fold_06",
                parameter_set_id="xgb_p03_deeper_regularized",
            )
            expected_rows = checkpoint.predictions[
                checkpoint.predictions["issue_time_sgt"] == pd.Timestamp(self.issue)
            ]
            self.assertEqual(len(expected_rows), 5)
            for row in expected_rows.itertuples(index=False):
                self.assertLessEqual(
                    abs(actual[(row.region, horizon)] - float(row.prediction)),
                    1e-12,
                )

    def test_lower_and_upper_bound_issue_times_are_eligible(self) -> None:
        for value in (
            "2024-09-03T13:00:00+08:00",
            "2024-12-02T12:00:00+08:00",
        ):
            request = ForecastRequest(issue_time=normalize_issue_time(value))
            normalized = validate_replay_request(request, self.config, self.split_manifest)
            self.assertEqual(normalized, normalize_issue_time(value))

    def test_pre_window_request_is_rejected(self) -> None:
        request = ForecastRequest(issue_time=normalize_issue_time("2024-09-03T12:00:00+08:00"))
        with self.assertRaisesRegex(ValueError, "precedes the strict fold-06"):
            validate_replay_request(request, self.config, self.split_manifest)

    def test_post_window_request_is_rejected(self) -> None:
        request = ForecastRequest(issue_time=normalize_issue_time("2024-12-02T13:00:00+08:00"))
        with self.assertRaisesRegex(ValueError, "follows the strict fold-06"):
            validate_replay_request(request, self.config, self.split_manifest)

    def test_final_holdout_request_is_rejected_explicitly(self) -> None:
        request = ForecastRequest(issue_time=normalize_issue_time("2025-05-31T19:00:00+08:00"))
        with self.assertRaisesRegex(ValueError, "inside the sealed final holdout"):
            validate_replay_request(request, self.config, self.split_manifest)

    def test_timezone_and_hour_alignment_are_fail_closed(self) -> None:
        self.assertEqual(self.issue.utcoffset(), timedelta(hours=8))
        for value in (
            "2024-10-15T14:00:00",
            "2024-10-15T06:00:00+00:00",
            "2024-10-15T14:30:00+08:00",
            "not-a-time",
        ):
            with self.subTest(value=value), self.assertRaises(ValueError):
                normalize_issue_time(value)

    def test_five_region_and_three_horizon_completeness(self) -> None:
        self.assertEqual(self.result.regions, tuple(REGIONS))
        self.assertEqual(self.result.forecast_horizons_hours, (1, 3, 6))
        self.assertEqual(len(self.result.current_historical_pm25), 5)
        self.assertEqual(len(self.result.forecasts), 15)
        self.assertEqual(len(self.result.derived_trend), 5)
        self.assertEqual(
            {(point.region, point.horizon_hours) for point in self.result.forecasts},
            {(region, horizon) for region in REGIONS for horizon in (1, 3, 6)},
        )

    def test_target_timestamps_are_direct_horizons(self) -> None:
        for point in self.result.forecasts:
            self.assertEqual(
                point.target_time,
                self.result.issue_time + timedelta(hours=point.horizon_hours),
            )

    def test_exact_feature_contract_and_hash(self) -> None:
        pack = load_verified_model_pack(ROOT, self.config)
        self.assertEqual(len(pack.ordered_feature_names), 96)
        self.assertEqual(
            canonical_feature_hash(pack.ordered_feature_names),
            "9fba69ac579fd1d88ccff18783376444a723b0ccf34991a148958bcda47f74b4",
        )
        self.assertEqual(set(pack.boosters), {1, 3, 6})
        self.assertTrue(all(model.num_features() == 96 for model in pack.boosters.values()))

    def test_feature_hash_tampering_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            temporary_pack = Path(directory)
            manifest = load_json_config(PACK_PATH / "manifest.json")
            manifest["feature_hash"] = "0" * 64
            (temporary_pack / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "feature_hash"):
                load_verified_model_pack(ROOT, self.config, model_pack_override=str(temporary_pack))

    def test_model_checksums_match_verified_pack(self) -> None:
        pack = load_verified_model_pack(ROOT, self.config)
        self.assertEqual(
            pack.artifact_hashes,
            {
                1: "38fc044c01346cfaa0bdf29eba89d36ec0b370124e770ba056b28fce74e614f0",
                3: "e5a489a7c6db337558349c99bac5d58a9521adfdd612a3ceab5fefe5f1534609",
                6: "9311aae6b138039f96e7828d13847e0f5271c931a9538ff88020db4c4bfa72c8",
            },
        )

    def test_deterministic_repeated_prediction_and_result_id(self) -> None:
        repeated = forecast_strict_replay(self.request, root=ROOT)
        self.assertEqual(repeated.result_id, self.result.result_id)
        self.assertEqual(repeated.forecasts, self.result.forecasts)
        self.assertEqual(repeated.to_json(), self.result.to_json())

    def test_json_serialization_and_schema_version(self) -> None:
        payload = json.loads(self.result.to_json())
        self.assertEqual(payload["schema_version"], "forecast_result_v1")
        self.assertEqual(payload["mode"], "HISTORICAL_REPLAY")
        self.assertEqual(payload["timezone"], "Asia/Singapore")
        self.assertEqual(payload["forecast_horizons_hours"], [1, 3, 6])
        self.assertEqual(len(payload["forecasts"]), 15)
        self.assertFalse(payload["provenance"]["final_holdout_accessed_by_runtime"])

    def test_missing_manifest_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(FileNotFoundError, "manifest is missing"):
                load_verified_model_pack(ROOT, self.config, model_pack_override=directory)

    def test_missing_model_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            temporary_pack = Path(directory)
            shutil.copy2(PACK_PATH / "manifest.json", temporary_pack / "manifest.json")
            with self.assertRaisesRegex(FileNotFoundError, "strict replay model is missing"):
                load_verified_model_pack(ROOT, self.config, model_pack_override=str(temporary_pack))

    def test_wrong_model_hash_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            temporary_pack = Path(directory)
            shutil.copy2(PACK_PATH / "manifest.json", temporary_pack / "manifest.json")
            model_name = "fg0_validation_fold_06_h1.ubj"
            model_bytes = (PACK_PATH / model_name).read_bytes()
            (temporary_pack / model_name).write_bytes(model_bytes + b"tampered")
            with self.assertRaisesRegex(ValueError, "checksum"):
                load_verified_model_pack(ROOT, self.config, model_pack_override=str(temporary_pack))

    def test_wrong_horizon_manifest_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            temporary_pack = Path(directory)
            manifest = load_json_config(PACK_PATH / "manifest.json")
            manifest["horizons"][0]["horizon_hours"] = 2
            (temporary_pack / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "exactly the 1h, 3h, and 6h"):
                load_verified_model_pack(ROOT, self.config, model_pack_override=str(temporary_pack))

    def test_insufficient_history_is_rejected(self) -> None:
        issue = pd.Timestamp("2024-10-15T14:00:00+08:00")
        times = pd.date_range(end=issue - pd.Timedelta(hours=1), periods=167, freq="h")
        history = pd.DataFrame({"timestamp_sgt": times, "quality_flag": "ok"})
        for region in REGIONS:
            history[region] = 10.0
        feature_config = load_json_config(ROOT / "configs" / "phase3_xgboost.json")
        feature_names = load_verified_model_pack(ROOT, self.config).ordered_feature_names
        with self.assertRaisesRegex(ValueError, "exactly the complete t-168h"):
            build_issue_feature_rows(history, issue, feature_config, list(feature_names))

    def test_future_data_leakage_is_rejected(self) -> None:
        issue = pd.Timestamp("2024-10-15T14:00:00+08:00")
        times = pd.date_range(end=issue, periods=168, freq="h")
        history = pd.DataFrame({"timestamp_sgt": times, "quality_flag": "ok"})
        for region in REGIONS:
            history[region] = 10.0
        feature_config = load_json_config(ROOT / "configs" / "phase3_xgboost.json")
        feature_names = load_verified_model_pack(ROOT, self.config).ordered_feature_names
        with self.assertRaisesRegex(ValueError, "t-168h through t-1h"):
            build_issue_feature_rows(history, issue, feature_config, list(feature_names))

    def test_model_training_cutoffs_precede_issue_time(self) -> None:
        self.assertLess(self.result.model_training_cutoff, self.result.issue_time)
        for value in self.result.provenance.model_training_max_target_time_by_horizon.values():
            self.assertLess(normalize_issue_time(value), self.result.issue_time)

    def test_trend_is_derived_presentation_logic_not_classifier(self) -> None:
        for trend in self.result.derived_trend:
            self.assertEqual(trend.status, "DERIVED_PRESENTATION_ONLY")
            self.assertIn(trend.direction, {"RISING", "FALLING", "STABLE"})
            self.assertIn("no classifier", trend.interpretation)

    def test_runtime_contains_no_training_call(self) -> None:
        source = (SRC / "pm25_forecasting" / "forecasting" / "runtime.py").read_text(
            encoding="utf-8"
        )
        self.assertNotIn(".fit(", source)
        self.assertNotIn("build_direct_target", source)


if __name__ == "__main__":
    unittest.main()

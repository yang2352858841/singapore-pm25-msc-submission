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

from pm25_forecasting.data.weather_audit import (
    WEATHER_VARIABLES,
    assert_audit_sample_path,
    assert_weather_config,
    classify_value,
    map_to_nearest_region,
    parse_sgt_timestamp,
    sha256_file,
    validate_coordinate,
)


class WeatherSourceAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.config = json.loads(
            (ROOT / "configs" / "weather_sources.json").read_text(encoding="utf-8")
        )
        cls.audit_manifest = json.loads(
            (
                ROOT
                / "experiments"
                / "manifests"
                / "weather_source_audit_manifest.json"
            ).read_text(encoding="utf-8")
        )
        cls.sample_manifest_path = ROOT / cls.audit_manifest["sample_manifest_path"]
        cls.sample_manifest = json.loads(
            cls.sample_manifest_path.read_text(encoding="utf-8")
        )

    def test_source_config_schema_and_unique_identifiers(self) -> None:
        assert_weather_config(self.config)
        self.assertEqual(set(self.config["variables"]), set(WEATHER_VARIABLES))
        for field in (
            "historical_collection_id",
            "realtime_dataset_id",
            "api_path",
        ):
            values = [
                self.config["variables"][variable][field]
                for variable in WEATHER_VARIABLES
            ]
            self.assertEqual(len(values), len(set(values)))

        duplicate = copy.deepcopy(self.config)
        duplicate["variables"]["wind_direction"]["realtime_dataset_id"] = duplicate[
            "variables"
        ]["wind_speed"]["realtime_dataset_id"]
        with self.assertRaisesRegex(ValueError, "duplicate real-time dataset ids"):
            assert_weather_config(duplicate)

    def test_preserved_sample_manifest_schema_urls_and_checksums(self) -> None:
        self.assertFalse(self.sample_manifest["active_modelling_data"])
        self.assertFalse(self.sample_manifest["final_holdout_pm25_values_requested"])
        self.assertEqual(len(self.sample_manifest["entries"]), 106)
        urls: list[str] = []
        for entry in self.sample_manifest["entries"]:
            self.assertTrue(
                {
                    "kind",
                    "url",
                    "status",
                    "retrieved_at_sgt",
                    "body_path",
                    "headers_path",
                    "body_sha256",
                }.issubset(entry)
            )
            self.assertEqual(entry["status"], 200)
            self.assertIn("data.gov.sg", entry["url"])
            body_path = ROOT / entry["body_path"]
            headers_path = ROOT / entry["headers_path"]
            self.assertTrue(body_path.is_file())
            self.assertTrue(headers_path.is_file())
            self.assertEqual(sha256_file(body_path), entry["body_sha256"])
            urls.append(entry["url"])
        self.assertEqual(len(urls), len(set(urls)))

    def test_response_inventory_indexes_headers_parameters_counts_and_schema(self) -> None:
        inventory = pd.read_csv(
            ROOT / "reports" / "tables" / "weather_sample_response_inventory.csv"
        ).fillna("")
        self.assertEqual(len(inventory), 106)
        self.assertFalse(inventory["body_path"].duplicated().any())
        self.assertTrue((inventory["http_status"] == 200).all())
        self.assertTrue((inventory["schema"].str.len() > 0).all())
        self.assertTrue((inventory["request_parameters"].str.len() > 0).all())
        for row in inventory.itertuples(index=False):
            self.assertEqual(sha256_file(ROOT / row.body_path), row.body_sha256)
            self.assertEqual(sha256_file(ROOT / row.headers_path), row.headers_sha256)

    def test_audit_file_inventory_indexes_completed_and_excluded_files(self) -> None:
        inventory = pd.read_csv(
            ROOT / "reports" / "tables" / "weather_audit_file_inventory.csv"
        )
        self.assertFalse(inventory["path"].duplicated().any())
        self.assertEqual(
            set(inventory["used_in_phase3_2_analysis"]), {True, False}
        )
        self.assertEqual(
            set(inventory["role"]),
            {
                "response_body",
                "response_headers",
                "sample_manifest",
                "incomplete_capture_notice",
            },
        )
        for row in inventory.itertuples(index=False):
            path = ROOT / row.path
            self.assertTrue(path.is_file())
            self.assertEqual(path.stat().st_size, row.bytes)
            self.assertEqual(sha256_file(path), row.sha256)

    def test_station_coordinates_ids_and_mapping_are_complete(self) -> None:
        inventory = pd.read_csv(
            ROOT / "reports" / "tables" / "weather_station_inventory.csv"
        )
        mapping = pd.read_csv(
            ROOT / "reports" / "tables" / "weather_station_region_mapping.csv"
        )
        self.assertFalse(inventory["station_id"].duplicated().any())
        self.assertFalse(mapping["station_id"].duplicated().any())
        self.assertEqual(set(inventory["station_id"]), set(mapping["station_id"]))
        self.assertFalse(mapping["assigned_region"].isna().any())
        self.assertEqual(
            set(mapping["assigned_region"]),
            {"north", "south", "east", "west", "central"},
        )
        bounds = self.config["feasibility_thresholds"]["coordinate_bounds"]
        self.assertTrue(
            all(
                validate_coordinate(row.latitude, row.longitude, bounds)
                for row in mapping.itertuples(index=False)
            )
        )

    def test_station_region_mapping_is_deterministic(self) -> None:
        centroids = {
            key: value
            for key, value in self.config["official_pm25_region_centroids"].items()
            if key != "source_url"
        }
        thresholds = self.config["feasibility_thresholds"]["mapping_uncertainty"]
        first = map_to_nearest_region(
            1.35,
            103.82,
            centroids,
            thresholds["maximum_nearest_centroid_distance_km"],
            thresholds["minimum_first_to_second_centroid_margin_km"],
        )
        second = map_to_nearest_region(
            1.35,
            103.82,
            centroids,
            thresholds["maximum_nearest_centroid_distance_km"],
            thresholds["minimum_first_to_second_centroid_margin_km"],
        )
        self.assertEqual(first, second)
        self.assertEqual(first.region, "central")

    def test_units_and_missingness_classification_rules(self) -> None:
        expected_units = {
            "air_temperature": "deg C",
            "relative_humidity": "percentage",
            "rainfall": "mm",
            "wind_speed": "knots",
            "wind_direction": "degrees",
        }
        self.assertEqual(
            {
                variable: self.config["variables"][variable]["expected_unit"]
                for variable in WEATHER_VARIABLES
            },
            expected_units,
        )
        self.assertEqual(classify_value("rainfall", 0), "observed_valid")
        self.assertEqual(classify_value("rainfall", None), "source_null")
        self.assertEqual(
            classify_value("rainfall", -0.1), "physically_unsupported_negative"
        )
        self.assertEqual(
            classify_value("relative_humidity", 101), "outside_official_scale"
        )
        self.assertEqual(
            classify_value("wind_direction", 361), "outside_degree_scale"
        )
        self.assertEqual(classify_value("air_temperature", 60), "observed_valid")

    def test_timestamp_timezone_requires_explicit_singapore_offset(self) -> None:
        parsed = parse_sgt_timestamp("2024-01-01T00:00:00+08:00")
        self.assertEqual(parsed.utcoffset(), pd.Timedelta(hours=8))
        for invalid in ("2024-01-01T00:00:00", "2024-01-01T00:00:00Z"):
            with self.assertRaisesRegex(ValueError, "explicit SGT"):
                parse_sgt_timestamp(invalid)

    def test_audit_samples_cannot_enter_active_modelling_paths(self) -> None:
        valid = ROOT / "data" / "audit" / "weather_samples" / "test-only"
        assert_audit_sample_path(valid, ROOT)
        for invalid in (
            ROOT / "data" / "raw" / "weather_samples",
            ROOT / "data" / "interim" / "weather_samples",
            ROOT / "data" / "processed" / "weather_samples",
            ROOT / "data" / "sample" / "weather_samples",
        ):
            with self.assertRaisesRegex(ValueError, "must remain under"):
                assert_audit_sample_path(invalid, ROOT)

    def test_holdout_isolation_and_immutable_pm25_checksum(self) -> None:
        self.assertFalse(self.audit_manifest["final_holdout_pm25_values_requested"])
        self.assertFalse(self.audit_manifest["final_holdout_evaluated"])
        self.assertFalse(self.audit_manifest["weather_model_training_performed"])
        self.assertFalse(self.audit_manifest["shap_performed"])
        self.assertFalse(self.audit_manifest["streamlit_work_performed"])
        self.assertEqual(self.audit_manifest["annual_archives_downloaded"], 0)
        self.assertFalse(self.audit_manifest["full_archive_missingness_audit_complete"])
        expected = self.config["pm25_controls"]["immutable_raw_sha256"]
        raw_path = ROOT / self.config["pm25_controls"]["immutable_raw_path"]
        self.assertEqual(sha256_file(raw_path), expected)
        self.assertEqual(self.audit_manifest["raw_pm25_sha256_before"], expected)
        self.assertEqual(self.audit_manifest["raw_pm25_sha256_after"], expected)

        pm25_entries = [
            entry
            for entry in self.sample_manifest["entries"]
            if entry["kind"] == "pm25_region_metadata_pre_holdout"
        ]
        self.assertEqual(len(pm25_entries), 1)
        self.assertEqual(
            pm25_entries[0]["requested_timestamp_sgt"], "2024-01-01T00:00:00"
        )
        self.assertFalse(pm25_entries[0]["final_holdout_values_requested"])

    def test_manifest_declares_only_qc_preparation_approved(self) -> None:
        self.assertEqual(self.audit_manifest["overall_verdict"], "CONDITIONAL GO")
        self.assertTrue(self.audit_manifest["phase3_3_data_ingestion_qc_approved"])
        self.assertFalse(
            self.audit_manifest["phase3_3_weather_feature_or_model_training_approved"]
        )
        self.assertEqual(
            self.audit_manifest["active_split_version"],
            "phase2_chronological_v2_horizon_purged",
        )


if __name__ == "__main__":
    unittest.main()

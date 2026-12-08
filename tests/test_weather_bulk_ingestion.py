from __future__ import annotations

import csv
import json
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.data.weather_archive_qc import (
    MetadataVersion,
    build_lifecycle,
    build_mapping_review,
    scan_archive,
    validate_download_manifest_files,
    weather_record_available,
)
from pm25_forecasting.data.weather_ingestion import (
    build_archive_plan,
    download_one,
    git_ignore_check,
    load_json,
    resolve_manifest_weather_path,
    sha256_file,
    stream_download,
    validate_csv_schema,
    verify_pm25_controls,
)

FIELDS = [
    "date",
    "timestamp",
    "update_timestamp",
    "station_id",
    "station_name",
    "location_longitude",
    "location_latitude",
    "reading_update_timestamp",
    "reading_value",
    "reading_unit",
]


def write_weather_csv(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def weather_row(
    timestamp: str,
    value: str,
    *,
    station_id: str = "S1",
    name: str = "Test Station",
    latitude: str = "1.35",
    longitude: str = "103.82",
    unit: str = "mm",
    update: str | None = None,
) -> dict[str, str]:
    return {
        "date": timestamp[:10],
        "timestamp": timestamp,
        "update_timestamp": update or timestamp,
        "station_id": station_id,
        "station_name": name,
        "location_longitude": longitude,
        "location_latitude": latitude,
        "reading_update_timestamp": update or timestamp,
        "reading_value": value,
        "reading_unit": unit,
    }


class FakeResponse:
    def __init__(self, body: bytes, status: int) -> None:
        self.body = body
        self.status = status
        self.offset = 0

    def __enter__(self) -> FakeResponse:
        return self

    def __exit__(self, *_: object) -> None:
        return None

    def read(self, size: int = -1) -> bytes:
        if self.offset >= len(self.body):
            return b""
        end = len(self.body) if size < 0 else min(len(self.body), self.offset + size)
        result = self.body[self.offset : end]
        self.offset = end
        return result

    def getcode(self) -> int:
        return self.status


class WeatherBulkIngestionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.config = load_json(ROOT / "configs/weather_bulk_ingestion.json")
        cls.source_config = load_json(ROOT / "configs/weather_sources.json")

    def test_git_ignore_protects_raw_and_partial_weather_files(self) -> None:
        self.assertTrue(git_ignore_check(ROOT, ROOT / "data/raw/weather"))
        ignored = (ROOT / ".gitignore").read_text(encoding="utf-8")
        for pattern in (
            "data/raw/weather/",
            "data/interim/weather/",
            "data/processed/weather/",
            "data/cache/weather/",
            "data/downloads/weather/",
            "*.part",
            "*.partial",
        ):
            self.assertIn(pattern, ignored)

    def test_plan_is_exact_approved_order_and_40_files(self) -> None:
        plan = build_archive_plan(ROOT, self.config, self.source_config)
        self.assertEqual(len(plan), 40)
        self.assertEqual((plan[0].variable, plan[0].year), ("air_temperature", 2017))
        self.assertEqual((plan[-1].variable, plan[-1].year), ("wind_direction", 2024))
        self.assertEqual({item.year for item in plan}, set(range(2017, 2025)))

    def test_partial_download_resumes_when_server_returns_206(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            part = Path(directory) / "weather.csv.part"
            part.write_bytes(b"abc")

            def fake_urlopen(request: object, timeout: int) -> FakeResponse:
                self.assertEqual(request.headers.get("Range"), "bytes=3-")
                self.assertGreater(timeout, 0)
                return FakeResponse(b"def", 206)

            with patch("urllib.request.urlopen", fake_urlopen):
                resumed = stream_download("https://example.invalid/file", part, self.config)
            self.assertEqual(resumed, 3)
            self.assertEqual(part.read_bytes(), b"abcdef")

    def test_partial_download_restarts_when_range_is_ignored(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            part = Path(directory) / "weather.csv.part"
            part.write_bytes(b"stale")
            with patch(
                "urllib.request.urlopen", return_value=FakeResponse(b"fresh", 200)
            ):
                resumed = stream_download("https://example.invalid/file", part, self.config)
            self.assertEqual(resumed, 0)
            self.assertEqual(part.read_bytes(), b"fresh")

    def test_incomplete_download_remains_part_and_never_becomes_final(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            final = Path(directory) / "weather.csv"
            part = final.with_suffix(".csv.part")
            row = {
                "raw_path": str(final),
                "dataset_id": "d_test",
                "expected_size_bytes": 100,
                "download_status": "planned",
                "actual_size_bytes": None,
                "sha256": None,
                "retry_count": 0,
                "initiate_url": "https://example.invalid/init",
                "poll_url": "https://example.invalid/poll",
            }
            config = json.loads(json.dumps(self.config))
            config["download"]["max_retries"] = 1

            def partial_writer(_: str, target: Path, __: dict) -> int:
                target.write_bytes(b"short")
                return 0

            with (
                patch(
                    "pm25_forecasting.data.weather_ingestion.obtain_download_url",
                    return_value="https://example.invalid/file",
                ),
                patch(
                    "pm25_forecasting.data.weather_ingestion.stream_download",
                    side_effect=partial_writer,
                ),
            ):
                with self.assertRaisesRegex(RuntimeError, "failed"):
                    download_one(row, config)
            self.assertTrue(part.is_file())
            self.assertFalse(final.exists())
            self.assertEqual(row["download_status"], "failed")

    def test_checksum_and_schema_validation(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "weather.csv"
            write_weather_csv(
                path,
                [weather_row("2020-01-01T00:00:00+08:00", "0.0")],
            )
            self.assertEqual(validate_csv_schema(path, FIELDS), FIELDS)
            digest = sha256_file(path)
            manifest = {
                "files": [
                    {
                        "raw_path": str(path),
                        "download_status": "completed",
                        "actual_size_bytes": path.stat().st_size,
                        "sha256": digest,
                    }
                ]
            }
            self.assertEqual(len(validate_download_manifest_files(manifest)), 1)
            path.write_text("changed", encoding="utf-8")
            with self.assertRaises(ValueError):
                validate_download_manifest_files(manifest)

    def test_manifest_path_uses_existing_absolute_path_directly(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            temporary_root = Path(directory)
            repository_root = temporary_root / "repository"
            repository_root.mkdir()
            archive = temporary_root / "existing-weather.csv"
            archive.write_text("existing", encoding="utf-8")

            resolved = resolve_manifest_weather_path(repository_root, archive)

            self.assertEqual(resolved, archive)

    def test_manifest_path_rebases_weather_suffix_under_repository(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            repository_root = Path(directory) / "repository"
            archive = (
                repository_root
                / "data/raw/weather/air_temperature/2017_example.csv"
            )
            archive.parent.mkdir(parents=True)
            archive.write_text("portable", encoding="utf-8")
            historical = (
                "Z:\\frozen-school-pc\\singapore-pm25-forecasting\\"
                "data\\raw\\weather\\air_temperature\\2017_example.csv"
            )

            resolved = resolve_manifest_weather_path(repository_root, historical)

            self.assertEqual(resolved, archive.resolve())
            manifest = {
                "files": [
                    {
                        "raw_path": historical,
                        "download_status": "completed",
                        "actual_size_bytes": archive.stat().st_size,
                        "sha256": sha256_file(archive),
                    }
                ]
            }
            validated = validate_download_manifest_files(manifest, repository_root)
            self.assertEqual(validated[0]["raw_path"], historical)

    def test_manifest_path_without_weather_suffix_fails(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, "no data/raw/weather suffix"):
                resolve_manifest_weather_path(
                    Path(directory), "Z:\\frozen-school-pc\\archive.csv"
                )

    def test_manifest_path_cannot_escape_repository(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, "escapes"):
                resolve_manifest_weather_path(
                    Path(directory),
                    "Z:\\old\\data\\raw\\weather\\..\\..\\..\\..\\escape.csv",
                )

    def test_manifest_path_missing_rebased_file_fails(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(FileNotFoundError, "is missing"):
                resolve_manifest_weather_path(
                    Path(directory),
                    "Z:\\old\\data\\raw\\weather\\wind_speed\\missing.csv",
                )

    def test_streaming_qc_keeps_zero_rain_distinct_and_detects_gaps_duplicates(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "rain.csv"
            rows = [
                weather_row("2020-01-01T00:00:00+08:00", "0.0"),
                weather_row("2020-01-01T00:05:00+08:00", ""),
                weather_row("2020-01-01T00:05:00+08:00", "1.0"),
                weather_row("2020-01-01T00:15:00+08:00", "2.0"),
            ]
            write_weather_csv(path, rows)
            result = scan_archive(path, "rainfall", 2020, 5, "mm", FIELDS)
            summary = result["summary_rows"][0]
            self.assertEqual(result["row_count"], 4)
            self.assertEqual(summary["source_null_count"], 1)
            self.assertEqual(summary["duplicate_count"], 1)
            self.assertEqual(summary["conflicting_duplicate_count"], 1)
            self.assertEqual(summary["missing_record_count"], 1)
            self.assertEqual(summary["unique_timestamps"], 3)

    def test_streaming_qc_is_exact_for_unsorted_station_rows(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "unsorted_rain.csv"
            rows = [
                weather_row("2020-01-01T00:10:00+08:00", "2.0"),
                weather_row("2020-01-01T00:00:00+08:00", "0.0"),
                weather_row("2020-01-01T00:05:00+08:00", "1.0"),
                weather_row("2020-01-01T00:10:00+08:00", "2.0"),
            ]
            write_weather_csv(path, rows)
            result = scan_archive(path, "rainfall", 2020, 5, "mm", FIELDS)
            summary = result["summary_rows"][0]
            self.assertEqual(summary["unique_timestamps"], 3)
            self.assertEqual(summary["duplicate_count"], 1)
            self.assertEqual(summary["conflicting_duplicate_count"], 0)
            self.assertEqual(summary["missing_record_count"], 0)
            self.assertEqual(summary["out_of_order_count"], 1)

    def test_coordinate_and_name_versions_are_detected(self) -> None:
        versions = [
            MetadataVersion(
                "rainfall", "S1", "Old Name", "1.35", "103.82",
                datetime.fromisoformat("2020-01-01T00:00:00+08:00"),
                datetime.fromisoformat("2020-12-31T00:00:00+08:00"), 2,
            ),
            MetadataVersion(
                "rainfall", "S1", "New Name", "1.36", "103.83",
                datetime.fromisoformat("2021-01-01T00:00:00+08:00"),
                datetime.fromisoformat("2021-12-31T00:00:00+08:00"), 2,
            ),
        ]
        lifecycle, conflicts = build_lifecycle(versions)
        self.assertEqual(lifecycle[0]["coordinate_versions"], 2)
        self.assertEqual(lifecycle[0]["station_name_versions"], 2)
        self.assertTrue(all(row["multiple_coordinates_for_station"] for row in conflicts))

    def test_mapping_is_deterministic_and_never_performance_selected(self) -> None:
        versions = [
            MetadataVersion(
                "rainfall", "S1", "Station", "1.35", "103.82",
                datetime.fromisoformat("2020-01-01T00:00:00+08:00"),
                datetime.fromisoformat("2020-12-31T00:00:00+08:00"), 2,
            )
        ]
        lifecycle, conflicts = build_lifecycle(versions)
        first = build_mapping_review(lifecycle, conflicts, self.source_config)
        second = build_mapping_review(lifecycle, conflicts, self.source_config)
        self.assertEqual(first, second)
        self.assertFalse(first[0]["mapping_selected_from_model_performance"])

    def test_w2_cutoff_and_update_time_availability(self) -> None:
        issue = pd.Timestamp("2024-01-01T12:00:00+08:00")
        self.assertTrue(
            weather_record_available(
                issue,
                pd.Timestamp("2024-01-01T10:00:00+08:00"),
                pd.Timestamp("2024-01-01T11:59:00+08:00"),
            )
        )
        self.assertFalse(
            weather_record_available(
                issue,
                pd.Timestamp("2024-01-01T11:00:00+08:00"),
                pd.Timestamp("2024-01-01T11:05:00+08:00"),
            )
        )
        self.assertFalse(
            weather_record_available(
                issue,
                pd.Timestamp("2024-01-01T10:00:00+08:00"),
                pd.Timestamp("2024-01-01T12:01:00+08:00"),
            )
        )

    def test_final_holdout_remains_sealed_and_pm25_checksum_unchanged(self) -> None:
        digest = verify_pm25_controls(ROOT, self.source_config)
        self.assertEqual(
            digest, self.source_config["pm25_controls"]["immutable_raw_sha256"]
        )

    def test_completed_bulk_manifest_and_qc_outputs_reconcile(self) -> None:
        manifest = load_json(
            ROOT / "experiments/manifests/weather_bulk_download_manifest.json"
        )
        self.assertFalse(manifest["final_holdout_evaluated"])
        self.assertFalse(manifest["final_holdout_pm25_values_requested"])
        self.assertFalse(manifest["weather_model_training_performed"])
        self.assertFalse(manifest["weather_feature_generation_performed"])
        self.assertEqual(len(manifest["files"]), 40)
        for row in manifest["files"]:
            frozen_raw_path = row["raw_path"]
            resolved_path = resolve_manifest_weather_path(ROOT, frozen_raw_path)
            self.assertEqual(row["raw_path"], frozen_raw_path)
            self.assertIn(
                row["download_status"], {"completed", "skipped_validated"}
            )
            self.assertTrue(row["validation_status"].startswith("passed"))
            self.assertTrue(row["sha256"])
            self.assertTrue(resolved_path.is_file())
            self.assertEqual(resolved_path.stat().st_size, row["actual_size_bytes"])
            self.assertEqual(
                row["actual_record_count"], row["expected_record_count"]
            )
        qc = manifest["archive_qc"]
        self.assertTrue(qc["completed"])
        self.assertTrue(qc["repeated_weather_gate_ready"])
        self.assertEqual(qc["files_scanned"], 40)
        missingness = pd.read_csv(
            ROOT / "reports/tables/weather_archive_missingness.csv"
        )
        latency = pd.read_csv(
            ROOT / "reports/tables/weather_update_latency_distribution.csv"
        )
        self.assertEqual(int(missingness["record_count"].sum()), qc["qc_record_count"])
        self.assertEqual(int(latency["record_count"].sum()), qc["qc_record_count"])
        self.assertEqual(int(missingness["source_null_count"].sum()), 0)
        self.assertEqual(int(missingness["missing_timestamp_count"].sum()), 0)


if __name__ == "__main__":
    unittest.main()

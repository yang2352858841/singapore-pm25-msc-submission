"""Resumable, checksum-preserving acquisition of official weather archives."""

from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

SGT = ZoneInfo("Asia/Singapore")


@dataclass(frozen=True)
class ArchiveFile:
    """One approved annual source file."""

    variable: str
    year: int
    dataset_id: str
    dataset_name: str
    expected_size_bytes: int
    expected_record_count: int
    official_source_url: str
    initiate_url: str
    poll_url: str
    raw_path: str


def now_sgt() -> str:
    """Return a second-resolution Singapore-local timestamp."""
    return datetime.now(tz=SGT).isoformat(timespec="seconds")


def sha256_file(path: Path, chunk_bytes: int = 8 * 1024 * 1024) -> str:
    """Hash a file incrementally."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(chunk_bytes), b""):
            digest.update(block)
    return digest.hexdigest()


def write_json_atomic(path: Path, payload: dict[str, Any]) -> None:
    """Write JSON through a sibling temporary file and atomically replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    temporary.replace(path)


def load_json(path: Path) -> dict[str, Any]:
    """Load a JSON object."""
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"Expected a JSON object: {path}")
    return payload


def validate_scope_controls(config: dict[str, Any]) -> None:
    """Reject any configuration that broadens this acquisition-only phase."""
    controls = config.get("scope_controls", {})
    forbidden = (
        "weather_modelling_allowed",
        "weather_feature_generation_allowed",
        "shap_allowed",
        "streamlit_allowed",
        "final_pm25_holdout_access_allowed",
    )
    enabled = [name for name in forbidden if controls.get(name) is not False]
    if enabled:
        raise ValueError(f"Phase 3.3A scope controls must remain false: {enabled}")
    years = config.get("approved_years", {})
    if (int(years.get("start", 0)), int(years.get("end", 0))) != (2017, 2024):
        raise ValueError("Only the approved 2017-2024 archive window may be acquired")


def verify_pm25_controls(project_root: Path, source_config: dict[str, Any]) -> str:
    """Verify the sealed holdout flags and immutable raw checksum without parsing values."""
    controls = source_config["pm25_controls"]
    split_path = project_root / "experiments/manifests/phase2_chronological_splits.json"
    splits = load_json(split_path)
    if splits.get("split_version") != controls["active_split_version"]:
        raise ValueError("Active PM2.5 split version changed")
    if splits.get("final_holdout", {}).get("evaluated_in_phase2") is not False:
        raise ValueError("Final PM2.5 holdout is not sealed")
    if splits["final_holdout"]["start"] != controls["final_holdout_start"]:
        raise ValueError("Final PM2.5 holdout boundary changed")
    raw_path = project_root / controls["immutable_raw_path"]
    actual = sha256_file(raw_path)
    if actual != controls["immutable_raw_sha256"]:
        raise ValueError("Immutable PM2.5 checksum changed")
    return actual


def _collection_payload(path: Path) -> list[dict[str, Any]]:
    payload = load_json(path)
    datasets = payload.get("data", {}).get("datasetMetadata", [])
    if not isinstance(datasets, list) or not datasets:
        raise ValueError(f"Collection snapshot contains no dataset metadata: {path}")
    return datasets


def build_archive_plan(
    project_root: Path,
    config: dict[str, Any],
    source_config: dict[str, Any],
) -> list[ArchiveFile]:
    """Build the frozen variable-by-variable, year-by-year 2017-2024 plan."""
    validate_scope_controls(config)
    data_root = resolve_data_root(project_root, config)
    snapshot = project_root / config["collection_metadata_snapshot"]
    start = int(config["approved_years"]["start"])
    end = int(config["approved_years"]["end"])
    endpoints = source_config["official_endpoints"]
    plan: list[ArchiveFile] = []
    for variable in config["variable_order"]:
        variable_source = source_config["variables"][variable]
        collection_id = int(variable_source["historical_collection_id"])
        datasets = _collection_payload(snapshot / f"collection_{collection_id}_metadata.json")
        by_year: dict[int, dict[str, Any]] = {}
        for dataset in datasets:
            name = str(dataset.get("name", ""))
            for year in range(start, end + 1):
                if f"({year})" in name:
                    by_year[year] = dataset
        missing = [year for year in range(start, end + 1) if year not in by_year]
        if missing:
            raise ValueError(f"Frozen metadata lacks {variable} years: {missing}")
        for year in range(start, end + 1):
            dataset = by_year[year]
            dataset_id = str(dataset["datasetId"])
            sample_path = snapshot / f"dataset_{dataset_id}_first.json"
            sample = load_json(sample_path)
            expected_record_count = int(sample.get("result", {}).get("total", 0))
            if expected_record_count <= 0:
                raise ValueError(f"Frozen row-count sample is missing for {dataset_id}")
            raw_path = data_root / variable / f"{year}_{dataset_id}.csv"
            plan.append(
                ArchiveFile(
                    variable=variable,
                    year=year,
                    dataset_id=dataset_id,
                    dataset_name=str(dataset["name"]),
                    expected_size_bytes=int(dataset["datasetSize"]),
                    expected_record_count=expected_record_count,
                    official_source_url=f"https://data.gov.sg/datasets/{dataset_id}/view",
                    initiate_url=endpoints["dataset_download_initiate_template"].format(
                        dataset_id=dataset_id
                    ),
                    poll_url=endpoints["dataset_download_poll_template"].format(
                        dataset_id=dataset_id
                    ),
                    raw_path=str(raw_path),
                )
            )
    if len(plan) != 40:
        raise ValueError(f"Expected 40 approved annual files, found {len(plan)}")
    return plan


def resolve_data_root(project_root: Path, config: dict[str, Any]) -> Path:
    """Resolve a configured repository-relative or absolute data root."""
    configured = Path(str(config["data_root"]))
    return configured.resolve() if configured.is_absolute() else (project_root / configured).resolve()


def resolve_manifest_weather_path(
    project_root: Path, manifest_raw_path: str | Path
) -> Path:
    """Resolve a frozen weather-manifest path without changing its provenance.

    An existing absolute path is used as recorded. Otherwise, only the suffix
    beginning with ``data/raw/weather`` is rebased below ``project_root``.
    Missing, malformed, or escaping paths fail closed.
    """
    original = Path(manifest_raw_path)
    if original.is_absolute() and original.is_file():
        return original

    raw_parts = [
        part
        for part in str(manifest_raw_path).replace("\\", "/").split("/")
        if part not in {"", "."}
    ]
    suffix_index = next(
        (
            index
            for index in range(len(raw_parts) - 2)
            if [part.casefold() for part in raw_parts[index : index + 3]]
            == ["data", "raw", "weather"]
        ),
        None,
    )
    if suffix_index is None:
        raise ValueError(
            "Manifest raw_path has no data/raw/weather suffix: "
            f"{manifest_raw_path}"
        )

    repository_root = project_root.resolve()
    weather_root = (repository_root / "data" / "raw" / "weather").resolve()
    rebased = repository_root.joinpath(*raw_parts[suffix_index:]).resolve()
    if not rebased.is_relative_to(repository_root) or not rebased.is_relative_to(
        weather_root
    ):
        raise ValueError(
            "Rebased weather archive path escapes the repository weather root: "
            f"{manifest_raw_path}"
        )
    if not rebased.is_file():
        raise FileNotFoundError(f"Rebased manifest weather archive is missing: {rebased}")
    return rebased


def storage_preflight(data_root: Path, plan: list[ArchiveFile], config: dict[str, Any]) -> dict[str, Any]:
    """Estimate peak storage and enforce the configured remaining-free margin."""
    data_root.mkdir(parents=True, exist_ok=True)
    usage = shutil.disk_usage(data_root)
    source_bytes = sum(item.expected_size_bytes for item in plan)
    largest_file = max(item.expected_size_bytes for item in plan)
    storage = config["storage"]
    temporary_bytes = largest_file + int(float(storage["temporary_processing_gib"]) * 2**30)
    processed_bytes = int(float(storage["processed_output_gib"]) * 2**30)
    safety_bytes = int(source_bytes * float(storage["safety_margin_fraction"]))
    required_bytes = source_bytes + temporary_bytes + processed_bytes + safety_bytes
    minimum_remaining = int(float(storage["minimum_free_after_completion_gib"]) * 2**30)
    sufficient = usage.free >= required_bytes + minimum_remaining
    return {
        "data_root": str(data_root),
        "available_bytes": usage.free,
        "available_gib": round(usage.free / 2**30, 2),
        "expected_source_bytes": source_bytes,
        "expected_source_gib": round(source_bytes / 2**30, 2),
        "expected_temporary_bytes": temporary_bytes,
        "expected_temporary_gib": round(temporary_bytes / 2**30, 2),
        "expected_processed_bytes": processed_bytes,
        "expected_processed_gib": round(processed_bytes / 2**30, 2),
        "safety_margin_bytes": safety_bytes,
        "safety_margin_gib": round(safety_bytes / 2**30, 2),
        "estimated_required_bytes": required_bytes,
        "estimated_required_gib": round(required_bytes / 2**30, 2),
        "minimum_free_after_completion_gib": float(storage["minimum_free_after_completion_gib"]),
        "sufficient": sufficient,
    }


def git_ignore_check(project_root: Path, data_root: Path) -> bool:
    """Prove a representative raw weather file is ignored by Git."""
    try:
        candidate = data_root / "air_temperature" / "ignore_probe.csv.part"
        relative = candidate.relative_to(project_root)
    except ValueError:
        local_config = project_root / "configs/weather_bulk_ingestion.local.json"
        candidate = local_config
        relative = local_config.relative_to(project_root)
    result = subprocess.run(
        ["git", "check-ignore", "--no-index", "--quiet", str(relative)],
        cwd=project_root,
        check=False,
    )
    return result.returncode == 0


def validate_csv_schema(path: Path, required_columns: list[str]) -> list[str]:
    """Read only the header and first data row to validate a downloaded CSV."""
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        fields = [str(field).strip() for field in (reader.fieldnames or [])]
        missing = [column for column in required_columns if column not in fields]
        if missing:
            raise ValueError(f"CSV schema missing required columns: {missing}")
        try:
            first = next(reader)
        except StopIteration as error:
            raise ValueError("CSV contains a header but no records") from error
        if not first.get("timestamp") or not first.get("station_id"):
            raise ValueError("First CSV record lacks timestamp or station_id")
    return fields


def csv_record_count(path: Path, chunk_bytes: int = 8 * 1024 * 1024) -> int:
    """Count CSV data records from line terminators without loading records into memory."""
    newline_count = 0
    last_byte = b""
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(chunk_bytes), b""):
            newline_count += block.count(b"\n")
            last_byte = block[-1:]
    line_count = newline_count if last_byte == b"\n" else newline_count + 1
    return max(0, line_count - 1)


def initial_manifest(plan: list[ArchiveFile], preflight: dict[str, Any], pm25_sha256: str) -> dict[str, Any]:
    """Create a machine-readable acquisition ledger before any bulk bytes are fetched."""
    files = []
    for item in plan:
        row = asdict(item)
        row.update(
            {
                "actual_size_bytes": None,
                "actual_record_count": None,
                "expected_size_match": None,
                "retrieval_start_time_sgt": None,
                "retrieval_completion_time_sgt": None,
                "sha256": None,
                "download_status": "planned",
                "retry_count": 0,
                "validation_status": "not_started",
                "schema": [],
                "resume_from_bytes": 0,
                "error": None,
            }
        )
        files.append(row)
    return {
        "manifest_version": "phase3_3a_weather_bulk_download_v1",
        "created_at_sgt": now_sgt(),
        "updated_at_sgt": now_sgt(),
        "approved_period": {"start": 2017, "end": 2024},
        "processing_order": ["air_temperature", "relative_humidity", "rainfall", "wind_speed", "wind_direction"],
        "storage_preflight": preflight,
        "git_ignore_protection_passed": True,
        "resume_strategy": "Sequential variable/year; retain .part; resume with HTTP Range when supported; restart only the current partial when Range is unsupported; validate size/schema/SHA-256 before atomic rename; skip validated final files.",
        "final_holdout_evaluated": False,
        "final_holdout_pm25_values_requested": False,
        "raw_pm25_sha256_before": pm25_sha256,
        "raw_pm25_sha256_after": pm25_sha256,
        "weather_model_training_performed": False,
        "weather_feature_generation_performed": False,
        "shap_performed": False,
        "streamlit_work_performed": False,
        "files": files,
    }


def merge_manifest(existing: dict[str, Any], fresh: dict[str, Any]) -> dict[str, Any]:
    """Preserve completed/resumable file state while refreshing the frozen plan."""
    old = {row["dataset_id"]: row for row in existing.get("files", [])}
    for row in fresh["files"]:
        previous = old.get(row["dataset_id"])
        if previous:
            for key in row:
                if key not in {"expected_size_bytes", "raw_path", "official_source_url", "initiate_url", "poll_url"}:
                    row[key] = previous.get(key, row[key])
    fresh["created_at_sgt"] = existing.get("created_at_sgt", fresh["created_at_sgt"])
    return fresh


def _request_json(url: str, config: dict[str, Any]) -> dict[str, Any]:
    headers = {"Accept": "application/json", "User-Agent": "pm25-weather-bulk/1.0"}
    key_name = config["download"].get("api_key_environment_variable")
    if key_name and os.environ.get(key_name):
        headers["x-api-key"] = os.environ[key_name]
    request = urllib.request.Request(url, headers=headers, method="GET")
    with urllib.request.urlopen(
        request, timeout=int(config["download"]["request_timeout_seconds"])
    ) as response:
        return json.loads(response.read().decode("utf-8"))


def obtain_download_url(row: dict[str, Any], config: dict[str, Any]) -> str:
    """Initiate an official export and poll until its temporary URL is ready."""
    _request_json(row["initiate_url"], config)
    for _ in range(int(config["download"]["poll_attempts"])):
        payload = _request_json(row["poll_url"], config)
        data = payload.get("data", {})
        url = data.get("url") if isinstance(data, dict) else None
        if url:
            return str(url)
        status = str(data.get("status", "")) if isinstance(data, dict) else ""
        if status.lower() in {"failed", "error"}:
            raise RuntimeError(f"Official export failed: {payload}")
        time.sleep(int(config["download"]["poll_interval_seconds"]))
    raise TimeoutError(f"Official export did not become ready: {row['dataset_id']}")


def stream_download(url: str, part_path: Path, config: dict[str, Any]) -> int:
    """Download to `.part`, resuming by byte range when the signed URL supports it."""
    existing = part_path.stat().st_size if part_path.exists() else 0
    headers = {"Accept": "text/csv,*/*", "User-Agent": "pm25-weather-bulk/1.0"}
    if existing:
        headers["Range"] = f"bytes={existing}-"
    request = urllib.request.Request(url, headers=headers, method="GET")
    timeout = int(config["download"]["request_timeout_seconds"])
    try:
        response_context = urllib.request.urlopen(request, timeout=timeout)
    except urllib.error.HTTPError as error:
        content_range = error.headers.get("Content-Range", "") if error.headers else ""
        match = re.fullmatch(r"bytes \*/(\d+)", content_range.strip())
        if error.code == 416 and existing:
            if match and int(match.group(1)) != existing:
                raise
            return existing
        raise
    with response_context as response:
        status = int(getattr(response, "status", response.getcode()))
        append = bool(existing and status == 206)
        mode = "ab" if append else "wb"
        with part_path.open(mode) as handle:
            while True:
                block = response.read(int(config["download"]["chunk_bytes"]))
                if not block:
                    break
                handle.write(block)
            handle.flush()
            os.fsync(handle.fileno())
    return existing if append else 0


def validate_existing_final(row: dict[str, Any], required_columns: list[str]) -> bool:
    """Return whether a final path still matches its completed ledger entry."""
    path = Path(row["raw_path"])
    if not path.is_file() or row.get("download_status") not in {"completed", "skipped_validated"}:
        return False
    if path.stat().st_size != row.get("actual_size_bytes"):
        return False
    if not row.get("sha256") or sha256_file(path) != row["sha256"]:
        return False
    validate_csv_schema(path, required_columns)
    return True


def download_one(row: dict[str, Any], config: dict[str, Any]) -> None:
    """Acquire, validate and atomically finalize one approved archive."""
    final_path = Path(row["raw_path"])
    final_path.parent.mkdir(parents=True, exist_ok=True)
    part_path = final_path.with_suffix(final_path.suffix + ".part")
    if validate_existing_final(row, config["required_columns"]):
        row["download_status"] = "skipped_validated"
        return
    if final_path.exists():
        raise FileExistsError(f"Refusing to overwrite unverified final archive: {final_path}")
    row["retrieval_start_time_sgt"] = row.get("retrieval_start_time_sgt") or now_sgt()
    row["download_status"] = "downloading"
    attempts = int(config["download"]["max_retries"])
    last_error: Exception | None = None
    for attempt in range(attempts):
        try:
            row["resume_from_bytes"] = part_path.stat().st_size if part_path.exists() else 0
            download_url = obtain_download_url(row, config)
            stream_download(download_url, part_path, config)
            actual_size = part_path.stat().st_size
            schema = validate_csv_schema(part_path, config["required_columns"])
            actual_record_count = csv_record_count(part_path)
            if actual_record_count != int(row["expected_record_count"]):
                raise ValueError(
                    f"Record-count mismatch: expected {row['expected_record_count']}, "
                    f"got {actual_record_count}"
                )
            checksum = sha256_file(part_path)
            part_path.replace(final_path)
            expected_size_match = actual_size == int(row["expected_size_bytes"])
            row.update(
                {
                    "actual_size_bytes": actual_size,
                    "actual_record_count": actual_record_count,
                    "retrieval_completion_time_sgt": now_sgt(),
                    "sha256": checksum,
                    "download_status": "completed",
                    "validation_status": (
                        "passed"
                        if expected_size_match
                        else "passed_with_metadata_size_difference"
                    ),
                    "expected_size_match": expected_size_match,
                    "schema": schema,
                    "error": None,
                }
            )
            return
        except (OSError, ValueError, TimeoutError, urllib.error.URLError) as error:
            last_error = error
            row["retry_count"] = int(row.get("retry_count") or 0) + 1
            row["download_status"] = "retry_pending" if attempt + 1 < attempts else "failed"
            row["validation_status"] = "failed"
            row["error"] = f"{type(error).__name__}: {error}"
            if attempt + 1 < attempts:
                time.sleep(int(config["download"]["retry_backoff_seconds"]) * (attempt + 1))
    raise RuntimeError(f"Download failed after {attempts} attempts: {last_error}")

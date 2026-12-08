"""Benchmark the verified FG0 strict-replay runtime for D3A feasibility.

This script measures deployment behavior only. It never fits a model, reads
target truth, or opens the final holdout. The existing runtime remains the
single forecast implementation.
"""

from __future__ import annotations

import argparse
import csv
import ctypes
import hashlib
import importlib.metadata
import json
import os
import platform
import statistics
import subprocess
import sys
import sysconfig
import threading
import time
from dataclasses import replace
from pathlib import Path
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

DEFAULT_ISSUE_TIME = "2024-10-15T14:00:00+08:00"
DEFAULT_COLD_RUNS = 15
DEFAULT_WARM_RUNS = 50
DEFAULT_WARMUPS = 3


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Measure the existing strict FG0 replay runtime without training or conversion."
    )
    parser.add_argument("--issue-time", default=DEFAULT_ISSUE_TIME)
    parser.add_argument("--cold-runs", type=int, default=DEFAULT_COLD_RUNS)
    parser.add_argument("--warm-runs", type=int, default=DEFAULT_WARM_RUNS)
    parser.add_argument("--warmups", type=int, default=DEFAULT_WARMUPS)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / "reports" / "tables",
    )
    parser.add_argument(
        "--worker",
        choices=("bare", "cold", "warm"),
        help=argparse.SUPPRESS,
    )
    return parser.parse_args()


def current_rss_bytes() -> int | None:
    """Return current process resident memory without an extra dependency."""
    if sys.platform == "win32":
        class ProcessMemoryCounters(ctypes.Structure):
            _fields_ = [
                ("cb", ctypes.c_ulong),
                ("PageFaultCount", ctypes.c_ulong),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        counters = ProcessMemoryCounters()
        counters.cb = ctypes.sizeof(counters)
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        psapi = ctypes.WinDLL("psapi", use_last_error=True)
        kernel32.GetCurrentProcess.restype = ctypes.c_void_p
        psapi.GetProcessMemoryInfo.argtypes = (
            ctypes.c_void_p,
            ctypes.POINTER(ProcessMemoryCounters),
            ctypes.c_ulong,
        )
        psapi.GetProcessMemoryInfo.restype = ctypes.c_int
        handle = kernel32.GetCurrentProcess()
        success = psapi.GetProcessMemoryInfo(
            handle,
            ctypes.byref(counters),
            counters.cb,
        )
        if not success:
            return None
        return int(counters.WorkingSetSize)

    status = Path("/proc/self/status")
    if status.is_file():
        for line in status.read_text(encoding="utf-8").splitlines():
            if line.startswith("VmRSS:"):
                return int(line.split()[1]) * 1024
    return None


class PeakRssSampler:
    """Poll process RSS during one request."""

    def __init__(self, interval_seconds: float = 0.002) -> None:
        self.interval_seconds = interval_seconds
        self.peak_bytes = current_rss_bytes() or 0
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def _run(self) -> None:
        while not self._stop.is_set():
            value = current_rss_bytes()
            if value is not None:
                self.peak_bytes = max(self.peak_bytes, value)
            self._stop.wait(self.interval_seconds)

    def __enter__(self) -> PeakRssSampler:
        self._thread.start()
        return self

    def __exit__(self, *_: object) -> None:
        self._stop.set()
        self._thread.join()
        value = current_rss_bytes()
        if value is not None:
            self.peak_bytes = max(self.peak_bytes, value)


class TimedBooster:
    """Transparent prediction timer around an already verified booster."""

    def __init__(self, booster: Any, timings: dict[str, float]) -> None:
        self._booster = booster
        self._timings = timings

    def predict(self, *args: Any, **kwargs: Any) -> Any:
        started = time.perf_counter_ns()
        result = self._booster.predict(*args, **kwargs)
        self._timings["booster_predict_ms"] += (time.perf_counter_ns() - started) / 1e6
        return result

    def __getattr__(self, name: str) -> Any:
        return getattr(self._booster, name)


def _profile_one_request(runtime: Any, request_type: Any, issue_time: str) -> dict[str, Any]:
    timings = {
        "model_load_ms": 0.0,
        "history_load_ms": 0.0,
        "feature_build_ms": 0.0,
        "dmatrix_build_ms": 0.0,
        "booster_predict_ms": 0.0,
    }
    memory: dict[str, int | None] = {
        "rss_before_model_load_bytes": None,
        "rss_after_model_load_bytes": None,
    }
    original_model_load = runtime.load_verified_model_pack
    original_history_load = runtime.load_issue_history_wide
    original_feature_build = runtime.build_issue_feature_rows
    original_dmatrix = runtime.xgb.DMatrix

    def timed_model_load(*args: Any, **kwargs: Any) -> Any:
        memory["rss_before_model_load_bytes"] = current_rss_bytes()
        started = time.perf_counter_ns()
        pack = original_model_load(*args, **kwargs)
        timings["model_load_ms"] += (time.perf_counter_ns() - started) / 1e6
        memory["rss_after_model_load_bytes"] = current_rss_bytes()
        wrapped = {
            horizon: TimedBooster(booster, timings)
            for horizon, booster in pack.boosters.items()
        }
        return replace(pack, boosters=wrapped)

    def timed_history_load(*args: Any, **kwargs: Any) -> Any:
        started = time.perf_counter_ns()
        result = original_history_load(*args, **kwargs)
        timings["history_load_ms"] += (time.perf_counter_ns() - started) / 1e6
        return result

    def timed_feature_build(*args: Any, **kwargs: Any) -> Any:
        started = time.perf_counter_ns()
        result = original_feature_build(*args, **kwargs)
        timings["feature_build_ms"] += (time.perf_counter_ns() - started) / 1e6
        return result

    def timed_dmatrix(*args: Any, **kwargs: Any) -> Any:
        started = time.perf_counter_ns()
        result = original_dmatrix(*args, **kwargs)
        timings["dmatrix_build_ms"] += (time.perf_counter_ns() - started) / 1e6
        return result

    request = request_type(issue_time=issue_time, model_family="XGBOOST")
    rss_before_request = current_rss_bytes()
    cpu_started = time.process_time_ns()
    wall_started = time.perf_counter_ns()
    with PeakRssSampler() as sampler:
        with (
            mock.patch.object(runtime, "load_verified_model_pack", timed_model_load),
            mock.patch.object(runtime, "load_issue_history_wide", timed_history_load),
            mock.patch.object(runtime, "build_issue_feature_rows", timed_feature_build),
            mock.patch.object(runtime.xgb, "DMatrix", timed_dmatrix),
        ):
            result = runtime.forecast_strict_replay(request, root=ROOT)
    total_ms = (time.perf_counter_ns() - wall_started) / 1e6
    cpu_ms = (time.process_time_ns() - cpu_started) / 1e6
    inference_ms = timings["dmatrix_build_ms"] + timings["booster_predict_ms"]
    feature_construction_ms = timings["history_load_ms"] + timings["feature_build_ms"]
    measured_ms = timings["model_load_ms"] + feature_construction_ms + inference_ms
    prediction_payload = [
        [point.region, point.horizon_hours, point.predicted_pm25_ugm3]
        for point in result.forecasts
    ]
    prediction_sha256 = hashlib.sha256(
        json.dumps(prediction_payload, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    before_load = memory["rss_before_model_load_bytes"]
    after_load = memory["rss_after_model_load_bytes"]
    return {
        "request_total_ms": total_ms,
        "process_cpu_ms": cpu_ms,
        "effective_single_core_cpu_percent": (cpu_ms / total_ms * 100.0) if total_ms else 0.0,
        **timings,
        "feature_construction_ms": feature_construction_ms,
        "inference_ms": inference_ms,
        "other_request_ms": max(0.0, total_ms - measured_ms),
        "rss_before_request_bytes": rss_before_request,
        **memory,
        "model_load_rss_delta_bytes": (
            after_load - before_load
            if before_load is not None and after_load is not None
            else None
        ),
        "peak_rss_during_request_bytes": sampler.peak_bytes or None,
        "rss_after_request_bytes": current_rss_bytes(),
        "result_id": result.result_id,
        "prediction_sha256": prediction_sha256,
        "forecast_status": result.status,
        "final_holdout_accessed_by_runtime": (
            result.provenance.final_holdout_accessed_by_runtime
        ),
    }


def _worker_payload(args: argparse.Namespace) -> dict[str, Any]:
    if args.worker == "bare":
        return {"bare_python_worker_rss_bytes": current_rss_bytes()}

    import_started = time.perf_counter_ns()
    from pm25_forecasting.forecasting import runtime
    from pm25_forecasting.forecasting.contracts import ForecastRequest

    runtime_import_ms = (time.perf_counter_ns() - import_started) / 1e6
    if args.worker == "cold":
        profile = _profile_one_request(runtime, ForecastRequest, args.issue_time)
        return {"runtime_import_ms": runtime_import_ms, "profiles": [profile]}

    for _ in range(args.warmups):
        _profile_one_request(runtime, ForecastRequest, args.issue_time)
    profiles = [
        _profile_one_request(runtime, ForecastRequest, args.issue_time)
        for _ in range(args.warm_runs)
    ]
    return {
        "runtime_import_ms": runtime_import_ms,
        "profiles": profiles,
        "warm_steady_state_rss_bytes": current_rss_bytes(),
    }


def _run_worker(
    mode: str,
    *,
    issue_time: str,
    warm_runs: int,
    warmups: int,
) -> tuple[dict[str, Any], float]:
    command = [
        sys.executable,
        str(Path(__file__).resolve()),
        "--worker",
        mode,
        "--issue-time",
        issue_time,
        "--warm-runs",
        str(warm_runs),
        "--warmups",
        str(warmups),
    ]
    started = time.perf_counter_ns()
    completed = subprocess.run(
        command,
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    elapsed_ms = (time.perf_counter_ns() - started) / 1e6
    return json.loads(completed.stdout), elapsed_ms


def _percentile(values: list[float], proportion: float) -> float:
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    position = (len(ordered) - 1) * proportion
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = position - lower
    return ordered[lower] + (ordered[upper] - ordered[lower]) * fraction


def _summary(values: list[float]) -> dict[str, float | int]:
    return {
        "sample_count": len(values),
        "mean": statistics.fmean(values),
        "median": statistics.median(values),
        "p95": _percentile(values, 0.95),
        "standard_deviation": statistics.stdev(values) if len(values) > 1 else 0.0,
        "minimum": min(values),
        "maximum": max(values),
    }


def _metric_row(
    phase: str,
    metric: str,
    values: list[float],
    unit: str,
    definition: str,
) -> dict[str, Any]:
    return {
        "phase": phase,
        "metric": metric,
        **_summary(values),
        "unit": unit,
        "definition": definition,
    }


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        raise ValueError(f"Cannot write an empty benchmark table: {path}")
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _installed_distribution_bytes(name: str) -> tuple[str | None, int | None]:
    try:
        distribution = importlib.metadata.distribution(name)
    except importlib.metadata.PackageNotFoundError:
        return None, None
    total = 0
    for entry in distribution.files or []:
        path = Path(distribution.locate_file(entry))
        try:
            if path.is_file():
                total += path.stat().st_size
        except OSError:
            continue
    return distribution.version, total


def _directory_size_bytes(path: Path, *, exclude: Path | None = None) -> int | None:
    """Measure a directory tree while optionally excluding one subtree."""
    if not path.is_dir():
        return None
    total = 0
    try:
        for entry in path.rglob("*"):
            if exclude is not None and (entry == exclude or entry.is_relative_to(exclude)):
                continue
            if entry.is_file():
                total += entry.stat().st_size
    except OSError:
        return None
    return total


def _total_physical_memory_bytes() -> int | None:
    if sys.platform == "win32":
        class MemoryStatusEx(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        status = MemoryStatusEx()
        status.dwLength = ctypes.sizeof(status)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return int(status.ullTotalPhys)
        return None
    if hasattr(os, "sysconf"):
        try:
            return int(os.sysconf("SC_PAGE_SIZE")) * int(os.sysconf("SC_PHYS_PAGES"))
        except (OSError, ValueError):
            return None
    return None


def _dependency_rows() -> list[dict[str, Any]]:
    definitions = [
        ("numpy", True, True, "Direct current FG0 array and float32 dependency"),
        ("pandas", True, True, "Direct current CSV, timestamp, rolling-feature dependency"),
        ("xgboost", True, True, "Direct UBJ loading, DMatrix, and prediction dependency"),
        ("scipy", False, False, "Installed transitive requirement of XGBoost; not imported directly"),
        ("scikit-learn", False, False, "Research/training only for the current FG0 inference path"),
        ("streamlit", False, False, "Dashboard only; not required for headless edge inference"),
        ("shap", False, False, "Research explainability only"),
        ("matplotlib", False, False, "Research plotting only"),
        ("joblib", False, False, "Not used by the UBJ strict-replay loader"),
        ("paho-mqtt", False, False, "Optional only when the edge endpoint uses MQTT"),
    ]
    rows: list[dict[str, Any]] = []
    for package, directly_imported, minimal_direct, role in definitions:
        version, size = _installed_distribution_bytes(package)
        rows.append(
            {
                "package": package,
                "installed_version": version or "NOT_INSTALLED",
                "directly_imported_by_current_fg0_runtime": directly_imported,
                "candidate_minimal_edge_direct_dependency": minimal_direct,
                "host_installed_bytes": size,
                "host_installed_mib": None if size is None else size / (1024**2),
                "role": role,
            }
        )
    return rows


def _model_footprint_rows() -> list[dict[str, Any]]:
    from pm25_forecasting.config import load_json_config
    from pm25_forecasting.forecasting import runtime

    config = load_json_config(ROOT / runtime.DEFAULT_CONFIG)
    pack = runtime.load_verified_model_pack(ROOT, config)
    rows: list[dict[str, Any]] = []
    booster_total = 0
    tree_total = 0
    for horizon in runtime.EXPECTED_HORIZONS:
        metadata_row = pack.horizon_metadata[horizon]
        path = pack.pack_path / config["model_pack"]["expected_filename_by_horizon"][str(horizon)]
        size = path.stat().st_size
        tree_count = len(pack.boosters[horizon].get_dump())
        booster_total += size
        tree_total += tree_count
        rows.append(
            {
                "component": "booster",
                "horizon_hours": horizon,
                "path": str(path.relative_to(ROOT)).replace("\\", "/"),
                "artifact_bytes": size,
                "artifact_kib": size / 1024,
                "artifact_mib": size / (1024**2),
                "sha256": pack.artifact_hashes[horizon],
                "tree_count": tree_count,
                "boosted_rounds": pack.boosters[horizon].num_boosted_rounds(),
                "feature_count": pack.boosters[horizon].num_features(),
                "objective": metadata_row["model_configuration"]["objective"],
                "tree_method": metadata_row["model_configuration"]["tree_method"],
                "max_depth": metadata_row["hyperparameters"]["max_depth"],
                "learning_rate": metadata_row["hyperparameters"]["learning_rate"],
                "n_jobs": metadata_row["model_configuration"]["n_jobs"],
            }
        )
    manifest_path = pack.pack_path / config["model_pack"]["manifest"]
    directory_total = sum(path.stat().st_size for path in pack.pack_path.iterdir() if path.is_file())
    rows.extend(
        [
            {
                "component": "boosters_total",
                "horizon_hours": "ALL",
                "path": str(pack.pack_path.relative_to(ROOT)).replace("\\", "/"),
                "artifact_bytes": booster_total,
                "artifact_kib": booster_total / 1024,
                "artifact_mib": booster_total / (1024**2),
                "sha256": "",
                "tree_count": tree_total,
                "boosted_rounds": sum(
                    pack.boosters[horizon].num_boosted_rounds()
                    for horizon in runtime.EXPECTED_HORIZONS
                ),
                "feature_count": pack.manifest["feature_count"],
                "objective": "reg:squarederror",
                "tree_method": "hist",
                "max_depth": 5,
                "learning_rate": 0.08,
                "n_jobs": 1,
            },
            {
                "component": "pack_directory_total_including_manifest",
                "horizon_hours": "ALL",
                "path": str(pack.pack_path.relative_to(ROOT)).replace("\\", "/"),
                "artifact_bytes": directory_total,
                "artifact_kib": directory_total / 1024,
                "artifact_mib": directory_total / (1024**2),
                "sha256": "",
                "tree_count": tree_total,
                "boosted_rounds": sum(
                    pack.boosters[horizon].num_boosted_rounds()
                    for horizon in runtime.EXPECTED_HORIZONS
                ),
                "feature_count": pack.manifest["feature_count"],
                "objective": "reg:squarederror",
                "tree_method": "hist",
                "max_depth": 5,
                "learning_rate": 0.08,
                "n_jobs": 1,
            },
            {
                "component": "manifest",
                "horizon_hours": "N/A",
                "path": str(manifest_path.relative_to(ROOT)).replace("\\", "/"),
                "artifact_bytes": manifest_path.stat().st_size,
                "artifact_kib": manifest_path.stat().st_size / 1024,
                "artifact_mib": manifest_path.stat().st_size / (1024**2),
                "sha256": "",
                "tree_count": "",
                "boosted_rounds": "",
                "feature_count": pack.manifest["feature_count"],
                "objective": "",
                "tree_method": "",
                "max_depth": "",
                "learning_rate": "",
                "n_jobs": "",
            },
        ]
    )
    return rows


def _environment_record(args: argparse.Namespace, prediction_sha256: str) -> dict[str, Any]:
    packages = {}
    for package in ("numpy", "pandas", "scipy", "xgboost"):
        try:
            packages[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            packages[package] = None
    virtual_environment = Path(sys.prefix)
    site_packages = Path(sysconfig.get_path("purelib"))
    base_python = Path(sys.base_prefix)
    base_site_packages = base_python / "Lib" / "site-packages"
    return {
        "benchmark_version": "d3a_edge_inference_feasibility_v0",
        "measured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "issue_time": args.issue_time,
        "cold_runs": args.cold_runs,
        "warm_runs": args.warm_runs,
        "warmup_runs": args.warmups,
        "python_version": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "python_executable": sys.executable,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor() or os.environ.get("PROCESSOR_IDENTIFIER", ""),
        "logical_cpu_count": os.cpu_count(),
        "total_physical_memory_bytes": _total_physical_memory_bytes(),
        "virtual_environment_bytes": _directory_size_bytes(virtual_environment),
        "virtual_environment_site_packages_bytes": _directory_size_bytes(site_packages),
        "base_python_excluding_site_packages_bytes": _directory_size_bytes(
            base_python,
            exclude=base_site_packages,
        ),
        "packages": packages,
        "prediction_sha256_all_runs": prediction_sha256,
        "final_holdout_accessed": False,
        "model_training_or_conversion_performed": False,
        "measurement_note": (
            "Host-side Windows measurement of the unchanged native strict-replay runtime; "
            "not an SBC benchmark and not forecasting-accuracy evidence."
        ),
    }


def _controller(args: argparse.Namespace) -> None:
    if args.cold_runs < 2 or args.warm_runs < 2 or args.warmups < 0:
        raise ValueError("Use at least two cold and warm samples; warmups cannot be negative")

    bare_worker_rss_mib: list[float] = []
    bare_worker_complete_ms: list[float] = []
    for _ in range(args.cold_runs):
        payload, complete_ms = _run_worker(
            "bare",
            issue_time=args.issue_time,
            warm_runs=args.warm_runs,
            warmups=args.warmups,
        )
        rss_bytes = payload["bare_python_worker_rss_bytes"]
        if rss_bytes is not None:
            bare_worker_rss_mib.append(float(rss_bytes) / (1024**2))
        bare_worker_complete_ms.append(complete_ms)

    cold_profiles: list[dict[str, Any]] = []
    cold_complete_ms: list[float] = []
    cold_import_ms: list[float] = []
    cold_startup_overhead_ms: list[float] = []
    for _ in range(args.cold_runs):
        payload, complete_ms = _run_worker(
            "cold",
            issue_time=args.issue_time,
            warm_runs=args.warm_runs,
            warmups=args.warmups,
        )
        profile = payload["profiles"][0]
        cold_profiles.append(profile)
        cold_complete_ms.append(complete_ms)
        cold_import_ms.append(float(payload["runtime_import_ms"]))
        cold_startup_overhead_ms.append(max(0.0, complete_ms - profile["request_total_ms"]))

    warm_payload, warm_process_complete_ms = _run_worker(
        "warm",
        issue_time=args.issue_time,
        warm_runs=args.warm_runs,
        warmups=args.warmups,
    )
    warm_profiles = warm_payload["profiles"]
    all_profiles = [*cold_profiles, *warm_profiles]
    prediction_hashes = {row["prediction_sha256"] for row in all_profiles}
    result_ids = {row["result_id"] for row in all_profiles}
    if len(prediction_hashes) != 1 or len(result_ids) != 1:
        raise ValueError("Benchmark requests did not reproduce one deterministic ForecastResult")
    if any(row["forecast_status"] != "SUCCESS" for row in all_profiles):
        raise ValueError("At least one benchmark forecast did not succeed")
    if any(row["final_holdout_accessed_by_runtime"] for row in all_profiles):
        raise ValueError("Benchmark runtime reported final-holdout access")

    summary_rows = [
        _metric_row(
            "bare_python_worker",
            "resident_set_size",
            bare_worker_rss_mib,
            "MiB",
            "Fresh benchmark worker RSS before NumPy, pandas, XGBoost, or project-runtime imports",
        ),
        _metric_row(
            "bare_python_worker",
            "process_complete_latency",
            bare_worker_complete_ms,
            "ms",
            "Parent-observed lifetime of a fresh Python benchmark worker without scientific imports",
        ),
        _metric_row(
            "cold_process",
            "cold_process_complete_latency",
            cold_complete_ms,
            "ms",
            "Parent-observed fresh-process launch through completed ForecastResult and worker exit",
        ),
        _metric_row(
            "cold_process",
            "cold_startup_overhead",
            cold_startup_overhead_ms,
            "ms",
            "Fresh-process complete latency minus in-worker request latency; includes interpreter, imports, and IPC",
        ),
        _metric_row(
            "cold_process",
            "runtime_import_latency",
            cold_import_ms,
            "ms",
            "In-worker import of current forecasting runtime and request contract",
        ),
        _metric_row(
            "cold_process",
            "cold_first_request_latency",
            [row["request_total_ms"] for row in cold_profiles],
            "ms",
            "First ForecastResult request inside each fresh imported process",
        ),
    ]
    warm_metric_definitions = {
        "request_total_ms": "Complete ForecastResult call in a warm Python process; current runtime still revalidates and reloads models",
        "model_load_ms": "Manifest/feature-contract validation, model checksums, and three native booster loads",
        "history_load_ms": "Bounded development CSV read through t-1 and retention of the final 168 hours",
        "feature_build_ms": "Existing authoritative five-region FG0 feature construction",
        "feature_construction_ms": "History load plus FG0 feature construction",
        "dmatrix_build_ms": "Three five-by-96 DMatrix constructions",
        "booster_predict_ms": "Three native booster prediction calls",
        "inference_ms": "DMatrix construction plus booster prediction",
        "other_request_ms": "Configuration, validation, result assembly, and uninstrumented request work",
        "process_cpu_ms": "Process CPU time consumed by one complete request",
        "effective_single_core_cpu_percent": "Process CPU time divided by wall time; 100 percent approximates one fully used core",
    }
    for metric, definition in warm_metric_definitions.items():
        unit = "percent" if metric.endswith("percent") else "ms"
        summary_rows.append(
            _metric_row(
                "warm_process",
                metric.removesuffix("_ms"),
                [float(row[metric]) for row in warm_profiles],
                unit,
                definition,
            )
        )
    memory_metrics = {
        "rss_before_model_load_bytes": "RSS immediately before each model-pack load in the warm process",
        "rss_after_model_load_bytes": "RSS immediately after three verified boosters are loaded",
        "model_load_rss_delta_bytes": "Observed RSS change across model-pack validation and three booster loads",
        "peak_rss_during_request_bytes": "Peak sampled RSS during one complete request",
        "rss_after_request_bytes": "RSS after each complete warm request",
    }
    for metric, definition in memory_metrics.items():
        values = [float(row[metric]) / (1024**2) for row in warm_profiles if row[metric] is not None]
        summary_rows.append(_metric_row("warm_process", metric, values, "MiB", definition))
    summary_rows.append(
        _metric_row(
            "warm_process",
            "warm_steady_state_rss",
            [float(warm_payload["warm_steady_state_rss_bytes"]) / (1024**2)],
            "MiB",
            "Process RSS after warmups and all measured requests",
        )
    )
    summary_rows.append(
        _metric_row(
            "warm_process",
            "warm_worker_process_complete_latency",
            [warm_process_complete_ms],
            "ms",
            "Parent-observed lifetime of the warm worker including warmups and measured requests",
        )
    )

    sample_rows: list[dict[str, Any]] = []
    for phase, profiles in (("cold_first_request", cold_profiles), ("warm_request", warm_profiles)):
        for index, profile in enumerate(profiles, start=1):
            sample_rows.append({"phase": phase, "sample_index": index, **profile})

    output_dir = args.output_dir.resolve()
    _write_csv(output_dir / "d3a_host_runtime_benchmark.csv", summary_rows)
    _write_csv(output_dir / "d3a_host_runtime_samples.csv", sample_rows)
    _write_csv(output_dir / "d3a_model_footprint.csv", _model_footprint_rows())
    _write_csv(output_dir / "d3a_dependency_audit.csv", _dependency_rows())
    environment = _environment_record(args, next(iter(prediction_hashes)))
    (output_dir / "d3a_host_environment.json").write_text(
        json.dumps(environment, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(environment, indent=2, ensure_ascii=False))


def main() -> int:
    args = parse_args()
    try:
        if args.worker:
            print(json.dumps(_worker_payload(args), separators=(",", ":")))
        else:
            _controller(args)
    except (FileNotFoundError, ValueError, subprocess.CalledProcessError) as error:
        print(f"D3A BENCHMARK ERROR: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

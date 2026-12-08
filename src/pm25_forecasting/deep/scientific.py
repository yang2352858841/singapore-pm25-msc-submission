"""Fail-closed scientific TCN execution boundary for Phase 5B-P1.6B.

Importing this module cannot load observational data or start training.  The
CLI must first validate the immutable plan, environment, disk, budget, run
state, and exact plan-bound acknowledgement.  Bounded data certification runs in both dry-run and launch. Model and
training imports remain inside :class:`ScientificTCNExecutor`.
"""

from __future__ import annotations

import argparse
import functools
import hashlib
import json
import logging
import os
import platform
import sqlite3
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from pm25_forecasting.deep.orchestration import (
    BudgetPolicy,
    DiskPolicy,
    LedgerStateError,
    LongRunOrchestrator,
    PlanMismatchError,
    ResourceConditionError,
    RunLayout,
    atomic_write_json,
    build_tcn_fit_plan,
    canonical_hash,
    collect_runtime_provenance,
    current_rss_bytes,
    directory_size,
    load_amended_protocol,
    load_split_manifest,
    read_json,
    sha256_file,
    validate_checkpoint_bundle,
    validate_tcn_fit_plan,
)

LOG = logging.getLogger(__name__)
EXECUTION_MODE = "P1.6B_SCIENTIFIC_TCN"
EXECUTION_CONTRACT = Path("configs/phase5b_p1_6b2_tcn_execution_v2.json")
RUN_ID_PREFIX = "run_"


def _absolute(root: Path, value: str | Path) -> Path:
    path = Path(value)
    return path if path.is_absolute() else root / path


def assert_repository_root(root: Path) -> Path:
    """Require the canonical repository, never a caller-selected output root."""
    resolved = root.resolve()
    required = (
        "AGENTS.md",
        "PROJECT_IDENTITY.md",
        "configs/phase5b_deep_temporal_amended.json",
        "experiments/manifests/phase5b_p1_6a_tcn_authorised_fit_plan.json",
    )
    if any(not (resolved / relative).is_file() for relative in required):
        raise PlanMismatchError("Repository root does not contain the frozen Phase 5B evidence")
    return resolved


def scientific_code_hash(root: Path, contract: dict[str, Any]) -> str:
    """Bind launch/resume to the exact reviewed executor and validated primitives."""
    files = contract["run_identity"]["executor_code_files"]
    if files != [
        "src/pm25_forecasting/deep/data.py",
        "src/pm25_forecasting/deep/models.py",
        "src/pm25_forecasting/deep/training.py",
        "src/pm25_forecasting/deep/orchestration.py",
        "src/pm25_forecasting/deep/scientific.py",
        "src/pm25_forecasting/deep/population.py",
        "scripts/run_phase5b_p1_6b_tcn.py",
        "src/pm25_forecasting/features/pm25_features.py",
        "src/pm25_forecasting/evaluation/phase3b2_weather_comparison.py",
        "src/pm25_forecasting/forecasting/reconstruction.py",
    ]:
        raise PlanMismatchError("Scientific executor code-file allowlist differs")
    return canonical_hash({name: sha256_file(root / name) for name in files})


def run_identity(
    contract: dict[str, Any], protocol: dict[str, Any], plan: dict[str, Any]
) -> dict[str, Any]:
    """Return the timestamp-free identity and Windows-safe stable run ID."""
    identity = {
        "schema_version": contract["run_identity"]["schema_version"],
        "executor_schema_version": contract["schema_version"],
        "protocol_version": protocol["protocol_version"],
        "protocol_hash": canonical_hash(protocol),
        "population_contract_sha256": contract["population_contract_sha256"],
        "predecessor": contract["predecessor"],
        "active_amendment_sha256": contract["active_amendment_sha256"],
        "plan_id": plan["plan_id"],
        "family": plan["family"],
        "configuration_id": plan["configuration_id"],
        "fit_count": plan["fit_count"],
        "maximum_fit_epochs": plan["maximum_fit_epochs"],
        "required_runtime_provenance_hash": contract["environment"][
            "required_runtime_provenance_hash"
        ],
        "required_executor_code_hash": contract["run_identity"]["required_executor_code_hash"],
    }
    identity_hash = canonical_hash(identity)
    return {
        "identity": identity,
        "identity_hash": identity_hash,
        "run_id": RUN_ID_PREFIX + identity_hash[:20],
    }


def load_frozen_execution(
    root: Path,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any]]:
    """Load and cross-check every immutable execution input before data access."""
    root = assert_repository_root(root)
    contract = read_json(root / EXECUTION_CONTRACT)
    if (
        contract["schema_version"] != "phase5b_p1_6b2_tcn_execution_v2"
        or contract["implementation_scope"] != "SCIENTIFIC_POPULATION_CONTRACT_CORRECTION_ONLY"
        or contract["scientific_execution_default"] is not False
        or contract["final_holdout_access_allowed"] is not False
        or contract["outer_score_release_requires_complete_family_lock"] is not True
        or contract["outer_score_may_change_plan"] is not False
    ):
        raise PlanMismatchError("Scientific execution contract is not fail-closed")

    p1_contract_path = _absolute(root, contract["p1_6a_runner_contract"])
    if sha256_file(p1_contract_path) != contract["p1_6a_runner_contract_sha256"]:
        raise PlanMismatchError("P1.6A runner contract bytes differ")
    p1_contract = read_json(p1_contract_path)
    if (
        p1_contract["active_amendment"] != contract["active_amendment"]
        or p1_contract["active_amendment_sha256"] != contract["active_amendment_sha256"]
    ):
        raise PlanMismatchError("P1.6A and P1.6B amendment anchors differ")
    protocol = load_amended_protocol(root, p1_contract)
    split_manifest = load_split_manifest(root, protocol)
    generated = build_tcn_fit_plan(protocol, split_manifest)
    validate_tcn_fit_plan(generated, protocol, contract["expected_plan_id"])

    frozen_path = _absolute(root, contract["frozen_plan"])
    if sha256_file(frozen_path) != contract["frozen_plan_file_sha256"]:
        raise PlanMismatchError("Frozen authorised fit-plan bytes differ")
    if read_json(frozen_path) != generated:
        raise PlanMismatchError("Generated and frozen authorised fit plans differ")
    counts = {
        stage: sum(fit["stage"] == stage for fit in generated["fits"])
        for stage in contract["stage_fit_counts"]
    }
    if (
        generated["family"] != contract["authorised_family"]
        or generated["configuration_id"] != contract["authorised_configuration"]
        or generated["fit_count"] != contract["expected_fit_count"]
        or generated["maximum_fit_epochs"] != contract["expected_maximum_fit_epochs"]
        or counts != contract["stage_fit_counts"]
    ):
        raise PlanMismatchError("Frozen family/configuration/fit allocation differs")
    from pm25_forecasting.deep.population import load_population_contract

    load_population_contract(root, contract, protocol, generated)
    validate_budget_contract(contract, p1_contract)
    if (
        scientific_code_hash(root, contract)
        != contract["run_identity"]["required_executor_code_hash"]
    ):
        raise PlanMismatchError("Scientific executor code hash differs")
    identity = run_identity(contract, protocol, generated)
    if (
        identity["identity_hash"] != contract["run_identity"]["expected_identity_hash"]
        or identity["run_id"] != contract["run_identity"]["expected_run_id"]
    ):
        raise PlanMismatchError("Stable scientific run identity differs")
    return contract, protocol, generated, split_manifest


def validate_budget_contract(contract: dict[str, Any], p1_contract: dict[str, Any]) -> None:
    """Reconcile the allocation arithmetically; do not permit reallocation."""
    values = contract["budget"]
    p1 = p1_contract["budget"]
    tcn = values["tcn_training_hours"] * values["variable_overhead_multiplier"]
    tcn += values["tcn_fixed_overhead_hours"]
    total = values["tcn_reserved_hours"] + values["reserved_gru_hours"]
    margin = values["global_ceiling_hours"] - total
    comparisons = (
        (tcn, values["tcn_reserved_hours"]),
        (total, values["projected_global_hours_at_start"]),
        (margin, values["planned_safety_margin_hours"]),
        (values["global_ceiling_hours"], p1["global_ceiling_hours"]),
        (values["tcn_training_hours"], p1["tcn_training_hours"]),
        (values["variable_overhead_multiplier"], p1["variable_overhead_multiplier"]),
        (values["tcn_fixed_overhead_hours"], p1["tcn_fixed_overhead_hours"]),
        (values["reserved_gru_hours"], p1["reserved_gru_hours"]),
        (values["projected_global_hours_at_start"], p1["projected_global_hours_at_start"]),
        (values["planned_safety_margin_hours"], p1["planned_safety_margin_hours"]),
    )
    if any(abs(float(actual) - float(expected)) > 1e-9 for actual, expected in comparisons):
        raise PlanMismatchError("Phase 5B compute reservation arithmetic differs")


def scientific_run_root(
    root: Path, contract: dict[str, Any], protocol: dict[str, Any], plan: dict[str, Any]
) -> Path:
    identity = run_identity(contract, protocol, plan)
    return root / "experiments/deep/phase5b_tcn" / protocol["protocol_version"] / identity["run_id"]


def validate_scientific_boundaries(
    contract: dict[str, Any], protocol: dict[str, Any], plan: dict[str, Any]
) -> dict[str, Any]:
    """Validate all effective train/validation/target intervals before execution."""
    holdout = datetime.fromisoformat(protocol["scope"]["holdout_start"])
    latest = datetime.fromisoformat(protocol["scope"]["latest_permitted_development_prefix_end"])
    earliest_training = datetime.fromisoformat(protocol["scope"]["training_issue_start"])
    min_train: datetime | None = None
    max_validation: datetime | None = None
    for fit in plan["fits"]:
        training_start, training_end = map(datetime.fromisoformat, fit["training_interval"])
        validation_start, validation_end = map(datetime.fromisoformat, fit["validation_interval"])
        horizon = timedelta(hours=int(fit["horizon_hours"]))
        if training_start < earliest_training or training_end + horizon >= validation_start:
            raise PlanMismatchError("Fit interval violates the training boundary or embargo")
        if validation_end + horizon > latest or validation_end + horizon >= holdout:
            raise PlanMismatchError("Fit validation target would reach the final holdout")
        min_train = training_start if min_train is None else min(min_train, training_start)
        max_validation = (
            validation_end if max_validation is None else max(max_validation, validation_end)
        )
    if contract["development_prefix_last_issue"] != max_validation.isoformat():
        raise PlanMismatchError("Declared bounded development-prefix issue end differs")
    loader_end = max_validation + timedelta(hours=max(protocol["scope"]["horizons_hours"]) + 1)
    if contract["development_prefix_loader_end"] != loader_end.isoformat():
        raise PlanMismatchError("Declared bounded loader end differs")
    return {
        "status": "PASS",
        "fit_intervals_validated": len(plan["fits"]),
        "training_issue_start": min_train.isoformat(),
        "maximum_validation_issue_time": max_validation.isoformat(),
        "maximum_target_time": (
            max_validation + timedelta(hours=max(protocol["scope"]["horizons_hours"]))
        ).isoformat(),
        "bounded_loader_end_exclusive": loader_end.isoformat(),
        "holdout_start": holdout.isoformat(),
        "final_holdout_access_allowed": False,
    }


def probe_environment(root: Path) -> dict[str, Any]:
    """Inspect the actual Python/PyTorch/CUDA/GPU/VRAM execution environment."""
    runtime = collect_runtime_provenance()
    import torch

    cuda = bool(torch.cuda.is_available())
    gpu_name = torch.cuda.get_device_name(0) if cuda else None
    free_vram, total_vram = torch.cuda.mem_get_info(0) if cuda else (None, None)
    driver = None
    try:
        driver = subprocess.run(
            ["nvidia-smi", "--query-gpu=driver_version", "--format=csv,noheader"],
            check=True,
            capture_output=True,
            text=True,
            timeout=10,
        ).stdout.strip()
    except (FileNotFoundError, subprocess.SubprocessError):
        driver = None
    return {
        "python": platform.python_version(),
        "torch": str(torch.__version__),
        "cuda_available": cuda,
        "cuda_runtime": torch.version.cuda,
        "cudnn": torch.backends.cudnn.version() if cuda else None,
        "gpu_name": gpu_name,
        "gpu_driver": driver,
        "vram": {
            "free_bytes": free_vram,
            "total_bytes": total_vram,
            "allocated_bytes": torch.cuda.memory_allocated(0) if cuda else None,
            "reserved_bytes": torch.cuda.memory_reserved(0) if cuda else None,
        },
        "executable": str(Path(sys.executable).resolve()),
        "repository_root": str(root.resolve()),
        "runtime_provenance": runtime,
        "runtime_provenance_hash": canonical_hash(runtime),
    }


def validate_environment(
    root: Path, contract: dict[str, Any], environment: dict[str, Any]
) -> dict[str, Any]:
    expected = contract["environment"]
    expected_executable = (root / expected["required_venv_executable"]).resolve()
    checks = {
        "python": environment["python"] == expected["required_python"],
        "torch": environment["torch"] == expected["required_torch"],
        "cuda_available": environment["cuda_available"] is expected["required_cuda_available"],
        "cuda_runtime": environment["cuda_runtime"] == expected["required_cuda_runtime"],
        "gpu_name": environment["gpu_name"] == expected["required_gpu_name"],
        "venv_executable": Path(environment["executable"]).resolve() == expected_executable,
        "runtime_provenance": environment["runtime_provenance_hash"]
        == expected["required_runtime_provenance_hash"],
    }
    if not all(checks.values()):
        failed = sorted(key for key, passed in checks.items() if not passed)
        raise ResourceConditionError(f"Required neural environment differs: {failed}")
    return {**environment, "required": expected, "checks": checks, "safe": True}


@dataclass(frozen=True)
class SuccessorBudgetPolicy(BudgetPolicy):
    """Account preserved pre-fit elapsed time without altering the old ledger."""

    predecessor_elapsed_seconds: float = 0.0

    def snapshot(self, ledger: Any) -> dict[str, Any]:
        view = _ReadOnlyLedgerView(
            ledger.rows(), ledger.global_elapsed_seconds() + self.predecessor_elapsed_seconds
        )
        result = super().snapshot(view)
        result["preserved_predecessor_elapsed_seconds"] = self.predecessor_elapsed_seconds
        return result


def policies(contract: dict[str, Any]) -> tuple[BudgetPolicy, DiskPolicy]:
    values, disk = contract["budget"], contract["disk"]
    return (
        SuccessorBudgetPolicy(
            predecessor_elapsed_seconds=contract["predecessor"]["elapsed_seconds"],
            global_ceiling_seconds=values["global_ceiling_hours"] * 3600,
            tcn_training_seconds=values["tcn_training_hours"] * 3600,
            variable_multiplier=values["variable_overhead_multiplier"],
            tcn_fixed_seconds=values["tcn_fixed_overhead_hours"] * 3600,
            reserved_following_family_seconds=values["reserved_gru_hours"] * 3600,
            per_fit_ceiling_seconds=values["per_fit_ceiling_hours"] * 3600,
            rss_ceiling_bytes=values["process_rss_ceiling_gib"] * 2**30,
            planned_fit_count=contract["expected_fit_count"],
        ),
        DiskPolicy(
            expected_typical_bytes=disk["expected_typical_generated_bytes"],
            maximum_artifact_bytes=disk["expected_maximum_generated_artifact_gib"] * 2**30,
            post_run_free_floor_bytes=disk["required_post_run_free_floor_gib"] * 2**30,
        ),
    )


class _ReadOnlyLedgerView:
    def __init__(self, rows: list[dict[str, Any]], elapsed: float):
        self._rows = rows
        self._elapsed = elapsed

    def rows(self) -> list[dict[str, Any]]:
        return self._rows

    def global_elapsed_seconds(self) -> float:
        return self._elapsed


def _read_ledger_state(path: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    uri = f"file:{path.resolve().as_posix()}?mode=ro"
    connection = sqlite3.connect(uri, uri=True)
    connection.row_factory = sqlite3.Row
    try:
        metadata = {
            row["key"]: json.loads(row["value_json"])
            for row in connection.execute("SELECT key,value_json FROM metadata")
        }
        rows = [dict(row) for row in connection.execute("SELECT * FROM fits ORDER BY sequence")]
    except sqlite3.DatabaseError as exc:
        raise LedgerStateError("Scientific ledger is unreadable or corrupt") from exc
    finally:
        connection.close()
    return metadata, rows


def process_lock_path(run_root: Path) -> Path:
    return run_root.parent / ".locks" / f"{run_root.name}.process.lock"


def _try_lock(stream: Any) -> bool:
    try:
        if sys.platform == "win32":
            import msvcrt

            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            fcntl.flock(stream.fileno(), fcntl.LOCK_UN)
        return True
    except OSError:
        return False


def process_lock_active(run_root: Path) -> bool:
    path = process_lock_path(run_root)
    if not path.is_file():
        return False
    with path.open("r+b") as stream:
        return not _try_lock(stream)


@dataclass
class RunLease:
    """One-process lease guarding constructor recovery and the complete run."""

    path: Path
    stream: Any = None

    def __enter__(self) -> RunLease:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.stream = self.path.open("a+b")
        if self.path.stat().st_size == 0:
            self.stream.write(b"0")
            self.stream.flush()
        if not _try_lock_and_hold(self.stream):
            self.stream.close()
            self.stream = None
            raise LedgerStateError("Another scientific runner process holds the run lease")
        return self

    def __exit__(self, *_: Any) -> None:
        if self.stream is None:
            return
        _unlock(self.stream)
        self.stream.close()
        self.stream = None


def _try_lock_and_hold(stream: Any) -> bool:
    try:
        if sys.platform == "win32":
            import msvcrt

            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError:
        return False


def _unlock(stream: Any) -> None:
    if sys.platform == "win32":
        import msvcrt

        stream.seek(0)
        msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
    else:
        import fcntl

        fcntl.flock(stream.fileno(), fcntl.LOCK_UN)


def inspect_run_state(
    layout: RunLayout,
    plan: dict[str, Any],
    config_hash: str,
    authorised_runtime_hash: str,
    *,
    ignore_process_lock: bool = False,
) -> dict[str, Any]:
    """Inspect scientific state read-only; never merge P1.6A development state."""
    if layout.root.name == "run_1e686ddb6cd861d97591":
        raise LedgerStateError("Preserved failed B0 run cannot be resumed by corrected executor")
    if not layout.root.exists():
        return {
            "status": "NEW_RUN_ROOT_ABSENT",
            "exists": False,
            "valid_for_initial_launch": True,
            "valid_for_resume": False,
            "fit_counts": {
                "PENDING": 91,
                "RUNNING": 0,
                "INTERRUPTED": 0,
                "FAILED": 0,
                "COMPLETE": 0,
            },
            "global_elapsed_seconds": 0.0,
            "active_session": None,
            "process_lock_active": False,
        }
    required = (layout.run_manifest, layout.fit_plan, layout.ledger)
    if any(not path.is_file() for path in required):
        raise LedgerStateError(
            "Existing scientific root is incomplete; initial launch cannot reuse it"
        )
    manifest = read_json(layout.run_manifest)
    if (
        manifest.get("execution_mode") != EXECUTION_MODE
        or manifest.get("scientific_execution_authorised") is not True
        or manifest.get("plan_id") != plan["plan_id"]
        or manifest.get("config_hash") != config_hash
        or manifest.get("runtime_provenance_hash") != authorised_runtime_hash
        or manifest.get("final_holdout_access_allowed") is not False
        or read_json(layout.fit_plan) != plan
    ):
        raise LedgerStateError("Existing run manifest is not the exact frozen scientific run")
    metadata, rows = _read_ledger_state(layout.ledger)
    expected_meta = {
        "schema_version": "phase5b_fit_completion_ledger_v1",
        "plan_id": plan["plan_id"],
        "config_hash": config_hash,
        "runtime_provenance_hash": authorised_runtime_hash,
    }
    if any(metadata.get(key) != value for key, value in expected_meta.items()) or len(rows) != 91:
        raise LedgerStateError("Existing ledger bindings differ from the frozen scientific run")
    for row, fit in zip(rows, plan["fits"], strict=True):
        if row["fit_id"] != fit["fit_id"] or json.loads(row["plan_record_json"]) != fit:
            raise LedgerStateError("Existing ledger fit identity/order differs")
        if row["status"] == "COMPLETE":
            checkpoint = layout.root / row["checkpoint_path"]
            actual = validate_checkpoint_bundle(checkpoint, fit, authorised_runtime_hash)
            if actual != row["checkpoint_hash"]:
                raise LedgerStateError("Completed checkpoint hash differs from ledger")
    counts = {status: 0 for status in ("PENDING", "RUNNING", "INTERRUPTED", "FAILED", "COMPLETE")}
    for row in rows:
        if row["status"] not in counts:
            raise LedgerStateError("Unknown scientific ledger status")
        counts[row["status"]] += 1
    locked = False if ignore_process_lock else process_lock_active(layout.root)
    resumable = counts["FAILED"] == 0 and not locked
    return {
        "status": "EXACT_RUN_VALID_FOR_RESUME" if resumable else "EXISTING_RUN_BLOCKED",
        "exists": True,
        "valid_for_initial_launch": False,
        "valid_for_resume": resumable,
        "fit_counts": counts,
        "global_elapsed_seconds": float(metadata.get("global_elapsed_seconds", 0.0)),
        "active_session": metadata.get("active_session"),
        "process_lock_active": locked,
        "recovery_on_resume": bool(metadata.get("active_session") or counts["RUNNING"]),
    }


def authorised_runtime(environment: dict[str, Any], contract: dict[str, Any]) -> dict[str, Any]:
    runtime = dict(environment["runtime_provenance"])
    runtime["scientific_execution_authorisation"] = {
        "schema_version": contract["schema_version"],
        "population_contract_sha256": contract["population_contract_sha256"],
        "executor_code_hash": contract["run_identity"]["required_executor_code_hash"],
        "predecessor": contract["predecessor"],
        "plan_id": contract["expected_plan_id"],
        "family": contract["authorised_family"],
        "configuration_id": contract["authorised_configuration"],
        "fit_count": contract["expected_fit_count"],
        "acknowledgement_sha256": hashlib.sha256(
            contract["required_acknowledgement"].encode("utf-8")
        ).hexdigest(),
    }
    return runtime


def certify_population(root: Path, contract: dict, protocol: dict, plan: dict) -> Any:
    """Single certification entry point shared by preflight and executor preparation."""
    from pm25_forecasting.deep.population import certify_population as certify

    return certify(root, contract, protocol, plan)


def build_preflight_report(
    root: Path,
    *,
    acknowledgement: str | None = None,
    environment_probe: Callable[[Path], dict[str, Any]] = probe_environment,
    ignore_process_lock: bool = False,
) -> tuple[dict[str, Any], tuple[dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any]]]:
    """Certify the bounded population and live gates without training or run writes."""
    contract, protocol, plan, splits = load_frozen_execution(root)
    boundaries = validate_scientific_boundaries(contract, protocol, plan)
    population = certify_population(root, contract, protocol, plan)
    environment = validate_environment(root, contract, environment_probe(root))
    runtime = authorised_runtime(environment, contract)
    runtime_hash = canonical_hash(runtime)
    run_root = scientific_run_root(root, contract, protocol, plan)
    layout = RunLayout(run_root)
    state = inspect_run_state(
        layout,
        plan,
        canonical_hash(protocol),
        runtime_hash,
        ignore_process_lock=ignore_process_lock,
    )
    budget_policy, disk_policy = policies(contract)
    if state["exists"]:
        _, rows = _read_ledger_state(layout.ledger)
    else:
        rows = [{"status": "PENDING", "elapsed_seconds": 0.0} for _ in range(plan["fit_count"])]
    budget = budget_policy.snapshot(_ReadOnlyLedgerView(rows, state["global_elapsed_seconds"]))
    current_bytes = directory_size(run_root) if run_root.exists() else 0
    disk = disk_policy.snapshot(root, current_bytes)
    ack_ok = acknowledgement == contract["required_acknowledgement"]
    identity = run_identity(contract, protocol, plan)
    gates = {
        "population_certification": population.audit["status"] == "PASS",
        "frozen_plan": True,
        "environment": True,
        "disk": bool(disk["safe"]),
        "budget": bool(budget["safe"]),
        "data_boundaries": True,
        "holdout_guard_configured": True,
        "new_launch_state": bool(state["valid_for_initial_launch"]),
        "resume_state": bool(state["valid_for_resume"]),
    }
    report = {
        "schema_version": "phase5b_p1_6b2_scientific_preflight_v2",
        "generated_at_local": datetime.now().astimezone().isoformat(timespec="seconds"),
        "project_title": contract["project_title"],
        "mode": "DRY_RUN_NO_TRAINING",
        "scientific_training_started": False,
        "outer_validation_evaluated": False,
        "final_holdout_accessed": False,
        "repository_root": str(root.resolve()),
        "active_amendment": {
            "path": contract["active_amendment"],
            "byte_sha256": contract["active_amendment_sha256"],
            "protocol_version": protocol["protocol_version"],
            "protocol_hash": canonical_hash(protocol),
        },
        "frozen_plan": {
            "path": contract["frozen_plan"],
            "family": plan["family"],
            "configuration_id": plan["configuration_id"],
            "fit_count": plan["fit_count"],
            "maximum_fit_epochs": plan["maximum_fit_epochs"],
            "plan_id": plan["plan_id"],
            "stage_fit_counts": contract["stage_fit_counts"],
            "horizons_hours": protocol["scope"]["horizons_hours"],
            "outer_folds": protocol["scope"]["outer_folds"],
            "search_seed": protocol["training"]["search_seed"],
            "outer_seeds": protocol["training"]["outer_seeds"],
        },
        "run_identity": {**identity, "run_root": str(run_root.resolve())},
        "environment": environment,
        "disk": {
            **disk,
            "current_free_gib": disk["current_free_bytes"] / 2**30,
            "required_start_free_gib": disk_policy.required_start_free_bytes / 2**30,
            "required_post_run_free_floor_gib": disk_policy.post_run_free_floor_bytes / 2**30,
        },
        "budget": {
            **budget,
            "global_ceiling_hours": contract["budget"]["global_ceiling_hours"],
            "tcn_training_hours": contract["budget"]["tcn_training_hours"],
            "tcn_variable_overhead_hours": contract["budget"]["tcn_variable_overhead_hours"],
            "tcn_fixed_overhead_hours": contract["budget"]["tcn_fixed_overhead_hours"],
            "tcn_reserved_hours": contract["budget"]["tcn_reserved_hours"],
            "remaining_gru_reservation_hours": contract["budget"]["reserved_gru_hours"],
            "projected_global_hours_at_start": contract["budget"][
                "projected_global_hours_at_start"
            ],
            "planned_safety_margin_hours": contract["budget"]["planned_safety_margin_hours"],
        },
        "population_certification": population.audit,
        "preserved_predecessor": contract["predecessor"],
        "data_boundaries": boundaries,
        "holdout_safety": {
            "status": "PASS",
            "production_open_audit_guard_installed_before_population_read": True,
            "only_allowed_pm25_container": "data/processed/pm25/pm25_regional_hourly_wide.csv",
            "only_allowed_request_end_exclusive": contract["development_prefix_loader_end"],
            "all_other_raw_or_processed_pm25_container_opens_blocked": True,
            "legacy_whole_container_checks_used": False,
            "final_holdout_status": protocol["scope"]["holdout_status"],
        },
        "run_state": state,
        "scientific_execution_acknowledgement": {
            "required": True,
            "received_and_exact": ack_ok,
            "launch_enabled_by_this_dry_run": False,
            "required_value": contract["required_acknowledgement"],
        },
        "available_modes": ["dry-run", "launch", "resume"],
        "gates": gates,
        "dry_run_safe": all(
            gates[key]
            for key in (
                "population_certification",
                "frozen_plan",
                "environment",
                "disk",
                "budget",
                "data_boundaries",
                "holdout_guard_configured",
            )
        ),
    }
    return report, (contract, protocol, plan, splits)


def require_scientific_acknowledgement(contract: dict[str, Any], value: str | None) -> None:
    if value != contract["required_acknowledgement"]:
        raise PermissionError(
            "Scientific execution remains blocked: supply the exact plan-bound acknowledgement"
        )


def _inside(path: Path, directory: Path) -> bool:
    try:
        path.relative_to(directory)
        return True
    except ValueError:
        return False


def pm25_container_open_allowed(root: Path, path: Path, *, bounded_wide_open: bool) -> bool:
    """Pure path rule used by the process-wide scientific holdout guard."""
    path = path.resolve()
    raw = (root / "data/raw/pm25").resolve()
    processed = (root / "data/processed/pm25").resolve()
    if not (_inside(path, raw) or _inside(path, processed)):
        return True
    wide = (processed / "pm25_regional_hourly_wide.csv").resolve()
    return path == wide and bounded_wide_open


def install_scientific_holdout_guard(root: Path, contract: dict[str, Any]) -> dict[str, Any]:
    """Allow one bounded development prefix and reject every other PM2.5 container."""
    import pandas as pd

    from pm25_forecasting.features import pm25_features

    existing = getattr(pm25_features, "_phase5b_scientific_guard", None)
    if contract["development_prefix_loader_end"] != "2024-12-02T19:00:00+08:00":
        raise PermissionError(
            "Scientific holdout guard cap differs from authorised development boundary"
        )
    if existing is not None:
        if existing["maximum_request_end"] != contract["development_prefix_loader_end"] or existing[
            "allowed_container"
        ] != str((root / "data/processed/pm25/pm25_regional_hourly_wide.csv").resolve()):
            raise PermissionError("Existing scientific holdout guard binding differs")
        return existing
    if "pm25_forecasting.deep.data" in sys.modules:
        raise RuntimeError("Holdout guard must be installed before importing deep.data")
    local = threading.local()
    original = pm25_features.load_issue_history_wide
    wide = (root / "data/processed/pm25/pm25_regional_hourly_wide.csv").resolve()
    maximum = pd.Timestamp(contract["development_prefix_loader_end"])

    @functools.wraps(original)
    def bounded(path: Path, manifest: dict[str, Any], issue_time: Any, **kwargs: Any):
        actual = Path(path).resolve()
        stamp = pd.Timestamp(issue_time)
        if actual == wide:
            if stamp.tzinfo is None or stamp > maximum:
                raise PermissionError(
                    "PHASE5B_SCIENTIFIC_HOLDOUT_GUARD: development-prefix request exceeded"
                )
            local.bounded_wide_open = True
        try:
            return original(path, manifest, issue_time, **kwargs)
        finally:
            local.bounded_wide_open = False

    def audit(event: str, args: tuple[Any, ...]) -> None:
        if event != "open" or not args or not isinstance(args[0], (str, bytes, os.PathLike)):
            return
        path = Path(os.fsdecode(args[0])).resolve()
        if not pm25_container_open_allowed(
            root, path, bounded_wide_open=bool(getattr(local, "bounded_wide_open", False))
        ):
            raise PermissionError(
                "PHASE5B_SCIENTIFIC_HOLDOUT_GUARD: prohibited PM2.5 container open blocked"
            )

    pm25_features.load_issue_history_wide = bounded
    sys.addaudithook(audit)
    evidence = {
        "installed": True,
        "allowed_container": str(wide),
        "maximum_request_end": maximum.isoformat(),
        "all_other_raw_processed_pm25_opens_blocked": True,
    }
    pm25_features._phase5b_scientific_guard = evidence
    return evidence


def _atomic_write_csv(frame: Any, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.partial")
    try:
        frame.to_csv(temporary, index=False, lineterminator="\n")
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


class ScientificTCNExecutor:
    """Adapter from frozen fit records to the validated P1 model/training path."""

    def __init__(
        self,
        root: Path,
        contract: dict[str, Any],
        protocol: dict[str, Any],
        plan: dict[str, Any],
        split_manifest: dict[str, Any],
        layout: RunLayout,
        runtime: dict[str, Any],
    ) -> None:
        self.root = root
        self.contract = contract
        self.protocol = protocol
        self.plan = plan
        self.split_manifest = split_manifest
        self.layout = layout
        self.runtime = runtime
        self.prepared = False

    def prepare(self) -> dict[str, Any]:
        """Reuse the exact read-only dry-run certification before importing trainers."""
        if self.prepared:
            return self.audit
        population = certify_population(self.root, self.contract, self.protocol, self.plan)
        self.data_api = __import__("pm25_forecasting.deep.data", fromlist=["*"])
        self.training_api = __import__("pm25_forecasting.deep.training", fromlist=["*"])
        self.torch = __import__("torch")
        self.pd = __import__("pandas")
        self.builder = population.builder
        self.data = population.data
        self.splits = population.splits
        self.references = population.references
        self.code_hash = scientific_code_hash(self.root, self.contract)
        self.source_lineage = {
            "source": "data/processed/pm25/pm25_regional_hourly_wide.csv",
            "access": "bounded_development_prefix_only_no_whole_container_hash",
            "population_contract_sha256": self.contract["population_contract_sha256"],
            **population.audit["identity"]["history"],
        }
        self.audit = {
            **population.audit,
            "source_lineage": self.source_lineage,
            "code_hash": self.code_hash,
            "outer_values_used_for_selection": False,
        }
        atomic_write_json(self.layout.summaries / "development_input_audit.json", self.audit)
        self.prepared = True
        return self.audit

    @staticmethod
    def _metric_rows(dataset: Any, predictions: Any, label: str) -> list[dict[str, Any]]:
        import numpy as np

        actual = dataset.rows.target_pm25_ugm3.to_numpy(dtype=np.float64)
        predicted = np.asarray(predictions, dtype=np.float64).reshape(-1)
        if predicted.shape != actual.shape or not np.isfinite(predicted).all():
            raise ValueError("Prediction shape or finiteness check failed")
        errors = predicted - actual
        records = []
        region_mae, region_rmse = [], []
        for index, region in enumerate(("north", "south", "east", "west", "central")):
            selected = dataset.region_ids == index
            mae = float(np.mean(np.abs(errors[selected])))
            rmse = float(np.sqrt(np.mean(np.square(errors[selected]))))
            region_mae.append(mae)
            region_rmse.append(rmse)
            records.append(
                {
                    "model": label,
                    "region": region,
                    "n": int(np.count_nonzero(selected)),
                    "mae": mae,
                    "rmse": rmse,
                    "bias": float(np.mean(errors[selected])),
                }
            )
        records.append(
            {
                "model": label,
                "region": "macro_equal_regions",
                "n": len(actual),
                "mae": float(np.mean(region_mae)),
                "rmse": float(np.mean(region_rmse)),
                "bias": float(np.mean(errors)),
            }
        )
        return records

    def __call__(self, fit: dict[str, Any], staging: Path, context: Any) -> dict[str, Any]:
        self.prepare()
        data = self.data_api
        training = self.training_api
        split = self.splits[(fit["outer_fold"], fit["horizon_hours"])]
        stage = {
            "epoch_selection": "epoch",
            "full_inner_refit": "inner",
            "outer_refit": "outer",
            "repeat": "outer",
        }[fit["stage"]]
        training_rows, validation_rows = data.partition_rows(
            self.data[fit["horizon_hours"]], split, stage
        )
        provenance = {
            "protocol_hash": canonical_hash(self.protocol),
            "code_hash": self.code_hash,
            "config_hash": fit["configuration_hash"],
            "source_lineage": self.source_lineage,
            "plan_id": self.plan["plan_id"],
            "fit_id": fit["fit_id"],
        }
        scaler = data.fit_scaler(self.builder, training_rows, split, stage, provenance)
        train_dataset = data.SequenceDataset(self.builder, training_rows, scaler)
        validation_dataset = (
            data.SequenceDataset(self.builder, validation_rows, scaler)
            if fit["stage"] == "epoch_selection"
            else None
        )
        if fit["stage"] == "epoch_selection":
            epochs = fit["max_epochs"]
        else:
            source = context.ledger.result(fit["epoch_source_fit_id"])
            epochs = int(source["selected_epoch"])
            if not 1 <= epochs <= fit["max_epochs"]:
                raise LedgerStateError("Selected epoch dependency is outside the frozen limit")
        config = next(
            candidate
            for candidate in self.protocol["training"]["candidates"]
            if candidate["id"] == fit["configuration_id"]
        )
        training.seed_everything(fit["seed"])
        from pm25_forecasting.deep.models import build_model

        model = build_model(config, self.protocol).to("cuda")
        self.torch.cuda.empty_cache()
        self.torch.cuda.reset_peak_memory_stats()
        diagnostic = training.fit_stage(
            model,
            train_dataset,
            split,
            stage,
            config,
            "cuda",
            epochs,
            validation_dataset,
            protocol=self.protocol,
            progress_callback=context.heartbeat,
            scientific_run=True,
        )
        inner_metrics = None
        if fit["stage"] == "full_inner_refit":
            nonadaptive_validation = data.SequenceDataset(self.builder, validation_rows, scaler)
            inner_predictions = training.predict(model, nonadaptive_validation, "cuda")
            inner_metrics = self._metric_rows(nonadaptive_validation, inner_predictions, "TCN")
        intervals = data.stage_intervals(split)
        training.save_checkpoint(
            staging,
            model,
            {
                "family": fit["family"],
                "horizon": fit["horizon_hours"],
                "fold": fit["outer_fold"],
                "seed": fit["seed"],
                "architecture": config,
                "scaler": scaler.metadata,
                "training_interval": scaler.metadata["actual_training_interval"],
                "internal_validation_interval": [
                    value.isoformat() for value in intervals[f"{stage}_validation"]
                ],
                "validation_role": fit["validation_role"],
                "outer_validation_used_during_fit": False,
                "package_versions": self.runtime,
                "code_hash": self.code_hash,
                "source_lineage": self.source_lineage,
                "plan_id": self.plan["plan_id"],
                "fit_id": fit["fit_id"],
            },
            self.protocol,
            purpose="PHASE5B_P1_6B_SCIENTIFIC_TCN",
        )
        atomic_write_json(
            staging / "fit_diagnostics.json",
            {
                "fit_id": fit["fit_id"],
                "stage": fit["stage"],
                "epochs_requested": epochs,
                "diagnostic": diagnostic,
                "inner_validation_metrics_recorded_nonadaptively": inner_metrics,
                "outer_validation_used": False,
            },
        )
        return {
            "fit_id": fit["fit_id"],
            "epochs_completed": len(diagnostic["epochs"]),
            "selected_epoch": int(diagnostic["selected_epoch"]),
            "epoch_source_fit_id": fit.get("epoch_source_fit_id"),
            "inner_validation_metrics_recorded_nonadaptively": inner_metrics,
            "outer_validation_used": False,
            "scientific_result": True,
            "plan_mutated": False,
            "seed_selected": False,
        }

    def evaluate_after_family_lock(self, runner: LongRunOrchestrator) -> dict[str, Any]:
        """Release outer predictions/metrics only after all 91 checkpoints lock."""
        family_lock = runner.assert_outer_score_release_allowed()
        self.prepare()
        summary_path = self.layout.summaries / "tcn_scientific_run_summary.json"
        if summary_path.is_file():
            existing = read_json(summary_path)
            release_path = self.layout.locks / "tcn_outer_score_release.json"
            release = read_json(release_path)
            if (
                existing.get("plan_id") != self.plan["plan_id"]
                or existing.get("family_lock_hash") != family_lock["lock_hash"]
                or release.get("plan_id") != self.plan["plan_id"]
                or release.get("family_lock_hash") != family_lock["lock_hash"]
                or release.get("outer_metrics_sha256")
                != sha256_file(self.layout.metrics / "outer_metrics.csv")
                or release.get("outer_predictions_sha256")
                != sha256_file(self.layout.metrics / "outer_predictions.csv")
                or release.get("outer_metric_summary_sha256")
                != sha256_file(self.layout.metrics / "outer_metric_summary.csv")
            ):
                raise LedgerStateError("Existing aggregate summary binding differs")
            return existing
        import numpy as np

        data = self.data_api
        training = self.training_api
        metric_records: list[dict[str, Any]] = []
        prediction_frames = []
        primary_predictions: dict[str, Any] = {}
        session_id, _ = runner.ledger.begin_session()
        session_started = time.perf_counter()
        try:
            for fit in self.plan["fits"]:
                if fit["stage"] not in {"outer_refit", "repeat"}:
                    continue
                runner.budget.assert_safe(runner.ledger)
                runner.disk.assert_safe(self.layout.root, directory_size(self.layout.root))
                checkpoint_dir = self.layout.checkpoints / fit["fit_id"]
                model, metadata = training.load_checkpoint(checkpoint_dir, self.protocol, "cuda")
                scaler = data.TrainingScaler(metadata["scaler"])
                split = self.splits[(fit["outer_fold"], fit["horizon_hours"])]
                _, validation_rows = data.partition_rows(
                    self.data[fit["horizon_hours"]], split, "outer"
                )
                dataset = data.SequenceDataset(self.builder, validation_rows, scaler)
                predictions = training.predict(model, dataset, "cuda").reshape(-1)
                if fit["stage"] == "repeat":
                    original = primary_predictions.get(fit["repeat_of_fit_id"])
                    if original is None:
                        original_path = (
                            self.layout.metrics
                            / "outer"
                            / fit["repeat_of_fit_id"]
                            / "predictions.csv"
                        )
                        original = self.pd.read_csv(original_path).tcn_prediction.to_numpy()
                    difference = np.abs(predictions - original)
                    repeat = {
                        "schema_version": "phase5b_tcn_repeat_check_v1",
                        "fit_id": fit["fit_id"],
                        "repeat_of_fit_id": fit["repeat_of_fit_id"],
                        "row_count": len(predictions),
                        "maximum_absolute_difference": float(difference.max(initial=0.0)),
                        "tolerance": self.protocol["training"]["same_host_prediction_atol_ugm3"],
                        "pass": bool(
                            np.all(
                                difference
                                <= self.protocol["training"]["same_host_prediction_atol_ugm3"]
                            )
                        ),
                        "outer_scores_used_for_selection": False,
                    }
                    if not repeat["pass"]:
                        raise ValueError("Fixed repeat prediction reproducibility failed")
                    atomic_write_json(self.layout.metrics / "repeat_check.json", repeat)
                    runner.ledger.heartbeat_session(
                        session_id, time.perf_counter() - session_started
                    )
                    rss = current_rss_bytes()
                    if rss is not None and rss > runner.budget.rss_ceiling_bytes:
                        raise ResourceConditionError(
                            "12 GiB process RSS ceiling reached during outer evaluation"
                        )
                    runner.disk.assert_safe(self.layout.root, directory_size(self.layout.root))
                    runner.budget.assert_safe(runner.ledger)
                    continue

                primary_predictions[fit["fit_id"]] = predictions
                reference = self.references[(fit["outer_fold"], fit["horizon_hours"])]
                identity_columns = [
                    "issue_time_sgt",
                    "target_time_sgt",
                    "region",
                    "target_pm25_ugm3",
                ]
                aligned_reference = dataset.rows[identity_columns].merge(
                    reference[identity_columns + ["prediction"]],
                    on=identity_columns,
                    how="left",
                    sort=False,
                    validate="one_to_one",
                )
                fg0 = aligned_reference.prediction.to_numpy(dtype=np.float64)
                if len(aligned_reference) != len(dataset) or not np.isfinite(fg0).all():
                    raise ValueError("FG0 comparison predictions do not align exactly")
                positions = self.builder.times.get_indexer(dataset.rows.issue_time_sgt)
                persistence = self.builder.values[positions - 1, dataset.region_ids]
                if not np.isfinite(persistence).all():
                    raise ValueError("Persistence comparison contains missing values")
                frame = dataset.rows.copy()
                frame["outer_fold"] = fit["outer_fold"]
                frame["seed"] = fit["seed"]
                frame["fit_id"] = fit["fit_id"]
                frame["tcn_prediction"] = predictions
                frame["fg0_prediction"] = fg0
                frame["persistence_prediction"] = persistence
                records = []
                for label, values in (
                    ("TCN", predictions),
                    ("XGBoost_FG0_PM25", fg0),
                    ("Persistence", persistence),
                ):
                    for row in self._metric_rows(dataset, values, label):
                        records.append(
                            {
                                "fit_id": fit["fit_id"],
                                "outer_fold": fit["outer_fold"],
                                "horizon_hours": fit["horizon_hours"],
                                "seed": fit["seed"],
                                **row,
                            }
                        )
                indexed = {(row["model"], row["region"]): row for row in records}
                for region in (
                    "north",
                    "south",
                    "east",
                    "west",
                    "central",
                    "macro_equal_regions",
                ):
                    tcn_row = indexed[("TCN", region)]
                    fg0_row = indexed[("XGBoost_FG0_PM25", region)]
                    persistence_row = indexed[("Persistence", region)]
                    tcn_row["paired_fg0_mae_delta"] = tcn_row["mae"] - fg0_row["mae"]
                    tcn_row["persistence_mae_skill"] = (
                        1.0 - tcn_row["mae"] / persistence_row["mae"]
                        if persistence_row["mae"] > 0
                        else None
                    )
                cell_dir = self.layout.metrics / "outer" / fit["fit_id"]
                partial = self.layout.metrics / ".partial" / f"{fit['fit_id']}.{time.time_ns()}"
                if cell_dir.exists():
                    existing = read_json(cell_dir / "evaluation_manifest.json")
                    if (
                        existing.get("fit_id") != fit["fit_id"]
                        or existing.get("family_lock_hash") != family_lock["lock_hash"]
                        or existing.get("prediction_sha256")
                        != sha256_file(cell_dir / "predictions.csv")
                        or existing.get("metrics_sha256") != sha256_file(cell_dir / "metrics.csv")
                    ):
                        raise LedgerStateError("Existing outer evaluation cell differs")
                else:
                    partial.mkdir(parents=True, exist_ok=False)
                    _atomic_write_csv(frame, partial / "predictions.csv")
                    _atomic_write_csv(self.pd.DataFrame(records), partial / "metrics.csv")
                    atomic_write_json(
                        partial / "evaluation_manifest.json",
                        {
                            "schema_version": "phase5b_tcn_outer_evaluation_cell_v1",
                            "fit_id": fit["fit_id"],
                            "plan_id": self.plan["plan_id"],
                            "family_lock_hash": family_lock["lock_hash"],
                            "prediction_sha256": sha256_file(partial / "predictions.csv"),
                            "metrics_sha256": sha256_file(partial / "metrics.csv"),
                            "plan_mutated": False,
                            "outer_scores_used_for_selection": False,
                            "final_holdout_accessed": False,
                        },
                    )
                    cell_dir.parent.mkdir(parents=True, exist_ok=True)
                    os.replace(partial, cell_dir)
                prediction_frames.append(frame)
                metric_records.extend(records)
                runner.ledger.heartbeat_session(session_id, time.perf_counter() - session_started)
                rss = current_rss_bytes()
                if rss is not None and rss > runner.budget.rss_ceiling_bytes:
                    raise ResourceConditionError(
                        "12 GiB process RSS ceiling reached during outer evaluation"
                    )
                runner.disk.assert_safe(self.layout.root, directory_size(self.layout.root))
                runner.budget.assert_safe(runner.ledger)
            runner.ledger.end_session(session_id, time.perf_counter() - session_started)
            session_id = ""
        finally:
            if session_id:
                try:
                    runner.ledger.end_session(session_id, time.perf_counter() - session_started)
                except LedgerStateError:
                    pass
        metrics = self.pd.DataFrame(metric_records)
        predictions = self.pd.concat(prediction_frames, ignore_index=True)
        _atomic_write_csv(metrics, self.layout.metrics / "outer_metrics.csv")
        _atomic_write_csv(predictions, self.layout.metrics / "outer_predictions.csv")
        aggregate = (
            metrics.groupby(["horizon_hours", "model", "region"], sort=True)[
                ["n", "mae", "rmse", "bias"]
            ]
            .mean()
            .reset_index()
        )
        _atomic_write_csv(aggregate, self.layout.metrics / "outer_metric_summary.csv")
        release = {
            "schema_version": "phase5b_tcn_outer_score_release_v1",
            "plan_id": self.plan["plan_id"],
            "family_lock_hash": family_lock["lock_hash"],
            "outer_fit_count": 54,
            "plan_mutated": False,
            "continuation_changed_by_outer_scores": False,
            "final_holdout_accessed": False,
            "outer_metrics_sha256": sha256_file(self.layout.metrics / "outer_metrics.csv"),
            "outer_predictions_sha256": sha256_file(self.layout.metrics / "outer_predictions.csv"),
            "outer_metric_summary_sha256": sha256_file(
                self.layout.metrics / "outer_metric_summary.csv"
            ),
        }
        atomic_write_json(self.layout.locks / "tcn_outer_score_release.json", release)
        summary = {
            "schema_version": "phase5b_p1_6b_tcn_scientific_summary_v1",
            "plan_id": self.plan["plan_id"],
            "family": "TCN",
            "configuration_id": "tcn_01",
            "fit_count": 91,
            "maximum_fit_epochs": 2730,
            "ledger_counts": runner.ledger.counts(),
            "family_lock_hash": family_lock["lock_hash"],
            "outer_scores_released_after_family_lock": True,
            "outer_fit_count_evaluated": 54,
            "plan_mutated": False,
            "final_holdout_accessed": False,
            "release_manifest": "locks/tcn_outer_score_release.json",
            "outer_metrics": "metrics/outer_metrics.csv",
            "outer_predictions": "metrics/outer_predictions.csv",
            "outer_metric_summary": "metrics/outer_metric_summary.csv",
        }
        atomic_write_json(summary_path, summary)
        runner.write_snapshot()
        return summary


def _configure_logging(layout: RunLayout) -> None:
    layout.logs.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(layout.logs / "runner.log", encoding="utf-8"),
        ],
        force=True,
    )


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("dry-run", "launch", "resume"))
    parser.add_argument("--acknowledge-scientific-execution")
    parser.add_argument(
        "--output", type=Path, help="Optional dry-run JSON output under the repository"
    )
    return parser.parse_args(argv)


def main(
    argv: list[str] | None = None,
    *,
    root: Path | None = None,
    environment_probe: Callable[[Path], dict[str, Any]] = probe_environment,
    runner_factory: Callable[..., LongRunOrchestrator] = LongRunOrchestrator,
    executor_factory: Callable[..., ScientificTCNExecutor] = ScientificTCNExecutor,
) -> int:
    args = parse_args(argv)
    root = assert_repository_root(root or Path(__file__).resolve().parents[3])
    if args.mode != "dry-run" and args.output is not None:
        raise ValueError("--output is available only for dry-run")
    if args.mode in {"launch", "resume"}:
        contract = read_json(root / EXECUTION_CONTRACT)
        require_scientific_acknowledgement(contract, args.acknowledge_scientific_execution)
    report, frozen = build_preflight_report(
        root,
        acknowledgement=args.acknowledge_scientific_execution,
        environment_probe=environment_probe,
    )
    contract, protocol, plan, split_manifest = frozen
    run_root = Path(report["run_identity"]["run_root"])
    if args.mode == "dry-run":
        if args.output is not None:
            output = _absolute(root, args.output).resolve()
            if (
                output
                != (root / "reports/tables/phase5b_p1_6b2_corrected_preflight.json").resolve()
            ):
                raise ValueError("Dry-run output must be the versioned B2 preflight report")
            atomic_write_json(output, report)
        print(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False))
        return 0 if report["dry_run_safe"] else 1
    state = report["run_state"]
    if args.mode == "launch" and not state["valid_for_initial_launch"]:
        raise LedgerStateError("Initial launch requires an absent deterministic run root")
    if args.mode == "resume" and not state["valid_for_resume"]:
        raise LedgerStateError("Resume requires the exact valid existing scientific run")
    if not report["dry_run_safe"]:
        raise ResourceConditionError("Scientific launch gates did not pass")
    runtime = authorised_runtime(report["environment"], contract)
    layout = RunLayout(run_root)
    budget, disk = policies(contract)
    with RunLease(process_lock_path(run_root)):
        # Recheck state, free space, budget, and hardware inside the process lease.
        second, _ = build_preflight_report(
            root,
            acknowledgement=args.acknowledge_scientific_execution,
            environment_probe=environment_probe,
            ignore_process_lock=True,
        )
        if args.mode == "launch" and not second["run_state"]["valid_for_initial_launch"]:
            raise LedgerStateError("Scientific run state changed before launch")
        if args.mode == "resume" and not second["run_state"]["valid_for_resume"]:
            raise LedgerStateError("Scientific run state changed before resume")
        if not second["dry_run_safe"]:
            raise ResourceConditionError("Scientific gates changed before launch")
        runner = runner_factory(
            layout,
            plan,
            canonical_hash(protocol),
            runtime,
            budget,
            disk,
            EXECUTION_MODE,
            scientific_execution_authorised=True,
        )
        try:
            _configure_logging(layout)
            identity = run_identity(contract, protocol, plan)
            atomic_write_json(
                layout.root / "manifest/scientific_run_identity.json",
                {
                    **identity,
                    "run_root": str(layout.root.resolve()),
                    "execution_contract": EXECUTION_CONTRACT.as_posix(),
                    "execution_contract_sha256": sha256_file(root / EXECUTION_CONTRACT),
                    "final_holdout_access_allowed": False,
                },
            )
            executor = executor_factory(
                root, contract, protocol, plan, split_manifest, layout, runtime
            )
            LOG.info("Preparing guarded development-only population before the first fit")
            preparation_started = time.perf_counter()
            try:
                executor.prepare()
            except Exception as exc:
                atomic_write_json(
                    layout.failures / "development_input_preparation.failure.json",
                    {
                        "plan_id": plan["plan_id"],
                        "error_type": type(exc).__name__,
                        "message": str(exc),
                        "scientific_fit_started": False,
                        "final_holdout_accessed": False,
                    },
                )
                raise
            finally:
                runner.ledger.charge_external_elapsed(
                    time.perf_counter() - preparation_started,
                    "SCIENTIFIC_DEVELOPMENT_INPUT_PREPARATION",
                )
                runner.write_snapshot()
            runner.budget.assert_safe(runner.ledger)
            runner.disk.assert_safe(layout.root, directory_size(layout.root))
            LOG.info("Starting/resuming exact TCN plan %s", plan["plan_id"])
            result = runner.run(executor)
            if result["remaining_fit_count"] == 0:
                runner.create_family_lock()
                try:
                    aggregate = executor.evaluate_after_family_lock(runner)
                except Exception as exc:
                    atomic_write_json(
                        layout.failures / "outer_evaluation.failure.json",
                        {
                            "plan_id": plan["plan_id"],
                            "error_type": type(exc).__name__,
                            "message": str(exc),
                            "scientific_fit_plan_complete": True,
                            "outer_scores_used_for_selection": False,
                            "final_holdout_accessed": False,
                        },
                    )
                    raise
                result["aggregate"] = aggregate
            atomic_write_json(layout.summaries / "latest_runner_result.json", result)
            print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))
        finally:
            runner.close()
    return 0

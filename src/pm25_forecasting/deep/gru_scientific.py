"""Fail-closed execution boundary for the predeclared Phase 5B GRU baseline.

Dry-run performs bounded population certification and live resource checks but
cannot create the deterministic run root or start a fit.  Launch and resume
require the exact plan-bound acknowledgement in the frozen execution contract.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import logging
import os
import sqlite3
import time
from collections.abc import Callable
from datetime import datetime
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
    _fit_identity,
    atomic_write_json,
    build_tcn_fit_plan,
    canonical_hash,
    current_rss_bytes,
    directory_size,
    load_amended_protocol,
    load_split_manifest,
    read_json,
    sha256_file,
    utc_now,
)
from pm25_forecasting.deep.scientific import (
    RunLease,
    ScientificTCNExecutor,
    SuccessorBudgetPolicy,
    _absolute,
    _atomic_write_csv,
    _configure_logging,
    _read_ledger_state,
    _ReadOnlyLedgerView,
    assert_repository_root,
    inspect_run_state,
    probe_environment,
    process_lock_path,
    validate_environment,
    validate_scientific_boundaries,
)

LOG = logging.getLogger(__name__)
EXECUTION_MODE = "PHASE5B_SCIENTIFIC_GRU"
EXECUTION_CONTRACT = Path("configs/phase5b_gru_execution_v1.json")
PLAN_SCHEMA = "phase5b_gru_fit_plan_v1"
STAGE_COUNTS = {
    "epoch_selection": 18,
    "full_inner_refit": 18,
    "outer_refit": 54,
    "repeat": 1,
}
RUN_ID_PREFIX = "run_"


def build_gru_fit_plan(protocol: dict[str, Any], tcn_plan: dict[str, Any]) -> dict[str, Any]:
    """Create the exact GRU counterpart of the frozen, population-matched TCN plan."""
    candidate = next(c for c in protocol["training"]["candidates"] if c["id"] == "gru_01")
    config_hash = canonical_hash(candidate)
    fit_id_map: dict[str, str] = {}
    fits: list[dict[str, Any]] = []
    for source in tcn_plan["fits"]:
        record = copy.deepcopy(source)
        old_id = record.pop("fit_id")
        record.update(
            execution_mode="SCIENTIFIC_DEVELOPMENT_GRU",
            family="GRU",
            configuration_id="gru_01",
            configuration_hash=config_hash,
        )
        for key in ("epoch_source_fit_id", "repeat_of_fit_id"):
            if record.get(key) is not None:
                record[key] = fit_id_map[record[key]]
        record["fit_id"] = "fit_" + canonical_hash(_fit_identity(record))
        fit_id_map[old_id] = record["fit_id"]
        fits.append(record)
    identity = {
        "schema_version": PLAN_SCHEMA,
        "protocol_version": protocol["protocol_version"],
        "protocol_hash": canonical_hash(protocol),
        "family": "GRU",
        "configuration_id": "gru_01",
        "configuration_hash": config_hash,
        "stage_order": list(STAGE_COUNTS),
        "fits": fits,
    }
    plan = {
        **identity,
        "plan_id": canonical_hash(identity),
        "fit_count": len(fits),
        "maximum_fit_epochs": len(fits) * 30,
        "outer_scores_released": False,
        "final_holdout_access_allowed": False,
        "matched_population_plan_id": tcn_plan["plan_id"],
    }
    validate_gru_fit_plan(plan, protocol, tcn_plan)
    return plan


def validate_gru_fit_plan(
    plan: dict[str, Any],
    protocol: dict[str, Any],
    tcn_plan: dict[str, Any],
    expected_plan_id: str | None = None,
) -> None:
    """Reject any change beyond the frozen family/configuration substitution."""
    fits = plan["fits"]
    if plan["schema_version"] != PLAN_SCHEMA or len(fits) != 91:
        raise PlanMismatchError("Authorised GRU plan must contain exactly 91 fits")
    if plan["family"] != "GRU" or plan["configuration_id"] != "gru_01":
        raise PlanMismatchError("GRU family/configuration differs")
    if plan["fit_count"] != 91 or plan["maximum_fit_epochs"] != 2730:
        raise PlanMismatchError("GRU fit or fit-epoch ceiling differs")
    if [fit["sequence"] for fit in fits] != list(range(91)):
        raise PlanMismatchError("GRU fit order differs")
    if len({fit["fit_id"] for fit in fits}) != 91:
        raise PlanMismatchError("GRU fit IDs are not unique")
    counts = {stage: sum(fit["stage"] == stage for fit in fits) for stage in STAGE_COUNTS}
    if counts != STAGE_COUNTS:
        raise PlanMismatchError(f"GRU stage allocation differs: {counts}")
    candidate = next(c for c in protocol["training"]["candidates"] if c["id"] == "gru_01")
    if plan["configuration_hash"] != canonical_hash(candidate):
        raise PlanMismatchError("GRU configuration hash differs")
    permitted = {
        "fit_id",
        "execution_mode",
        "family",
        "configuration_id",
        "configuration_hash",
        "epoch_source_fit_id",
        "repeat_of_fit_id",
    }
    mapping = dict(
        zip((f["fit_id"] for f in tcn_plan["fits"]), (f["fit_id"] for f in fits), strict=True)
    )
    for source, fit in zip(tcn_plan["fits"], fits, strict=True):
        if fit["fit_id"] != "fit_" + canonical_hash(_fit_identity(fit)):
            raise PlanMismatchError("GRU fit identity no longer hashes to fit_id")
        if fit["family"] != "GRU" or fit["configuration_id"] != "gru_01":
            raise PlanMismatchError("Plan contains a non-GRU fit")
        if fit["max_epochs"] != 30 or fit["outer_score_access_allowed"]:
            raise PlanMismatchError("GRU epoch/outer-score boundary differs")
        if {k: v for k, v in source.items() if k not in permitted} != {
            k: v for k, v in fit.items() if k not in permitted
        }:
            raise PlanMismatchError("GRU plan changed a matched-information field")
        for dependency in ("epoch_source_fit_id", "repeat_of_fit_id"):
            expected = source.get(dependency)
            expected = None if expected is None else mapping[expected]
            if fit.get(dependency) != expected:
                raise PlanMismatchError("GRU dependency mapping differs")
    identity = {
        k: plan[k]
        for k in (
            "schema_version",
            "protocol_version",
            "protocol_hash",
            "family",
            "configuration_id",
            "configuration_hash",
            "stage_order",
            "fits",
        )
    }
    if plan["plan_id"] != canonical_hash(identity):
        raise PlanMismatchError("GRU plan identity differs")
    if plan["protocol_hash"] != canonical_hash(protocol):
        raise PlanMismatchError("GRU plan protocol differs")
    if plan["matched_population_plan_id"] != tcn_plan["plan_id"]:
        raise PlanMismatchError("GRU population anchor differs")
    if expected_plan_id is not None and plan["plan_id"] != expected_plan_id:
        raise PlanMismatchError("Generated GRU plan differs from the frozen plan")


def scientific_code_hash(root: Path, contract: dict[str, Any]) -> str:
    files = contract["run_identity"]["executor_code_files"]
    required = [
        "src/pm25_forecasting/deep/data.py",
        "src/pm25_forecasting/deep/models.py",
        "src/pm25_forecasting/deep/training.py",
        "src/pm25_forecasting/deep/orchestration.py",
        "src/pm25_forecasting/deep/scientific.py",
        "src/pm25_forecasting/deep/population.py",
        "src/pm25_forecasting/deep/gru_scientific.py",
        "scripts/run_phase5b_gru.py",
        "src/pm25_forecasting/features/pm25_features.py",
        "src/pm25_forecasting/evaluation/phase3b2_weather_comparison.py",
        "src/pm25_forecasting/forecasting/reconstruction.py",
    ]
    if files != required:
        raise PlanMismatchError("GRU executor code-file allowlist differs")
    return canonical_hash({name: sha256_file(root / name) for name in files})


def run_identity(
    contract: dict[str, Any], protocol: dict[str, Any], plan: dict[str, Any]
) -> dict[str, Any]:
    identity = {
        "schema_version": contract["run_identity"]["schema_version"],
        "executor_schema_version": contract["schema_version"],
        "protocol_version": protocol["protocol_version"],
        "protocol_hash": canonical_hash(protocol),
        "population_contract_sha256": contract["population_contract_sha256"],
        "predecessor_tcn_run_id": contract["budget_evidence"]["tcn_run_id"],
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


def _read_ledger_elapsed(path: Path) -> float:
    connection = sqlite3.connect(path)
    try:
        row = connection.execute(
            "SELECT value_json FROM metadata WHERE key = 'global_elapsed_seconds'"
        ).fetchone()
        if row is None:
            raise PlanMismatchError("Runtime ledger lacks global elapsed time")
        return float(json.loads(row[0]))
    finally:
        connection.close()


def validate_budget_evidence(root: Path, contract: dict[str, Any]) -> dict[str, Any]:
    evidence = contract["budget_evidence"]
    initial = _read_ledger_elapsed(root / evidence["initial_preparation_ledger"])
    training = _read_ledger_elapsed(root / evidence["tcn_training_ledger"])
    aggregation_record = read_json(root / evidence["tcn_aggregation_runtime"])
    aggregation = float(aggregation_record["elapsed_seconds"])
    expected = evidence["components_seconds"]
    actual = {
        "initial_preparation": initial,
        "tcn_training_ledger": training,
        "tcn_aggregation": aggregation,
    }
    if any(abs(actual[key] - float(expected[key])) > 1e-9 for key in actual):
        raise PlanMismatchError("Live Phase 5B runtime evidence differs")
    total = sum(actual.values())
    if abs(total - float(evidence["pre_gru_accounted_elapsed_seconds"])) > 1e-9:
        raise PlanMismatchError("Pre-GRU charged runtime arithmetic differs")
    if aggregation_record["training_ledger_elapsed_seconds"] != training:
        raise PlanMismatchError("Aggregation sidecar and TCN ledger differ")
    return {"status": "PASS", "components_seconds": actual, "accounted_seconds": total}


def load_frozen_execution(
    root: Path,
) -> tuple[
    dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any]
]:
    root = assert_repository_root(root)
    contract = read_json(root / EXECUTION_CONTRACT)
    if (
        contract.get("schema_version") != "phase5b_gru_execution_v1"
        or contract.get("scientific_execution_default") is not False
        or contract.get("final_holdout_access_allowed") is not False
        or contract.get("outer_score_release_requires_complete_family_lock") is not True
        or contract.get("outer_score_may_change_plan") is not False
        or contract.get("post_tcn_plan_expansion_allowed") is not False
    ):
        raise PlanMismatchError("GRU execution contract is not fail-closed")
    # Rebuild the archived matched-population anchor without reactivating the
    # obsolete TCN launch contract or requiring its historic executor hash.
    tcn_contract = read_json(root / "configs/phase5b_p1_6b2_tcn_execution_v2.json")
    runner_contract = read_json(root / tcn_contract["p1_6a_runner_contract"])
    protocol = load_amended_protocol(root, runner_contract)
    split_manifest = load_split_manifest(root, protocol)
    tcn_plan = build_tcn_fit_plan(protocol, split_manifest)
    tcn_frozen = root / tcn_contract["frozen_plan"]
    if (
        tcn_plan["plan_id"] != tcn_contract["expected_plan_id"]
        or sha256_file(tcn_frozen) != tcn_contract["frozen_plan_file_sha256"]
        or read_json(tcn_frozen) != tcn_plan
    ):
        raise PlanMismatchError("Archived TCN population anchor differs")
    from pm25_forecasting.deep.population import load_population_contract

    load_population_contract(root, tcn_contract, protocol, tcn_plan)
    if sha256_file(root / contract["active_amendment"]) != contract["active_amendment_sha256"]:
        raise PlanMismatchError("GRU amendment bytes differ")
    plan = build_gru_fit_plan(protocol, tcn_plan)
    validate_gru_fit_plan(plan, protocol, tcn_plan, contract["expected_plan_id"])
    frozen_path = root / contract["frozen_plan"]
    if (
        sha256_file(frozen_path) != contract["frozen_plan_file_sha256"]
        or read_json(frozen_path) != plan
    ):
        raise PlanMismatchError("Frozen GRU fit plan differs")
    if (
        scientific_code_hash(root, contract)
        != contract["run_identity"]["required_executor_code_hash"]
    ):
        raise PlanMismatchError("GRU executor code hash differs")
    budget = validate_budget_evidence(root, contract)
    identity = run_identity(contract, protocol, plan)
    if (
        identity["identity_hash"] != contract["run_identity"]["expected_identity_hash"]
        or identity["run_id"] != contract["run_identity"]["expected_run_id"]
    ):
        raise PlanMismatchError("Stable GRU run identity differs")
    return (
        contract,
        protocol,
        plan,
        split_manifest,
        tcn_plan,
        {"tcn_contract": tcn_contract, "budget": budget},
    )


def certify_gru_population(
    root: Path,
    protocol: dict[str, Any],
    tcn_plan: dict[str, Any],
    tcn_contract: dict[str, Any],
    gru_plan: dict[str, Any],
) -> Any:
    """Reuse the certified TCN population after proving cell-for-cell equivalence."""
    validate_gru_fit_plan(gru_plan, protocol, tcn_plan)
    from pm25_forecasting.deep.population import certify_population

    result = certify_population(root, tcn_contract, protocol, tcn_plan)
    result.audit = copy.deepcopy(result.audit)
    result.audit["gru_matched_population"] = {
        "status": "PASS",
        "gru_plan_id": gru_plan["plan_id"],
        "tcn_population_plan_id": tcn_plan["plan_id"],
        "cell_count": 91,
        "only_family_configuration_and_dependency_ids_differ": True,
    }
    return result


def scientific_run_root(
    root: Path, contract: dict[str, Any], protocol: dict[str, Any], plan: dict[str, Any]
) -> Path:
    return (
        root
        / "experiments/deep/phase5b_gru"
        / protocol["protocol_version"]
        / run_identity(contract, protocol, plan)["run_id"]
    )


def authorised_runtime(environment: dict[str, Any], contract: dict[str, Any]) -> dict[str, Any]:
    runtime = dict(environment["runtime_provenance"])
    runtime["scientific_execution_authorisation"] = {
        "schema_version": contract["schema_version"],
        "population_contract_sha256": contract["population_contract_sha256"],
        "executor_code_hash": contract["run_identity"]["required_executor_code_hash"],
        "predecessor_tcn_run_id": contract["budget_evidence"]["tcn_run_id"],
        "plan_id": contract["expected_plan_id"],
        "family": "GRU",
        "configuration_id": "gru_01",
        "fit_count": 91,
        "acknowledgement_sha256": hashlib.sha256(
            contract["required_acknowledgement"].encode()
        ).hexdigest(),
    }
    return runtime


def policies(contract: dict[str, Any]) -> tuple[BudgetPolicy, DiskPolicy]:
    budget, disk = contract["budget"], contract["disk"]
    return (
        SuccessorBudgetPolicy(
            predecessor_elapsed_seconds=contract["budget_evidence"][
                "pre_gru_accounted_elapsed_seconds"
            ],
            global_ceiling_seconds=budget["global_ceiling_hours"] * 3600,
            tcn_training_seconds=budget["gru_training_hours"] * 3600,
            variable_multiplier=budget["variable_overhead_multiplier"],
            tcn_fixed_seconds=budget["gru_fixed_overhead_hours"] * 3600,
            reserved_following_family_seconds=0,
            per_fit_ceiling_seconds=budget["per_fit_ceiling_hours"] * 3600,
            rss_ceiling_bytes=budget["process_rss_ceiling_gib"] * 2**30,
            planned_fit_count=91,
        ),
        DiskPolicy(
            expected_typical_bytes=disk["expected_typical_generated_bytes"],
            maximum_artifact_bytes=disk["expected_maximum_generated_artifact_gib"] * 2**30,
            post_run_free_floor_bytes=disk["required_post_run_free_floor_gib"] * 2**30,
        ),
    )


def _physical_memory_bytes() -> int | None:
    if os.name != "nt":
        return None
    import ctypes

    class MemoryStatus(ctypes.Structure):
        _fields_ = [
            ("length", ctypes.c_ulong),
            ("load", ctypes.c_ulong),
            ("total_physical", ctypes.c_ulonglong),
            ("available_physical", ctypes.c_ulonglong),
            ("total_page", ctypes.c_ulonglong),
            ("available_page", ctypes.c_ulonglong),
            ("total_virtual", ctypes.c_ulonglong),
            ("available_virtual", ctypes.c_ulonglong),
            ("available_extended", ctypes.c_ulonglong),
        ]

    status = MemoryStatus()
    status.length = ctypes.sizeof(status)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        raise ResourceConditionError("Windows physical-memory probe failed")
    return int(status.total_physical)


def build_preflight_report(
    root: Path,
    *,
    acknowledgement: str | None = None,
    environment_probe: Callable[[Path], dict[str, Any]] = probe_environment,
    ignore_process_lock: bool = False,
) -> tuple[dict[str, Any], tuple[Any, ...]]:
    """Run every live GRU gate without creating a run root or starting training."""
    contract, protocol, plan, splits, tcn_plan, evidence = load_frozen_execution(root)
    boundaries = validate_scientific_boundaries(contract, protocol, plan)
    population = certify_gru_population(root, protocol, tcn_plan, evidence["tcn_contract"], plan)
    environment = validate_environment(root, contract, environment_probe(root))
    required_free_vram = contract["environment"]["required_free_vram_gib"] * 2**30
    available_free_vram = environment["vram"]["free_bytes"]
    vram_safe = available_free_vram is not None and available_free_vram >= required_free_vram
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
    rows = (
        _read_ledger_state(layout.ledger)[1]
        if state["exists"]
        else [{"status": "PENDING", "elapsed_seconds": 0.0} for _ in range(91)]
    )
    raw_budget = budget_policy.snapshot(_ReadOnlyLedgerView(rows, state["global_elapsed_seconds"]))
    current_bytes = directory_size(run_root) if run_root.exists() else 0
    disk = disk_policy.snapshot(root, current_bytes)
    budget = contract["budget"]
    pre_gru_hours = evidence["budget"]["accounted_seconds"] / 3600
    projected_hours = raw_budget["projected_global_runtime_seconds"] / 3600
    gates = {
        "population_certification": population.audit["status"] == "PASS",
        "matched_information": population.audit["gru_matched_population"]["status"] == "PASS",
        "frozen_plan": True,
        "environment_identity": True,
        "free_vram": vram_safe,
        "disk": bool(disk["safe"]),
        "budget": bool(raw_budget["safe"]),
        "data_boundaries": True,
        "holdout_guard_configured": True,
        "new_launch_state": bool(state["valid_for_initial_launch"]),
        "resume_state": bool(state["valid_for_resume"]),
    }
    identity = run_identity(contract, protocol, plan)
    report = {
        "schema_version": "phase5b_gru_preflight_v1",
        "generated_at_local": datetime.now().astimezone().isoformat(timespec="seconds"),
        "project_title": contract["project_title"],
        "project_subtitle": contract["project_subtitle"],
        "mode": "DRY_RUN_NO_TRAINING",
        "scientific_training_started": False,
        "scientific_fits_executed": 0,
        "outer_validation_evaluated": False,
        "final_holdout_accessed": False,
        "repository_root": str(root.resolve()),
        "frozen_plan": {
            "path": contract["frozen_plan"],
            "family": "GRU",
            "configuration_id": "gru_01",
            "configuration_hash": plan["configuration_hash"],
            "fit_count": 91,
            "maximum_fit_epochs": 2730,
            "max_epochs_per_fit": 30,
            "plan_id": plan["plan_id"],
            "fit_ids": [fit["fit_id"] for fit in plan["fits"]],
            "stage_fit_counts": STAGE_COUNTS,
            "horizons_hours": protocol["scope"]["horizons_hours"],
            "outer_folds": protocol["scope"]["outer_folds"],
            "search_seed": protocol["training"]["search_seed"],
            "outer_seeds": protocol["training"]["outer_seeds"],
        },
        "run_identity": {**identity, "run_root": str(run_root.resolve())},
        "environment": {
            **environment,
            "memory": {
                "physical_total_bytes": _physical_memory_bytes(),
                "current_process_rss_bytes": current_rss_bytes(),
                "process_rss_ceiling_bytes": budget["process_rss_ceiling_gib"] * 2**30,
                "windows_ctypes_rss_reader": True,
            },
            "live_vram_gate": {
                "free_bytes": available_free_vram,
                "required_free_bytes": required_free_vram,
                "required_free_gib": contract["environment"]["required_free_vram_gib"],
                "safe": vram_safe,
                "basis": "conservative headroom matched to the previously validated scientific TCN host preflight",
            },
            "deterministic_inference": {
                "deterministic_algorithms": True,
                "cudnn_benchmark": False,
                "cudnn_deterministic": True,
                "matmul_tf32": False,
                "cudnn_tf32": False,
            },
        },
        "disk": {
            **disk,
            "current_free_gib": disk["current_free_bytes"] / 2**30,
            "required_start_free_gib": disk_policy.required_start_free_bytes / 2**30,
            "required_post_run_free_floor_gib": disk_policy.post_run_free_floor_bytes / 2**30,
        },
        "budget": {
            "status": "PASS" if raw_budget["safe"] else "FAIL",
            "tcn_actual_and_charged_hours": pre_gru_hours,
            "tcn_runtime_components_seconds": evidence["budget"]["components_seconds"],
            "gru_training_hours": budget["gru_training_hours"],
            "gru_variable_overhead_hours": budget["gru_variable_overhead_hours"],
            "gru_fixed_overhead_hours": budget["gru_fixed_overhead_hours"],
            "gru_reserved_hours": budget["gru_reserved_hours"],
            "projected_total_hours": projected_hours,
            "global_ceiling_hours": budget["global_ceiling_hours"],
            "remaining_margin_hours": budget["global_ceiling_hours"] - projected_hours,
            "unused_tcn_allowance_reallocated": False,
            "raw_guard_snapshot": raw_budget,
        },
        "population_certification": population.audit,
        "data_boundaries": boundaries,
        "holdout_safety": {
            "status": "PASS",
            "bounded_development_prefix_only": True,
            "maximum_request_end_exclusive": contract["development_prefix_loader_end"],
            "final_holdout_status": protocol["scope"]["holdout_status"],
            "final_holdout_access_allowed": False,
        },
        "run_state": state,
        "scientific_execution_acknowledgement": {
            "required": True,
            "received_and_exact": acknowledgement == contract["required_acknowledgement"],
            "launch_enabled_by_this_dry_run": False,
            "required_value": contract["required_acknowledgement"],
        },
        "available_modes": ["dry-run", "launch", "resume"],
        "hardened_controls": {
            "versioned_bounded_population": True,
            "deterministic_plan_and_run_ids": True,
            "holdout_guard": True,
            "resumable_transactional_ledger": True,
            "atomic_checksummed_checkpoints": True,
            "completed_fit_skip": True,
            "windows_rss_ctypes_fix": True,
            "rss_ceiling_gib": 12,
            "disk_and_global_runtime_guards": True,
            "deterministic_inference_tf32_disabled": True,
            "windows_safe_publication": True,
            "aggregation_only_recovery": True,
            "fixed_repeat_validation": True,
        },
        "gates": gates,
        "dry_run_safe": all(
            gates[k]
            for k in (
                "population_certification",
                "matched_information",
                "frozen_plan",
                "environment_identity",
                "free_vram",
                "disk",
                "budget",
                "data_boundaries",
                "holdout_guard_configured",
            )
        ),
    }
    return report, (contract, protocol, plan, splits, tcn_plan, evidence)


class GRULongRunOrchestrator(LongRunOrchestrator):
    """Family-specific lock and explicit authorisation around shared hardened machinery."""

    def run(self, executor: Any, max_completions: int | None = None) -> dict[str, Any]:
        if self.plan["schema_version"] != PLAN_SCHEMA or not self.scientific_execution_authorised:
            raise LedgerStateError("GRU scientific execution is not authorised")
        return super().run(executor, max_completions)

    def create_family_lock(self) -> dict[str, Any]:
        if self.plan["schema_version"] != PLAN_SCHEMA or self.ledger.counts() != {
            "PENDING": 0,
            "RUNNING": 0,
            "INTERRUPTED": 0,
            "FAILED": 0,
            "COMPLETE": 91,
        }:
            raise LedgerStateError("All 91 GRU fits must be complete before family lock")
        self.validate_completed_checkpoints()
        rows = self.ledger.rows()
        lock = {
            "schema_version": "phase5b_gru_family_lock_v1",
            "plan_id": self.plan["plan_id"],
            "config_hash": self.config_hash,
            "runtime_provenance_hash": self.runtime_hash,
            "fit_count": 91,
            "checkpoint_hashes": [row["checkpoint_hash"] for row in rows],
            "created_at_utc": utc_now(),
            "outer_scores_released": False,
        }
        lock["lock_hash"] = canonical_hash({k: v for k, v in lock.items() if k != "lock_hash"})
        path = self.layout.locks / "gru_family.lock.json"
        if path.exists():
            existing = read_json(path)
            if (
                existing["plan_id"] != lock["plan_id"]
                or existing["checkpoint_hashes"] != lock["checkpoint_hashes"]
            ):
                raise LedgerStateError("Existing GRU family lock differs")
            return existing
        atomic_write_json(path, lock)
        return lock

    def assert_outer_score_release_allowed(self) -> dict[str, Any]:
        path = self.layout.locks / "gru_family.lock.json"
        if not path.exists():
            raise LedgerStateError("GRU outer scores require the complete family lock")
        lock = read_json(path)
        expected = canonical_hash({k: v for k, v in lock.items() if k != "lock_hash"})
        if lock.get("lock_hash") != expected or lock.get("outer_scores_released") is not False:
            raise LedgerStateError("GRU family lock is invalid")
        self.create_family_lock()
        return lock


class _TrainingAdapter:
    def __init__(self, wrapped: Any) -> None:
        self.wrapped = wrapped

    def __getattr__(self, name: str) -> Any:
        return getattr(self.wrapped, name)

    def save_checkpoint(self, *args: Any, **kwargs: Any) -> Any:
        kwargs["purpose"] = "PHASE5B_SCIENTIFIC_GRU"
        return self.wrapped.save_checkpoint(*args, **kwargs)


class ScientificGRUExecutor(ScientificTCNExecutor):
    """GRU adapter reusing the validated data, fit, checkpoint, and metric primitives."""

    def __init__(
        self,
        root: Path,
        contract: dict[str, Any],
        protocol: dict[str, Any],
        plan: dict[str, Any],
        split_manifest: dict[str, Any],
        layout: RunLayout,
        runtime: dict[str, Any],
        tcn_plan: dict[str, Any],
        tcn_contract: dict[str, Any],
    ) -> None:
        super().__init__(root, contract, protocol, plan, split_manifest, layout, runtime)
        self.tcn_plan = tcn_plan
        self.tcn_contract = tcn_contract

    def prepare(self) -> dict[str, Any]:
        if self.prepared:
            return self.audit
        population = certify_gru_population(
            self.root, self.protocol, self.tcn_plan, self.tcn_contract, self.plan
        )
        self.data_api = __import__("pm25_forecasting.deep.data", fromlist=["*"])
        self.training_api = _TrainingAdapter(
            __import__("pm25_forecasting.deep.training", fromlist=["*"])
        )
        self.torch = __import__("torch")
        self.pd = __import__("pandas")
        self.builder, self.data, self.splits, self.references = (
            population.builder,
            population.data,
            population.splits,
            population.references,
        )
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
        return ScientificTCNExecutor._metric_rows(
            dataset, predictions, "GRU" if label == "TCN" else label
        )

    def evaluate_after_family_lock(self, runner: GRULongRunOrchestrator) -> dict[str, Any]:
        """Release matched GRU/FG0/persistence metrics only after 91-fit lock."""
        family_lock = runner.assert_outer_score_release_allowed()
        self.prepare()
        summary_path = self.layout.summaries / "gru_scientific_run_summary.json"
        release_path = self.layout.locks / "gru_outer_score_release.json"
        if summary_path.is_file():
            existing, release = read_json(summary_path), read_json(release_path)
            if (
                existing.get("plan_id") != self.plan["plan_id"]
                or existing.get("family_lock_hash") != family_lock["lock_hash"]
                or release.get("family_lock_hash") != family_lock["lock_hash"]
                or release.get("outer_metrics_sha256")
                != sha256_file(self.layout.metrics / "outer_metrics.csv")
                or release.get("outer_predictions_sha256")
                != sha256_file(self.layout.metrics / "outer_predictions.csv")
                or release.get("outer_metric_summary_sha256")
                != sha256_file(self.layout.metrics / "outer_metric_summary.csv")
            ):
                raise LedgerStateError("Existing GRU aggregate binding differs")
            return existing
        import numpy as np

        data, training = self.data_api, self.training_api
        metric_records: list[dict[str, Any]] = []
        prediction_frames: list[Any] = []
        primary_predictions: dict[str, Any] = {}
        session_id, _ = runner.ledger.begin_session()
        session_started = time.perf_counter()
        try:
            for fit in self.plan["fits"]:
                if fit["stage"] not in {"outer_refit", "repeat"}:
                    continue
                runner.budget.assert_safe(runner.ledger)
                runner.disk.assert_safe(self.layout.root, directory_size(self.layout.root))
                model, metadata = training.load_checkpoint(
                    self.layout.checkpoints / fit["fit_id"], self.protocol, "cuda"
                )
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
                        original = self.pd.read_csv(
                            self.layout.metrics
                            / "outer"
                            / fit["repeat_of_fit_id"]
                            / "predictions.csv"
                        ).gru_prediction.to_numpy()
                    difference = np.abs(predictions - original)
                    repeat = {
                        "schema_version": "phase5b_gru_repeat_check_v1",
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
                        raise ValueError("GRU fixed repeat prediction reproducibility failed")
                    atomic_write_json(self.layout.metrics / "repeat_check.json", repeat)
                    continue
                primary_predictions[fit["fit_id"]] = predictions
                reference = self.references[(fit["outer_fold"], fit["horizon_hours"])]
                keys = ["issue_time_sgt", "target_time_sgt", "region", "target_pm25_ugm3"]
                aligned = dataset.rows[keys].merge(
                    reference[keys + ["prediction"]],
                    on=keys,
                    how="left",
                    sort=False,
                    validate="one_to_one",
                )
                fg0 = aligned.prediction.to_numpy(dtype=np.float64)
                if len(aligned) != len(dataset) or not np.isfinite(fg0).all():
                    raise ValueError("FG0 comparison predictions do not align exactly")
                positions = self.builder.times.get_indexer(dataset.rows.issue_time_sgt)
                persistence = self.builder.values[positions - 1, dataset.region_ids]
                if not np.isfinite(persistence).all():
                    raise ValueError("Persistence comparison contains missing values")
                frame = dataset.rows.copy()
                frame["outer_fold"], frame["seed"], frame["fit_id"] = (
                    fit["outer_fold"],
                    fit["seed"],
                    fit["fit_id"],
                )
                (
                    frame["gru_prediction"],
                    frame["fg0_prediction"],
                    frame["persistence_prediction"],
                ) = predictions, fg0, persistence
                records = []
                for label, values in (
                    ("GRU", predictions),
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
                for region in ("north", "south", "east", "west", "central", "macro_equal_regions"):
                    gru, fg0_row, persistence_row = (
                        indexed[("GRU", region)],
                        indexed[("XGBoost_FG0_PM25", region)],
                        indexed[("Persistence", region)],
                    )
                    gru["paired_fg0_mae_delta"] = gru["mae"] - fg0_row["mae"]
                    gru["persistence_mae_skill"] = (
                        1.0 - gru["mae"] / persistence_row["mae"]
                        if persistence_row["mae"] > 0
                        else None
                    )
                cell_dir = self.layout.metrics / "outer" / fit["fit_id"]
                partial = self.layout.metrics / ".partial" / f"{fit['fit_id']}.{time.time_ns()}"
                if cell_dir.exists():
                    existing = read_json(cell_dir / "evaluation_manifest.json")
                    if (
                        existing.get("family_lock_hash") != family_lock["lock_hash"]
                        or existing.get("prediction_sha256")
                        != sha256_file(cell_dir / "predictions.csv")
                        or existing.get("metrics_sha256") != sha256_file(cell_dir / "metrics.csv")
                    ):
                        raise LedgerStateError("Existing GRU outer evaluation cell differs")
                else:
                    partial.mkdir(parents=True, exist_ok=False)
                    _atomic_write_csv(frame, partial / "predictions.csv")
                    _atomic_write_csv(self.pd.DataFrame(records), partial / "metrics.csv")
                    atomic_write_json(
                        partial / "evaluation_manifest.json",
                        {
                            "schema_version": "phase5b_gru_outer_evaluation_cell_v1",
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
                        "12 GiB process RSS ceiling reached during GRU outer evaluation"
                    )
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
            "schema_version": "phase5b_gru_outer_score_release_v1",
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
        atomic_write_json(release_path, release)
        summary = {
            "schema_version": "phase5b_gru_scientific_summary_v1",
            "plan_id": self.plan["plan_id"],
            "family": "GRU",
            "configuration_id": "gru_01",
            "fit_count": 91,
            "maximum_fit_epochs": 2730,
            "ledger_counts": runner.ledger.counts(),
            "family_lock_hash": family_lock["lock_hash"],
            "outer_scores_released_after_family_lock": True,
            "outer_fit_count_evaluated": 54,
            "plan_mutated": False,
            "final_holdout_accessed": False,
            "release_manifest": "locks/gru_outer_score_release.json",
            "outer_metrics": "metrics/outer_metrics.csv",
            "outer_predictions": "metrics/outer_predictions.csv",
            "outer_metric_summary": "metrics/outer_metric_summary.csv",
        }
        atomic_write_json(summary_path, summary)
        runner.write_snapshot()
        return summary


def require_scientific_acknowledgement(contract: dict[str, Any], value: str | None) -> None:
    if value != contract["required_acknowledgement"]:
        raise PermissionError(
            "GRU scientific execution remains blocked: exact acknowledgement required"
        )


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("dry-run", "launch", "resume"))
    parser.add_argument("--acknowledge-scientific-execution")
    parser.add_argument("--output", type=Path)
    return parser.parse_args(argv)


def main(
    argv: list[str] | None = None,
    *,
    root: Path | None = None,
    environment_probe: Callable[[Path], dict[str, Any]] = probe_environment,
    runner_factory: Callable[..., GRULongRunOrchestrator] = GRULongRunOrchestrator,
    executor_factory: Callable[..., ScientificGRUExecutor] = ScientificGRUExecutor,
) -> int:
    args = parse_args(argv)
    root = assert_repository_root(root or Path(__file__).resolve().parents[3])
    if args.mode != "dry-run" and args.output is not None:
        raise ValueError("--output is available only for dry-run")
    if args.mode in {"launch", "resume"}:
        require_scientific_acknowledgement(
            read_json(root / EXECUTION_CONTRACT), args.acknowledge_scientific_execution
        )
    report, frozen = build_preflight_report(
        root,
        acknowledgement=args.acknowledge_scientific_execution,
        environment_probe=environment_probe,
    )
    contract, protocol, plan, split_manifest, tcn_plan, evidence = frozen
    run_root = Path(report["run_identity"]["run_root"])
    if args.mode == "dry-run":
        if args.output is not None:
            output = _absolute(root, args.output).resolve()
            required = (root / "reports/tables/phase5b_gru_preflight.json").resolve()
            if output != required:
                raise ValueError("Dry-run output must be the versioned GRU preflight report")
            atomic_write_json(output, report)
        print(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False))
        return 0 if report["dry_run_safe"] else 1
    state = report["run_state"]
    if args.mode == "launch" and not state["valid_for_initial_launch"]:
        raise LedgerStateError("GRU launch requires an absent deterministic run root")
    if args.mode == "resume" and not state["valid_for_resume"]:
        raise LedgerStateError("GRU resume requires the exact existing run")
    if not report["dry_run_safe"]:
        raise ResourceConditionError("GRU scientific launch gates did not pass")
    runtime = authorised_runtime(report["environment"], contract)
    layout, (budget, disk) = RunLayout(run_root), policies(contract)
    with RunLease(process_lock_path(run_root)):
        second, _ = build_preflight_report(
            root,
            acknowledgement=args.acknowledge_scientific_execution,
            environment_probe=environment_probe,
            ignore_process_lock=True,
        )
        if args.mode == "launch" and not second["run_state"]["valid_for_initial_launch"]:
            raise LedgerStateError("GRU state changed before launch")
        if args.mode == "resume" and not second["run_state"]["valid_for_resume"]:
            raise LedgerStateError("GRU state changed before resume")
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
            atomic_write_json(
                layout.root / "manifest/scientific_run_identity.json",
                {
                    **run_identity(contract, protocol, plan),
                    "run_root": str(layout.root.resolve()),
                    "execution_contract": EXECUTION_CONTRACT.as_posix(),
                    "execution_contract_sha256": sha256_file(root / EXECUTION_CONTRACT),
                    "final_holdout_access_allowed": False,
                },
            )
            executor = executor_factory(
                root,
                contract,
                protocol,
                plan,
                split_manifest,
                layout,
                runtime,
                tcn_plan,
                evidence["tcn_contract"],
            )
            started = time.perf_counter()
            try:
                executor.prepare()
            finally:
                runner.ledger.charge_external_elapsed(
                    time.perf_counter() - started, "SCIENTIFIC_DEVELOPMENT_INPUT_PREPARATION"
                )
                runner.write_snapshot()
            LOG.info("Starting/resuming exact GRU plan %s", plan["plan_id"])
            result = runner.run(executor)
            if result["remaining_fit_count"] == 0:
                runner.create_family_lock()
                result["aggregate"] = executor.evaluate_after_family_lock(runner)
            atomic_write_json(layout.summaries / "latest_runner_result.json", result)
            print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))
        finally:
            runner.close()
    return 0

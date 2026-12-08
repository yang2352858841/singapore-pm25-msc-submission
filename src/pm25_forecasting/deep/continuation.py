"""B4 monitor-only successor with explicitly attested checkpoint inheritance.

Dry-run reads bounded development inputs and checkpoint state, never runs a fit
or creates a scientific run. The predecessor is always immutable evidence.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import shutil
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path

from pm25_forecasting.deep import orchestration as orch
from pm25_forecasting.deep import scientific

VERSION = "phase5b_p1_6b4_monitor_continuation_v1"
HOTFIX = "windows_rss_reusable_ctypes_v1"
CONFIG = "configs/phase5b_p1_6b4_tcn_continuation_v1.json"
ATTESTATION = "experiments/manifests/phase5b_p1_6b4_predecessor_attestation.json"
PREFLIGHT = "reports/tables/phase5b_p1_6b4_successor_preflight.json"
PREDECESSOR = "run_cb3acf5a487bfdb9b829"
PREDECESSOR_ROOT = (
    "experiments/deep/phase5b_tcn/phase5b_deep_temporal_v1_1_compute_amendment/" + PREDECESSOR
)
LEGACY_CONFIG = "configs/phase5b_p1_6b2_tcn_execution_v2.json"
NEW_CODE = [
    "src/pm25_forecasting/deep/orchestration.py",
    "src/pm25_forecasting/deep/continuation.py",
    "scripts/run_phase5b_p1_6b4_tcn.py",
]


def require(condition: bool, message: str) -> None:
    if not condition:
        raise orch.PlanMismatchError(message)


def orchestration_scientific_ast(path: Path) -> str:
    """Only the RSS implementation may differ from the original orchestration."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    tree.body = [
        node
        for node in tree.body
        if not isinstance(node, ast.FunctionDef)
        or node.name not in {"current_rss_bytes", "_windows_rss_reader"}
    ]
    return hashlib.sha256(ast.dump(tree, include_attributes=False).encode()).hexdigest()


def read_ledger(path: Path, *, immutable: bool = True) -> tuple[dict, list[dict]]:
    """Read-only inspection; the preserved predecessor additionally stays immutable."""
    wal = Path(str(path) + "-wal")
    require(
        not immutable or not wal.exists() or wal.stat().st_size == 0,
        "Active WAL blocks immutable predecessor inspection",
    )
    connection = sqlite3.connect(
        f"file:{path.resolve().as_posix()}?mode=ro" + ("&immutable=1" if immutable else ""),
        uri=True,
    )
    connection.row_factory = sqlite3.Row
    try:
        meta = {
            r["key"]: json.loads(r["value_json"])
            for r in connection.execute("SELECT * FROM metadata")
        }
        # Extract only frozen epoch decisions, never model-performance values.
        rows = [
            dict(r)
            for r in connection.execute(
                "SELECT sequence,fit_id,status,family,configuration_id,stage,horizon_hours,"
                "outer_fold,seed,start_time_utc,completion_time_utc,checkpoint_path,checkpoint_hash,"
                "config_hash,data_split_identity,runtime_provenance_hash,elapsed_seconds,"
                "attempt_count,failure_message,plan_record_json,"
                "json_extract(result_json,'$.selected_epoch') selected_epoch,"
                "json_extract(result_json,'$.epochs_completed') epochs_completed,"
                "json_extract(result_json,'$.inherited_from_predecessor') inherited_from_predecessor,"
                "json_extract(result_json,'$.predecessor_run_id') predecessor_run_id FROM fits ORDER BY sequence"
            )
        ]
    finally:
        connection.close()
    return meta, rows


def counts(rows: list[dict]) -> dict[str, int]:
    return {
        s: sum(r["status"] == s for r in rows)
        for s in ("COMPLETE", "INTERRUPTED", "FAILED", "PENDING", "RUNNING")
    }


@dataclass
class Context:
    root: Path
    contract: dict
    legacy: dict
    protocol: dict
    plan: dict
    splits: dict
    attestation: dict

    @property
    def identity(self) -> dict:
        value = {
            "schema_version": VERSION,
            "monitor_hotfix_version": HOTFIX,
            "predecessor_run_id": PREDECESSOR,
            "predecessor_attestation_sha256": self.contract["attestation_sha256"],
            "plan_id": self.plan["plan_id"],
            "protocol_hash": orch.canonical_hash(self.protocol),
            "amendment_sha256": self.legacy["active_amendment_sha256"],
            "population_contract_sha256": self.legacy["population_contract_sha256"],
            "unchanged_scientific_code_hash": orch.canonical_hash(
                self.contract["unchanged_source_sha256"]
            ),
            "successor_code_hash": orch.canonical_hash(self.contract["successor_source_sha256"]),
            "required_runtime_hash": self.legacy["environment"]["required_runtime_provenance_hash"],
        }
        digest = orch.canonical_hash(value)
        return {"identity": value, "identity_hash": digest, "run_id": "run_" + digest[:20]}

    @property
    def run_root(self) -> Path:
        return self.root / Path(PREDECESSOR_ROOT).parent / self.identity["run_id"]

    @property
    def acknowledgement(self) -> str:
        return "AUTHORISE_B4_CONTINUE_34_FITS_" + self.identity["identity_hash"]

    def runtime(self, environment: dict) -> dict:
        result = scientific.authorised_runtime(environment, self.legacy)
        result["scientific_execution_authorisation"]["executor_code_hash"] = (
            scientific.scientific_code_hash(self.root, self.legacy)
        )
        result["scientific_execution_authorisation"]["acknowledgement_sha256"] = hashlib.sha256(
            self.acknowledgement.encode()
        ).hexdigest()
        result["scientific_continuation"] = self.identity
        return result


def load_context(root: Path, *, verify_successor_code: bool = True) -> Context:
    root = scientific.assert_repository_root(root)
    contract = orch.read_json(root / CONFIG)
    require(
        contract["schema_version"] == VERSION and contract["monitor_hotfix_version"] == HOTFIX,
        "Unknown monitor continuation schema",
    )
    require(contract["predecessor_run_id"] == PREDECESSOR, "Predecessor identity differs")
    require(
        orch.sha256_file(root / LEGACY_CONFIG) == contract["legacy_execution_sha256"],
        "Historical execution contract changed",
    )
    legacy = orch.read_json(root / LEGACY_CONFIG)
    for name, digest in contract["unchanged_source_sha256"].items():
        require(
            name in legacy["run_identity"]["executor_code_files"]
            and orch.sha256_file(root / name) == digest,
            f"Scientific source changed: {name}",
        )
    require(
        set(contract["unchanged_source_sha256"])
        == set(legacy["run_identity"]["executor_code_files"]) - {NEW_CODE[0]},
        "Scientific source allowlist differs",
    )
    require(
        orch.canonical_hash(
            {
                **contract["unchanged_source_sha256"],
                NEW_CODE[0]: contract["original_orchestration_sha256"],
            }
        )
        == legacy["run_identity"]["required_executor_code_hash"],
        "Historical scientific source anchor differs",
    )
    require(
        orchestration_scientific_ast(root / NEW_CODE[0])
        == contract["orchestration_without_monitor_ast_sha256"],
        "Non-monitor orchestration logic changed",
    )
    if verify_successor_code:
        require(
            set(contract["successor_source_sha256"]) == set(NEW_CODE),
            "Successor source allowlist differs",
        )
        for name, digest in contract["successor_source_sha256"].items():
            require(orch.sha256_file(root / name) == digest, f"Successor source changed: {name}")
    runner_path = root / legacy["p1_6a_runner_contract"]
    require(
        orch.sha256_file(runner_path) == legacy["p1_6a_runner_contract_sha256"],
        "Runner contract changed",
    )
    p1 = orch.read_json(runner_path)
    protocol = orch.load_amended_protocol(root, p1)
    splits = orch.load_split_manifest(root, protocol)
    plan = orch.build_tcn_fit_plan(protocol, splits)
    orch.validate_tcn_fit_plan(plan, protocol, legacy["expected_plan_id"])
    require(
        orch.sha256_file(root / legacy["frozen_plan"]) == legacy["frozen_plan_file_sha256"]
        and orch.read_json(root / legacy["frozen_plan"]) == plan,
        "Frozen plan changed",
    )
    require(
        plan["fit_count"] == 91
        and plan["maximum_fit_epochs"] == 2730
        and legacy["budget"]["process_rss_ceiling_gib"] == 12
        and protocol["budget"]["max_process_rss_gib"] == 12,
        "Scientific/resource allocation changed",
    )
    scientific.validate_budget_contract(legacy, p1)
    scientific.validate_scientific_boundaries(legacy, protocol, plan)
    from pm25_forecasting.deep.population import load_population_contract

    load_population_contract(root, legacy, protocol, plan)
    require(
        orch.sha256_file(root / ATTESTATION) == contract["attestation_sha256"],
        "Predecessor attestation changed",
    )
    attestation = orch.read_json(root / ATTESTATION)
    context = Context(root, contract, legacy, protocol, plan, splits, attestation)
    if verify_successor_code:
        require(
            context.identity["identity_hash"] == contract["expected_identity_hash"],
            "Successor identity differs",
        )
        require(context.identity["run_id"] != PREDECESSOR, "Successor must not recycle predecessor")
    return context


def validate_checkpoint(
    context: Context,
    row: dict,
    directory: Path,
    runtime_hash: str,
    expected_code_hash: str,
    *,
    check_tensors: bool = True,
) -> None:
    """Validate scientific identity and non-pickle tensor schema without inference."""
    fit = context.plan["fits"][row["sequence"]]
    require(row["fit_id"] == fit["fit_id"], "Inherited fit mapping differs")
    digest = orch.validate_checkpoint_bundle(directory, fit, runtime_hash)
    require(digest == row["checkpoint_hash"], "Inherited checkpoint digest differs")
    metadata = orch.read_json(directory / "metadata.json")
    stage = {
        "epoch_selection": "epoch",
        "full_inner_refit": "inner",
        "outer_refit": "outer",
        "repeat": "outer",
    }[fit["stage"]]
    candidate = next(
        c for c in context.protocol["training"]["candidates"] if c["id"] == fit["configuration_id"]
    )
    expected = {
        "fit_id": fit["fit_id"],
        "plan_id": context.plan["plan_id"],
        "family": "TCN",
        "fold": fit["outer_fold"],
        "horizon": fit["horizon_hours"],
        "seed": fit["seed"],
        "lookback": 168,
        "architecture": candidate,
        "code_hash": expected_code_hash,
        "protocol_hash": orch.canonical_hash(context.protocol),
        "validation_role": fit["validation_role"],
        "outer_validation_used_during_fit": False,
        "training_interval": fit["training_interval"],
        "input_schema_hash": orch.canonical_hash(context.protocol["representation"]),
    }
    require(
        all(metadata.get(k) == v for k, v in expected.items()),
        "Checkpoint scientific metadata differs",
    )
    require(
        orch.canonical_hash(metadata["package_versions"]) == runtime_hash,
        "Checkpoint runtime differs",
    )
    population = orch.read_json(context.root / context.legacy["population_contract"])
    cell = next(
        c
        for c in population["identity"]["stages"]
        if (c["fold"], c["horizon_hours"], c["stage"])
        == (fit["outer_fold"], fit["horizon_hours"], stage)
    )
    scaler = metadata["scaler"]
    require(
        scaler["stage"] == stage
        and scaler["config_hash"] == fit["configuration_hash"]
        and scaler["training_row_hash"] == cell["training"]["row_hash"]
        and metadata["source_lineage"]["population_contract_sha256"]
        == context.legacy["population_contract_sha256"],
        "Checkpoint stage/data/population identity differs",
    )
    require(
        all(
            scaler[k] == expected[k]
            for k in (
                "fit_id",
                "plan_id",
                "fold",
                "horizon",
                "code_hash",
                "protocol_hash",
                "training_interval",
            )
        )
        and scaler["source_lineage"] == metadata["source_lineage"],
        "Scaler identity differs",
    )
    history = population["identity"]["history"]
    require(
        all(
            metadata["source_lineage"][k] == history[k]
            for k in ("row_count", "frame_hash", "missingness_hash")
        ),
        "Checkpoint bounded history identity differs",
    )
    require(
        orch.sha256_file(directory / "weights.npz") == metadata["weights_sha256"],
        "Tensor bytes changed",
    )
    if check_tensors:
        import numpy as np

        from pm25_forecasting.deep.models import build_model

        expected_state = build_model(candidate, context.protocol).state_dict()
        with np.load(directory / "weights.npz", allow_pickle=False) as arrays:
            require(set(arrays.files) == set(expected_state), "Tensor keys differ")
            for key, tensor in expected_state.items():
                value = arrays[key]
                require(
                    value.shape == tuple(tensor.shape)
                    and value.dtype == np.float32
                    and bool(np.isfinite(value).all()),
                    "Tensor state shape/dtype/finiteness differs",
                )


def validate_predecessor(context: Context, *, check_tensors: bool = True) -> list[dict]:
    base = context.root / PREDECESSOR_ROOT
    evidence = context.attestation
    require(evidence["run_id"] == PREDECESSOR, "Attested predecessor differs")
    for name, digest in evidence["file_sha256"].items():
        path = base / name
        require(
            path.resolve().is_relative_to(base.resolve()) and not path.is_symlink(),
            "Unsafe predecessor member",
        )
        require(orch.sha256_file(path) == digest, f"Predecessor evidence changed: {name}")
    meta, rows = read_ledger(base / "ledger/fit_ledger.sqlite")
    require(
        meta == evidence["ledger_metadata"] and rows == evidence["fits"],
        "Predecessor state changed",
    )
    require(
        counts(rows) == {"COMPLETE": 57, "INTERRUPTED": 1, "FAILED": 0, "PENDING": 33, "RUNNING": 0}
        and meta["active_session"] is None,
        "Predecessor is not the attested interrupted state",
    )
    require(
        orch.read_json(base / "manifest/fit_plan.json") == context.plan, "Predecessor plan differs"
    )
    require(
        meta["plan_id"] == context.plan["plan_id"]
        and meta["config_hash"] == orch.canonical_hash(context.protocol),
        "Predecessor plan/config binding differs",
    )
    manifest = orch.read_json(base / "manifest/run_manifest.json")
    require(
        orch.canonical_hash(manifest["runtime_provenance"]) == meta["runtime_provenance_hash"],
        "Predecessor runtime binding differs",
    )
    for row, fit in zip(rows, context.plan["fits"], strict=True):
        require(
            json.loads(row["plan_record_json"]) == fit and row["fit_id"] == fit["fit_id"],
            "Predecessor fit plan differs",
        )
        require(
            all(
                row[k] == fit[k]
                for k in ("stage", "seed", "outer_fold", "horizon_hours", "configuration_id")
            )
            and row["config_hash"] == fit["configuration_hash"]
            and row["data_split_identity"] == fit["data_split_identity"],
            "Predecessor fit metadata differs",
        )
        if row["status"] == "COMPLETE":
            require(
                1 <= row["selected_epoch"] <= row["epochs_completed"] <= fit["max_epochs"],
                "Invalid inherited epoch decision",
            )
            directory = base / row["checkpoint_path"]
            require(
                directory.resolve() == (base / "checkpoints" / fit["fit_id"]).resolve(),
                "Inherited checkpoint path differs",
            )
            validate_checkpoint(
                context,
                row,
                directory,
                meta["runtime_provenance_hash"],
                context.legacy["run_identity"]["required_executor_code_hash"],
                check_tensors=check_tensors,
            )
    return rows


def validate_successor_rows(context: Context, rows: list[dict], runtime_hash: str) -> int:
    """Mixed provenance is allowed only for the exact attested inherited subset."""
    require(len(rows) == 91, "Successor must contain exactly 91 frozen fits")
    inherited = {r["fit_id"]: r for r in context.attestation["fits"] if r["status"] == "COMPLETE"}
    complete = 0
    for row, fit in zip(rows, context.plan["fits"], strict=True):
        require(
            row["fit_id"] == fit["fit_id"] and json.loads(row["plan_record_json"]) == fit,
            "Successor fit mapping differs",
        )
        require(
            all(
                row[k] == fit[k]
                for k in (
                    "family",
                    "configuration_id",
                    "stage",
                    "horizon_hours",
                    "outer_fold",
                    "seed",
                )
            )
            and row["config_hash"] == fit["configuration_hash"]
            and row["data_split_identity"] == fit["data_split_identity"],
            "Successor fit metadata differs",
        )
        source = inherited.get(row["fit_id"])
        expected_runtime = source["runtime_provenance_hash"] if source else runtime_hash
        require(row["runtime_provenance_hash"] == expected_runtime, "Successor row runtime differs")
        if source:
            require(row["status"] == "COMPLETE", "Inherited completion may not be undone")
            for key in (
                "checkpoint_hash",
                "elapsed_seconds",
                "attempt_count",
                "start_time_utc",
                "completion_time_utc",
            ):
                require(row[key] == source[key], f"Inherited {key} differs")
            result = json.loads(row["result_json"]) if "result_json" in row else row
            require(
                result.get("inherited_from_predecessor") in (True, 1)
                and result.get("predecessor_run_id") == PREDECESSOR
                and result.get("selected_epoch") == source["selected_epoch"]
                and result.get("epochs_completed") == source["epochs_completed"],
                "Missing/changed inheritance provenance",
            )
        if row["status"] == "COMPLETE":
            directory = context.run_root / str(row["checkpoint_path"])
            require(
                directory.resolve() == (context.run_root / "checkpoints" / fit["fit_id"]).resolve(),
                "Successor checkpoint path differs",
            )
            code_hash = (
                context.legacy["run_identity"]["required_executor_code_hash"]
                if source
                else scientific.scientific_code_hash(context.root, context.legacy)
            )
            validate_checkpoint(context, row, directory, expected_runtime, code_hash)
            if source:
                for member, digest in context.attestation["file_sha256"].items():
                    prefix = f"checkpoints/{fit['fit_id']}/"
                    if member.startswith(prefix):
                        require(
                            orch.sha256_file(directory / member[len(prefix) :]) == digest,
                            "Inherited checkpoint bytes differ from predecessor",
                        )
            complete += 1
    return complete


class ContinuationRunner(orch.LongRunOrchestrator):
    """Preserve the scientific executor; add a transactional inheritance boundary."""

    def __init__(self, context: Context, runtime: dict):
        self.context = context
        # Validate every predecessor checkpoint before creating any successor state.
        self.predecessor_rows = validate_predecessor(context)
        budget, disk = scientific.policies(context.legacy)
        super().__init__(
            orch.RunLayout(context.run_root),
            context.plan,
            orch.canonical_hash(context.protocol),
            runtime,
            budget,
            disk,
            VERSION,
            scientific_execution_authorised=True,
        )
        try:
            self.inherit_predecessor()
            self.validate_completed_checkpoints()
            self.write_snapshot()
        except BaseException:
            self.close()
            raise

    def validate_completed_checkpoints(self) -> int:
        if self.ledger._metadata("inheritance_attestation_sha256") is None:
            require(
                all(r["status"] == "PENDING" for r in self.ledger.rows()),
                "Unattested successor state blocks execution",
            )
            return 0
        require(
            self.ledger._metadata("inheritance_attestation_sha256")
            == self.context.contract["attestation_sha256"],
            "Inheritance attestation differs",
        )
        return validate_successor_rows(self.context, self.ledger.rows(), self.runtime_hash)

    def inherit_predecessor(self) -> None:
        ctx = self.context
        marker = ctx.contract["attestation_sha256"]
        if self.ledger._metadata("inheritance_attestation_sha256") is not None:
            require(
                self.ledger._metadata("inheritance_attestation_sha256") == marker,
                "Inheritance differs",
            )
            return
        require(
            all(r["status"] == "PENDING" for r in self.ledger.rows())
            and self.ledger.global_elapsed_seconds() == 0,
            "Inheritance requires untouched successor ledger",
        )
        for row in self.predecessor_rows:
            if row["status"] != "COMPLETE":
                continue
            source = ctx.root / PREDECESSOR_ROOT / row["checkpoint_path"]
            target = self.layout.checkpoints / row["fit_id"]
            if not target.exists():
                # Existing recovery quarantines incomplete copies on a later invocation.
                staging = self.layout.checkpoints / ".partial" / (row["fit_id"] + ".inherit")
                shutil.copytree(source, staging)
                validate_checkpoint(
                    ctx,
                    row,
                    staging,
                    row["runtime_provenance_hash"],
                    ctx.legacy["run_identity"]["required_executor_code_hash"],
                )
                os.replace(staging, target)
            validate_checkpoint(
                ctx,
                row,
                target,
                row["runtime_provenance_hash"],
                ctx.legacy["run_identity"]["required_executor_code_hash"],
            )
        provenance = {
            **ctx.identity,
            "inherited_from_predecessor": True,
            "attestation_path": ATTESTATION,
            "attestation_sha256": marker,
            "inherited_fit_ids": [
                r["fit_id"] for r in self.predecessor_rows if r["status"] == "COMPLETE"
            ],
            "predecessor_elapsed_seconds": ctx.attestation["ledger_metadata"][
                "global_elapsed_seconds"
            ],
            "scientific_training_started_by_inheritance": False,
        }
        destination = self.layout.root / "manifest/checkpoint_inheritance.json"
        if destination.exists():
            require(
                orch.read_json(destination) == provenance, "Existing inheritance manifest differs"
            )
        else:
            orch.atomic_write_json(destination, provenance)
        with self.ledger.connection:
            for row in self.predecessor_rows:
                if row["status"] not in {"COMPLETE", "INTERRUPTED"}:
                    continue
                result = None
                if row["status"] == "COMPLETE":
                    result = json.dumps(
                        {
                            "fit_id": row["fit_id"],
                            "selected_epoch": row["selected_epoch"],
                            "epochs_completed": row["epochs_completed"],
                            "outer_validation_used_during_fit": False,
                            "inherited_from_predecessor": True,
                            "predecessor_run_id": PREDECESSOR,
                            "predecessor_checkpoint_hash": row["checkpoint_hash"],
                        }
                    )
                # Interrupted state carries its charged time and attempt count; no partial weights.
                self.ledger.connection.execute(
                    "UPDATE fits SET status=?,start_time_utc=?,completion_time_utc=?,checkpoint_path=?,"
                    "checkpoint_hash=?,runtime_provenance_hash=?,elapsed_seconds=?,attempt_count=?,"
                    "failure_message=?,result_json=? WHERE fit_id=?",
                    (
                        row["status"],
                        row["start_time_utc"],
                        row["completion_time_utc"],
                        row["checkpoint_path"],
                        row["checkpoint_hash"],
                        row["runtime_provenance_hash"] if result else self.runtime_hash,
                        row["elapsed_seconds"],
                        row["attempt_count"],
                        row["failure_message"],
                        result,
                        row["fit_id"],
                    ),
                )
                self.ledger.connection.execute(
                    "INSERT INTO events(timestamp_utc,fit_id,event,details_json) VALUES (?,?,?,?)",
                    (
                        orch.utc_now(),
                        row["fit_id"],
                        "FIT_INHERITED" if result else "INTERRUPTED_ATTEMPT_INHERITED",
                        json.dumps(
                            {
                                "predecessor_run_id": PREDECESSOR,
                                "attestation_sha256": marker,
                                "inherited_from_predecessor": True,
                                "new_scientific_fit": False,
                            }
                        ),
                    ),
                )
            self.ledger._set_metadata(
                "global_elapsed_seconds",
                ctx.attestation["ledger_metadata"]["global_elapsed_seconds"],
            )
            self.ledger._set_metadata("inheritance_attestation_sha256", marker)


def successor_state(
    context: Context, runtime_hash: str, *, ignore_process_lock: bool = False
) -> tuple[dict, list[dict]]:
    require(
        ignore_process_lock or not scientific.process_lock_active(context.run_root),
        "Successor process is active",
    )
    layout = orch.RunLayout(context.run_root)
    if not layout.root.exists():
        rows = context.attestation["fits"]
        return {
            "exists": False,
            "inheritance_pending": True,
            "inherited_completed_fit_count": 57,
            "global_elapsed_seconds": context.attestation["ledger_metadata"][
                "global_elapsed_seconds"
            ],
            "fit_counts": counts(rows),
            "valid_for_continuation": True,
        }, rows
    require(
        layout.ledger.exists() and layout.run_manifest.exists(),
        "Incomplete successor state requires recovery review",
    )
    # Read committed successor WAL transactions after an abrupt stop. The
    # predecessor always uses immutable mode and requires an empty WAL.
    meta, rows = read_ledger(layout.ledger, immutable=False)
    require(
        meta["plan_id"] == context.plan["plan_id"]
        and meta["config_hash"] == orch.canonical_hash(context.protocol)
        and meta["runtime_provenance_hash"] == runtime_hash,
        "Successor ledger binding differs",
    )
    manifest = orch.read_json(layout.run_manifest)
    require(
        orch.canonical_hash(manifest["runtime_provenance"]) == runtime_hash
        and manifest["plan_id"] == context.plan["plan_id"]
        and manifest["config_hash"] == orch.canonical_hash(context.protocol)
        and manifest["execution_mode"] == VERSION
        and manifest["final_holdout_access_allowed"] is False
        and orch.read_json(layout.fit_plan) == context.plan,
        "Successor manifest binding differs",
    )
    marker = meta.get("inheritance_attestation_sha256")
    if marker is None:
        require(
            all(r["status"] == "PENDING" for r in rows) and meta["global_elapsed_seconds"] == 0,
            "Unattested successor contains execution state",
        )
        # Atomic inheritance can be retried after an interrupted copy, before any fit.
        rows = context.attestation["fits"]
        elapsed = context.attestation["ledger_metadata"]["global_elapsed_seconds"]
    else:
        require(marker == context.contract["attestation_sha256"], "Successor attestation differs")
        inheritance = orch.read_json(layout.root / "manifest/checkpoint_inheritance.json")
        require(
            inheritance["attestation_sha256"] == marker
            and inheritance["identity_hash"] == context.identity["identity_hash"]
            and inheritance["inherited_fit_ids"]
            == [r["fit_id"] for r in context.attestation["fits"] if r["status"] == "COMPLETE"],
            "Successor inheritance manifest differs",
        )
        validate_successor_rows(context, rows, runtime_hash)
        elapsed = meta["global_elapsed_seconds"]
        # Global elapsed already includes the last persisted active-session heartbeat.
        require(
            elapsed >= context.attestation["ledger_metadata"]["global_elapsed_seconds"],
            "Successor lost predecessor elapsed accounting",
        )
    return {
        "exists": True,
        "inheritance_pending": marker is None,
        "inherited_completed_fit_count": 57,
        "global_elapsed_seconds": elapsed,
        "fit_counts": counts(rows),
        "valid_for_continuation": counts(rows)["FAILED"] == 0,
    }, rows


def build_preflight_report(
    root: Path, *, ignore_process_lock: bool = False
) -> tuple[dict, Context]:
    context = load_context(root)
    predecessor = validate_predecessor(context)
    population = scientific.certify_population(root, context.legacy, context.protocol, context.plan)
    environment = scientific.validate_environment(
        root, context.legacy, scientific.probe_environment(root)
    )
    runtime = context.runtime(environment)
    state, rows = successor_state(
        context, orch.canonical_hash(runtime), ignore_process_lock=ignore_process_lock
    )
    budget_policy, disk_policy = scientific.policies(context.legacy)
    budget = budget_policy.snapshot(
        scientific._ReadOnlyLedgerView(rows, state["global_elapsed_seconds"])
    )
    budget.update(
        {
            "predecessor_ledger_elapsed_seconds": context.attestation["ledger_metadata"][
                "global_elapsed_seconds"
            ],
            "predecessor_completed_fit_seconds": sum(
                r["elapsed_seconds"] for r in predecessor if r["status"] == "COMPLETE"
            ),
            "predecessor_interrupted_fit_seconds": sum(
                r["elapsed_seconds"] for r in predecessor if r["status"] == "INTERRUPTED"
            ),
            "no_model_scores_used": True,
            "gru_reservation_reallocated": False,
        }
    )
    artifact_bytes = orch.directory_size(context.run_root) if context.run_root.exists() else 0
    disk = disk_policy.snapshot(root, artifact_bytes)
    next_row = next((r for r in rows if r["status"] != "COMPLETE"), None)
    next_fit = None if next_row is None else context.plan["fits"][next_row["sequence"]]
    gates = {
        "predecessor_57_checkpoint_integrity": True,
        "scientific_identity": True,
        "population_certification": population.audit["status"] == "PASS",
        "environment": True,
        "disk": disk["safe"],
        "budget": budget["safe"],
        "continuation_state": state["valid_for_continuation"],
    }
    report = {
        "schema_version": VERSION,
        "generated_at_utc": orch.utc_now(),
        "project_title": context.legacy["project_title"],
        "mode": "DRY_RUN_NO_TRAINING",
        "classification": "RESOURCE-MONITOR-ONLY IMPLEMENTATION FIX",
        "scientific_training_started": False,
        "outer_validation_evaluated": False,
        "final_holdout_accessed": False,
        "predecessor_run_id": PREDECESSOR,
        "successor_identity": context.identity,
        "successor_run_root": str(context.run_root),
        "monitor_hotfix_version": HOTFIX,
        "process_rss_ceiling_gib": 12,
        "inherited_completed_fits": 57,
        "inheritance_materialized": not state["inheritance_pending"],
        "remaining_fits": 91 - counts(rows)["COMPLETE"],
        "authorised_total_fits": 91,
        "fit_id_mapping": [
            {
                "sequence": r["sequence"],
                "fit_id": r["fit_id"],
                "inherited_from_predecessor": r["sequence"] < 57,
            }
            for r in predecessor
        ],
        "next_fit": next_fit,
        "next_attempt": None if next_row is None else next_row["attempt_count"] + 1,
        "restart_policy": "Interrupted fit restarts from epoch 1 under its existing ID; prior elapsed remains charged; partials quarantined; failed fits block.",
        "run_state": state,
        "population_certification": population.audit,
        "environment": environment,
        "disk": disk,
        "budget": budget,
        "scientific_identity": {
            "unchanged_source_sha256": context.contract["unchanged_source_sha256"],
            "orchestration_without_monitor_ast_sha256": context.contract[
                "orchestration_without_monitor_ast_sha256"
            ],
            "successor_source_sha256": context.contract["successor_source_sha256"],
        },
        "holdout_status": "sealed for scientific evaluation with a recorded byte-level access incident",
        "holdout_guard": {
            "bounded_population_certification": True,
            "new_final_holdout_access": False,
            "loader_end_exclusive": context.legacy["development_prefix_loader_end"],
        },
        "gates": gates,
        "dry_run_safe": all(gates.values()),
        "required_continuation_acknowledgement": context.acknowledgement,
        "continuation_authorized_by_dry_run": False,
    }
    return report, context


def main(argv: list[str] | None = None, *, root: Path | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["dry-run", "continue"], default="dry-run")
    parser.add_argument("--acknowledge-scientific-execution")
    parser.add_argument("--output")
    args = parser.parse_args(argv)
    root = scientific.assert_repository_root(root or Path(__file__).resolve().parents[3])
    if args.mode == "continue":
        context = load_context(root)
        require(
            args.acknowledge_scientific_execution == context.acknowledgement,
            "Exact B4 scientific continuation acknowledgement required",
        )
        require(args.output is None, "--output is only available for dry-run")
    if args.output:
        require(
            (root / args.output).resolve() == (root / PREFLIGHT).resolve(),
            "Output must be the versioned B4 preflight path",
        )
    report, context = build_preflight_report(root)
    if args.mode == "dry-run":
        if args.output:
            orch.atomic_write_json(root / PREFLIGHT, report)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["dry_run_safe"] else 1
    require(report["dry_run_safe"], "Continuation preflight gates failed")
    with scientific.RunLease(scientific.process_lock_path(context.run_root)):
        report, context = build_preflight_report(root, ignore_process_lock=True)
        require(report["dry_run_safe"], "Continuation gates changed under lease")
        runtime = context.runtime(report["environment"])
        runner = ContinuationRunner(context, runtime)
        try:
            scientific._configure_logging(runner.layout)
            executor = scientific.ScientificTCNExecutor(
                root,
                context.legacy,
                context.protocol,
                context.plan,
                context.splits,
                runner.layout,
                runtime,
            )
            started = time.perf_counter()
            try:
                executor.prepare()
            except Exception as exc:
                orch.atomic_write_json(
                    runner.layout.failures / "development_input_preparation.failure.json",
                    {
                        "error_type": type(exc).__name__,
                        "message": str(exc),
                        "scientific_fit_started": False,
                        "final_holdout_accessed": False,
                    },
                )
                raise
            finally:
                runner.ledger.charge_external_elapsed(
                    time.perf_counter() - started, "SCIENTIFIC_DEVELOPMENT_INPUT_PREPARATION"
                )
                runner.write_snapshot()
            result = runner.run(executor)
            if result["remaining_fit_count"] == 0:
                runner.create_family_lock()
                result["aggregate"] = executor.evaluate_after_family_lock(runner)
            orch.atomic_write_json(runner.layout.summaries / "latest_runner_result.json", result)
            print(json.dumps(result, indent=2, ensure_ascii=False))
        finally:
            runner.close()
    return 0

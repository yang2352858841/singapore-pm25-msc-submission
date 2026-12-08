"""Windows monitor and B4 inheritance: no training, inference, or observation reads."""

from __future__ import annotations

import copy
import ctypes
import gc
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from pm25_forecasting.deep import continuation as c
from pm25_forecasting.deep import orchestration as o
from pm25_forecasting.deep import scientific

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def context():
    return c.load_context(ROOT)


@pytest.mark.skipif(os.name != "nt", reason="Windows ctypes RSS implementation")
def test_20000_rss_checks_have_no_retained_type_growth():
    o.current_rss_bytes()
    gc.collect()
    before = len(ctypes._pointer_type_cache)
    object_types = sum(issubclass(type(v), type) for v in gc.get_objects())
    rss = o.current_rss_bytes()
    for _ in range(20000):
        assert o.current_rss_bytes() > 0
    gc.collect()
    assert len(ctypes._pointer_type_cache) == before
    assert sum(issubclass(type(v), type) for v in gc.get_objects()) == object_types
    assert o.current_rss_bytes() - rss < 8 * 2**20


def test_rss_ceiling_still_blocks_at_over_12_gib(context, monkeypatch, tmp_path):
    policy, disk = scientific.policies(context.legacy)
    ledger = SimpleNamespace(
        heartbeat_fit=lambda *_: None,
        heartbeat_session=lambda *_: None,
        global_elapsed_seconds=lambda: 0,
    )
    now = time.perf_counter()
    fit_context = o.FitContext(
        context.plan["fits"][57], ledger, policy, disk, o.RunLayout(tmp_path), "test", now, 0, now
    )
    monkeypatch.setattr(o, "current_rss_bytes", lambda: 12 * 2**30 + 1)
    with pytest.raises(o.ResourceConditionError, match="12 GiB"):
        fit_context.heartbeat()


def test_historical_cli_rejects_changed_executor():
    with pytest.raises(o.PlanMismatchError, match="code"):
        scientific.load_frozen_execution(ROOT)


def test_deterministic_identity_binds_all_compatibility_evidence(context):
    first = context.identity
    assert first == c.load_context(ROOT).identity
    assert first["run_id"] != c.PREDECESSOR
    assert context.plan["fit_count"] == 91
    assert context.plan == o.read_json(ROOT / context.legacy["frozen_plan"])
    for key in ("attestation_sha256", "successor_source_sha256", "unchanged_source_sha256"):
        altered = copy.deepcopy(context)
        altered.contract[key] = "bad" if key == "attestation_sha256" else {"changed": "bad"}
        assert altered.identity != first
    changed = copy.deepcopy(context)
    changed.legacy["population_contract_sha256"] = "bad"
    assert changed.identity != first


def test_all_57_predecessor_checkpoints_and_model_states(context):
    rows = c.validate_predecessor(context)
    assert c.counts(rows) == {
        "COMPLETE": 57,
        "INTERRUPTED": 1,
        "FAILED": 0,
        "PENDING": 33,
        "RUNNING": 0,
    }
    assert (
        rows[57]["fit_id"] == "fit_ef524882e79d2e55647cb3f31a8aa978af7aebc97f8ac3a71d3438f18134b6a7"
    )


@pytest.mark.parametrize(
    "field",
    ["seed", "fold", "horizon", "fit_id", "plan_id", "architecture", "source_lineage", "scaler"],
)
def test_altered_checkpoint_metadata_blocks_even_with_rebuilt_bundle(context, tmp_path, field):
    row = copy.deepcopy(context.attestation["fits"][0])
    directory = tmp_path / "checkpoint"
    shutil.copytree(ROOT / c.PREDECESSOR_ROOT / row["checkpoint_path"], directory)
    metadata = o.read_json(directory / "metadata.json")
    metadata[field] = "changed"
    o.atomic_write_json(directory / "metadata.json", metadata)
    (directory / "checkpoint_manifest.json").unlink()
    o.write_checkpoint_bundle_manifest(
        directory, context.plan["fits"][0], row["runtime_provenance_hash"]
    )
    row["checkpoint_hash"] = o.canonical_hash(o.read_json(directory / "checkpoint_manifest.json"))
    with pytest.raises((o.PlanMismatchError, TypeError)):
        c.validate_checkpoint(
            context,
            row,
            directory,
            row["runtime_provenance_hash"],
            context.legacy["run_identity"]["required_executor_code_hash"],
        )


def test_invalid_tensor_state_blocks_even_with_rebuilt_checksums(context, tmp_path):
    row = copy.deepcopy(context.attestation["fits"][0])
    directory = tmp_path / "checkpoint"
    shutil.copytree(ROOT / c.PREDECESSOR_ROOT / row["checkpoint_path"], directory)
    with np.load(directory / "weights.npz", allow_pickle=False) as source:
        arrays = {k: source[k] for k in source.files}
    arrays[next(iter(arrays))].flat[0] = np.nan
    np.savez(directory / "weights.npz", **arrays)
    metadata = o.read_json(directory / "metadata.json")
    metadata["weights_sha256"] = o.sha256_file(directory / "weights.npz")
    o.atomic_write_json(directory / "metadata.json", metadata)
    (directory / "checkpoint_manifest.json").unlink()
    o.write_checkpoint_bundle_manifest(
        directory, context.plan["fits"][0], row["runtime_provenance_hash"]
    )
    row["checkpoint_hash"] = o.canonical_hash(o.read_json(directory / "checkpoint_manifest.json"))
    with pytest.raises(o.PlanMismatchError, match="finiteness"):
        c.validate_checkpoint(
            context,
            row,
            directory,
            row["runtime_provenance_hash"],
            context.legacy["run_identity"]["required_executor_code_hash"],
        )


def test_missing_ack_stops_before_preflight(context, monkeypatch):
    monkeypatch.setattr(c, "build_preflight_report", lambda *_: pytest.fail("preflight called"))
    with pytest.raises(o.PlanMismatchError, match="acknowledgement"):
        c.main(["--mode", "continue"], root=ROOT)


def test_successor_read_includes_committed_wal_after_abrupt_stop(context, tmp_path):
    ledger = o.CompletionLedger(tmp_path / "ledger.sqlite")
    ledger.initialize(context.plan, "config", "runtime")
    ledger.close()
    code = """
import sqlite3, os, sys
db=sqlite3.connect(sys.argv[1])
db.execute('PRAGMA journal_mode=WAL')
db.execute('PRAGMA wal_autocheckpoint=0')
db.execute("UPDATE metadata SET value_json='123.0' WHERE key='global_elapsed_seconds'")
db.commit()
os._exit(0)
"""
    subprocess.run([sys.executable, "-c", code, str(ledger.path)], check=True)
    assert Path(str(ledger.path) + "-wal").stat().st_size > 0
    with pytest.raises(o.PlanMismatchError, match="immutable predecessor"):
        c.read_ledger(ledger.path)
    meta, rows = c.read_ledger(ledger.path, immutable=False)
    assert meta["global_elapsed_seconds"] == 123.0
    assert len(rows) == 91


def test_inheritance_is_atomic_idempotent_and_skipped_on_resume(context, tmp_path, monkeypatch):
    # Copy only checkpoint evidence to a temporary synthetic execution workspace.
    # No scientific executor is constructed or called.
    ctx = copy.deepcopy(context)
    ctx.root = tmp_path
    for name in context.legacy["run_identity"]["executor_code_files"] + [
        context.legacy["population_contract"]
    ]:
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, target)
    for row in context.attestation["fits"][:57]:
        shutil.copytree(
            ROOT / c.PREDECESSOR_ROOT / row["checkpoint_path"],
            tmp_path / c.PREDECESSOR_ROOT / row["checkpoint_path"],
        )
    monkeypatch.setattr(c, "validate_predecessor", lambda *_: context.attestation["fits"])
    runtime = {"synthetic_resume_test": True, "scientific_continuation": ctx.identity}
    runner = c.ContinuationRunner(ctx, runtime)
    original_elapsed = runner.ledger.global_elapsed_seconds()
    try:
        assert runner.ledger.counts()["COMPLETE"] == 57
        assert len(runner.ledger.rows()) == 91
        assert (
            runner.ledger.result(ctx.plan["fits"][0]["fit_id"])["inherited_from_predecessor"]
            is True
        )
        events = runner.ledger.connection.execute(
            "SELECT event,COUNT(*) n FROM events GROUP BY event"
        ).fetchall()
        assert {r["event"]: r["n"] for r in events} == {
            "FIT_INHERITED": 57,
            "INTERRUPTED_ATTEMPT_INHERITED": 1,
        }
        runner.inherit_predecessor()
        assert runner.ledger.global_elapsed_seconds() == original_elapsed
        seen = []

        def stop_before_any_fit(fit, staging, fit_context):
            seen.append(
                (
                    fit["fit_id"],
                    fit_context.prior_fit_elapsed,
                    runner.ledger.row(fit["fit_id"])["attempt_count"],
                )
            )
            raise o.PlannedInterruption("synthetic stop; no model fit")

        with pytest.raises(o.PlannedInterruption, match="synthetic stop"):
            runner.run(stop_before_any_fit)
        assert runner.budget_report()["budget"]["remaining_fit_count"] == 34
        assert seen == [
            (ctx.plan["fits"][57]["fit_id"], context.attestation["fits"][57]["elapsed_seconds"], 2)
        ]
    finally:
        runner.close()
    state, _ = c.successor_state(ctx, o.canonical_hash(runtime))
    assert state["valid_for_continuation"] is True
    assert state["fit_counts"]["COMPLETE"] == 57
    runner = c.ContinuationRunner(ctx, runtime)
    try:
        assert runner.ledger.counts()["COMPLETE"] == 57
        assert runner.ledger.global_elapsed_seconds() >= original_elapsed
        row = runner.ledger.rows()[0]
        with runner.ledger.connection:
            runner.ledger.connection.execute(
                "UPDATE fits SET result_json='{}' WHERE fit_id=?", (row["fit_id"],)
            )
        with pytest.raises(o.PlanMismatchError, match="provenance"):
            runner.validate_completed_checkpoints()
    finally:
        runner.close()

"""P1.6A runner tests use metadata and tiny synthetic checkpoint fixtures only."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pm25_forecasting.deep.orchestration import (
    BudgetPolicy,
    CheckpointIntegrityError,
    DiskPolicy,
    LedgerStateError,
    LongRunOrchestrator,
    PlanMismatchError,
    PlannedInterruption,
    ResourceConditionError,
    RunLayout,
    atomic_write_json,
    build_tcn_fit_plan,
    canonical_hash,
    development_executor,
    development_plan,
    load_amended_protocol,
    load_split_manifest,
    read_json,
    validate_tcn_fit_plan,
)


@pytest.fixture(scope="module")
def contract():
    return read_json(ROOT / "configs/phase5b_p1_6a_tcn_runner.json")


@pytest.fixture(scope="module")
def protocol(contract):
    return load_amended_protocol(ROOT, contract)


@pytest.fixture(scope="module")
def plan(protocol):
    return build_tcn_fit_plan(protocol, load_split_manifest(ROOT, protocol))


def runtime(tag: str = "same") -> dict:
    return {"python": "test", "platform": "synthetic", "packages": {}, "tag": tag}


def policies(fits: int = 3) -> tuple[BudgetPolicy, DiskPolicy]:
    return (
        BudgetPolicy(
            global_ceiling_seconds=120,
            tcn_training_seconds=float(fits),
            variable_multiplier=1,
            tcn_fixed_seconds=0,
            reserved_following_family_seconds=0,
            per_fit_ceiling_seconds=30,
            rss_ceiling_bytes=12 * 2**30,
            planned_fit_count=fits,
        ),
        DiskPolicy(1024 * 1024, 64 * 1024 * 1024, 64 * 1024 * 1024),
    )


def runner(tmp_path: Path, dev_plan: dict, tag: str = "same") -> LongRunOrchestrator:
    budget, disk = policies(len(dev_plan["fits"]))
    return LongRunOrchestrator(
        RunLayout(tmp_path / "run"),
        dev_plan,
        canonical_hash({"fixture": 1}),
        runtime(tag),
        budget,
        disk,
        "P1.6A_DEVELOPMENT_ORCHESTRATION_ONLY",
    )


def test_exact_91_fit_tcn_plan_and_frozen_identity(plan, protocol, contract):
    validate_tcn_fit_plan(plan, protocol, contract["expected_plan_id"])
    assert plan["plan_id"] == "7ce43090c956332242e87503c1325cd75cb221f0155c8b5d15a294409686cbe0"
    assert plan["fit_count"] == 91
    assert plan["maximum_fit_epochs"] == 2730
    assert [
        sum(fit["stage"] == stage for fit in plan["fits"]) for stage in contract["stage_order"]
    ] == [
        18,
        18,
        54,
        1,
    ]
    assert {fit["configuration_id"] for fit in plan["fits"]} == {"tcn_01"}
    assert {fit["horizon_hours"] for fit in plan["fits"]} == {1, 3, 6}
    assert {fit["outer_fold"] for fit in plan["fits"]} == {
        f"validation_fold_{i:02d}" for i in range(1, 7)
    }


def test_plan_generation_is_deterministic(plan, protocol):
    second = build_tcn_fit_plan(protocol, load_split_manifest(ROOT, protocol))
    assert second == plan
    assert [fit["fit_id"] for fit in second["fits"]] == [fit["fit_id"] for fit in plan["fits"]]


def test_duplicate_fit_id_rejected(plan, protocol):
    changed = json.loads(json.dumps(plan))
    changed["fits"][1]["fit_id"] = changed["fits"][0]["fit_id"]
    with pytest.raises(PlanMismatchError, match="Duplicate"):
        validate_tcn_fit_plan(changed, protocol)


def test_plan_holdout_guard_rejects_before_observational_data(plan, protocol):
    manifest = load_split_manifest(ROOT, protocol)
    changed = json.loads(json.dumps(manifest))
    holdout = protocol["scope"]["holdout_start"]
    changed["splits"][-1]["outer_training_end"] = "2025-05-31T12:00:00+08:00"
    changed["splits"][-1]["outer_validation_start"] = holdout
    changed["splits"][-1]["outer_validation_end"] = holdout
    with pytest.raises(PlanMismatchError, match="holdout"):
        build_tcn_fit_plan(protocol, changed)


def test_completed_fit_skipping_and_interrupted_run_resume(tmp_path, plan):
    dev_plan = development_plan(plan)
    first = runner(tmp_path, dev_plan)
    try:
        stopped = first.run(development_executor, max_completions=1)
        assert stopped["completed_fit_count"] == 1
        assert stopped["remaining_fit_count"] == 2
    finally:
        first.close()

    called = []

    def recording_executor(fit, staging, context):
        called.append(fit["fit_id"])
        return development_executor(fit, staging, context)

    resumed = runner(tmp_path, dev_plan)
    try:
        result = resumed.run(recording_executor)
        assert result["skipped_completed_fit_count"] == 1
        assert result["completed_this_session"] == 2
        assert result["completed_fit_count"] == 3
        assert called == [fit["fit_id"] for fit in dev_plan["fits"][1:]]
        assert resumed.ledger.counts()["COMPLETE"] == 3
    finally:
        resumed.close()


def test_interrupted_checkpoint_is_quarantined_and_same_fit_id_resumes(tmp_path, plan):
    dev_plan = development_plan(plan, 2)
    first = runner(tmp_path, dev_plan)

    def interrupted(fit, staging, context):
        staging.mkdir(parents=True)
        (staging / "incomplete.bin").write_bytes(b"not complete")
        context.heartbeat({"event": "test_interrupt"})
        raise PlannedInterruption("controlled interruption")

    try:
        with pytest.raises(PlannedInterruption):
            first.run(interrupted)
        fit_id = dev_plan["fits"][0]["fit_id"]
        assert first.ledger.row(fit_id)["status"] == "INTERRUPTED"
        assert list(first.layout.failures.glob(f"{fit_id}*.interrupted"))
    finally:
        first.close()

    resumed = runner(tmp_path, dev_plan)
    try:
        result = resumed.run(development_executor)
        assert result["completed_fit_count"] == 2
        row = resumed.ledger.row(dev_plan["fits"][0]["fit_id"])
        assert row["attempt_count"] == 2
        assert row["elapsed_seconds"] > 0
    finally:
        resumed.close()


def test_corrupt_completed_checkpoint_rejected_not_retrained(tmp_path, plan):
    dev_plan = development_plan(plan, 2)
    complete = runner(tmp_path, dev_plan)
    try:
        complete.run(development_executor, max_completions=1)
        row = complete.ledger.row(dev_plan["fits"][0]["fit_id"])
        checkpoint = complete.layout.root / row["checkpoint_path"] / "fixture.json"
        checkpoint.write_bytes(checkpoint.read_bytes() + b"corrupt")
    finally:
        complete.close()
    with pytest.raises(CheckpointIntegrityError, match="checksum"):
        runner(tmp_path, dev_plan)


def test_ledger_rejects_config_and_runtime_mismatch(tmp_path, plan):
    dev_plan = development_plan(plan, 2)
    created = runner(tmp_path, dev_plan)
    created.close()
    budget, disk = policies(2)
    with pytest.raises(LedgerStateError, match="manifest differs"):
        LongRunOrchestrator(
            RunLayout(tmp_path / "run"),
            dev_plan,
            canonical_hash({"fixture": 2}),
            runtime(),
            budget,
            disk,
            "P1.6A_DEVELOPMENT_ORCHESTRATION_ONLY",
        )
    with pytest.raises(LedgerStateError, match="manifest differs"):
        LongRunOrchestrator(
            RunLayout(tmp_path / "run"),
            dev_plan,
            canonical_hash({"fixture": 1}),
            runtime("different"),
            budget,
            disk,
            "P1.6A_DEVELOPMENT_ORCHESTRATION_ONLY",
        )


def test_failed_fit_is_terminal_without_automatic_retry(tmp_path, plan):
    dev_plan = development_plan(plan, 2)
    failed = runner(tmp_path, dev_plan)

    def failure(fit, staging, context):
        raise ValueError("deliberate failure")

    try:
        with pytest.raises(ValueError, match="deliberate"):
            failed.run(failure)
        assert failed.ledger.counts()["FAILED"] == 1
        with pytest.raises(LedgerStateError, match="Failed fit blocks"):
            failed.run(development_executor)
    finally:
        failed.close()


def test_budget_guard_stops_on_material_overrun(tmp_path, plan):
    dev_plan = development_plan(plan, 2)
    budget, disk = policies(2)
    strict = BudgetPolicy(
        global_ceiling_seconds=0.000001,
        tcn_training_seconds=1,
        variable_multiplier=1,
        tcn_fixed_seconds=0,
        reserved_following_family_seconds=0,
        per_fit_ceiling_seconds=30,
        rss_ceiling_bytes=12 * 2**30,
    )
    guarded = LongRunOrchestrator(
        RunLayout(tmp_path / "run"),
        dev_plan,
        canonical_hash({"fixture": 1}),
        runtime(),
        strict,
        disk,
        "P1.6A_DEVELOPMENT_ORCHESTRATION_ONLY",
    )
    try:
        with pytest.raises(ResourceConditionError, match="48-hour"):
            guarded.run(development_executor)
        assert guarded.ledger.counts()["COMPLETE"] == 0
    finally:
        guarded.close()


def test_disk_guard_rejects_unsafe_headroom(tmp_path, plan, monkeypatch):
    dev_plan = development_plan(plan, 2)
    budget, disk = policies(2)
    usage = shutil._ntuple_diskusage(total=100, used=99, free=1)
    monkeypatch.setattr(shutil, "disk_usage", lambda _: usage)
    with pytest.raises(ResourceConditionError, match="disk"):
        disk.assert_safe(tmp_path)
    # Runner creation is metadata-only; execution still fails before any fixture job.
    created = LongRunOrchestrator(
        RunLayout(tmp_path / "run"),
        dev_plan,
        canonical_hash({"fixture": 1}),
        runtime(),
        budget,
        disk,
        "P1.6A_DEVELOPMENT_ORCHESTRATION_ONLY",
    )
    try:
        with pytest.raises(ResourceConditionError, match="disk"):
            created.run(development_executor)
        assert created.ledger.counts()["COMPLETE"] == 0
    finally:
        created.close()


def test_outer_validation_cannot_mutate_plan_or_release_scores(tmp_path, plan):
    assert all(not fit["outer_score_access_allowed"] for fit in plan["fits"])
    assert all(
        not fit["selection_allowed"] for fit in plan["fits"] if fit["stage"] != "epoch_selection"
    )
    dev_plan = development_plan(plan, 2)
    guarded = runner(tmp_path, dev_plan)
    try:
        with pytest.raises(LedgerStateError, match="blocked"):
            guarded.assert_outer_score_release_allowed()
        outer = next(fit for fit in plan["fits"] if fit["stage"] == "outer_refit")
        with pytest.raises(LedgerStateError, match="Outer score"):
            guarded._assert_result_nonadaptive(outer, {"outer_mae": 1.0})
        with pytest.raises(LedgerStateError, match="mutate"):
            guarded._assert_result_nonadaptive(outer, {"plan_mutated": True})
    finally:
        guarded.close()


def test_scientific_execution_and_epoch_accounting_require_later_authorisation(
    tmp_path, plan, protocol
):
    budget, disk = policies(91)
    blocked = LongRunOrchestrator(
        RunLayout(tmp_path / "run"),
        plan,
        canonical_hash(protocol),
        runtime(),
        budget,
        disk,
        "P1.6A_SCIENTIFIC_PLAN_PREFLIGHT_NO_TRAINING",
    )
    try:
        with pytest.raises(LedgerStateError, match="P1.6B"):
            blocked.run(lambda *_: {})
        fit = plan["fits"][0]
        with pytest.raises(LedgerStateError, match="epoch accounting"):
            blocked._assert_result_nonadaptive(
                fit,
                {
                    "fit_id": fit["fit_id"],
                    "epochs_completed": 31,
                    "outer_validation_used": False,
                },
            )
    finally:
        blocked.close()


def test_incomplete_ledger_row_with_atomically_published_checkpoint_recovers(tmp_path, plan):
    dev_plan = development_plan(plan, 2)
    created = runner(tmp_path, dev_plan)
    fit = dev_plan["fits"][0]
    try:
        created.ledger.start_fit(fit["fit_id"])
        staging = created.layout.checkpoints / ".partial" / "manual"
        staging.mkdir()
        atomic_write_json(staging / "fixture.json", {"complete": True})
        from pm25_forecasting.deep.orchestration import write_checkpoint_bundle_manifest

        write_checkpoint_bundle_manifest(staging, fit, created.runtime_hash)
        staging.replace(created.layout.checkpoints / fit["fit_id"])
    finally:
        created.close()
    recovered = runner(tmp_path, dev_plan)
    try:
        assert recovered.ledger.row(fit["fit_id"])["status"] == "COMPLETE"
        assert recovered.validate_completed_checkpoints() == 1
    finally:
        recovered.close()

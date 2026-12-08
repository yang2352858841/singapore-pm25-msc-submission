"""P1.6B0 integration tests: metadata, mocks, and synthetic ledgers only."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pm25_forecasting.deep import (
    continuation,  # noqa: E402
    scientific,  # noqa: E402
)
from pm25_forecasting.deep.orchestration import (  # noqa: E402
    LongRunOrchestrator,
    PlanMismatchError,
    ResourceConditionError,
    RunLayout,
    canonical_hash,
    collect_runtime_provenance,
)


@pytest.fixture(autouse=True)
def mocked_population_certification(monkeypatch, frozen):
    calls = []

    def certify(*args):
        calls.append(args)
        return SimpleNamespace(audit={"status": "PASS", "test_mock": True})

    monkeypatch.setattr(scientific, "certify_population", certify)
    # Historical CLI wiring tests use frozen metadata in synthetic run roots.
    # Production B2 loading correctly rejects the B4 monitor code; tested separately.
    monkeypatch.setattr(scientific, "load_frozen_execution", lambda *_: frozen)
    return calls


@pytest.fixture(scope="module")
def frozen():
    ctx = continuation.load_context(ROOT)
    return ctx.legacy, ctx.protocol, ctx.plan, ctx.splits


@pytest.fixture(scope="module")
def fake_environment(frozen):
    contract, _, _, _ = frozen
    expected = contract["environment"]
    runtime = collect_runtime_provenance()
    assert canonical_hash(runtime) == expected["required_runtime_provenance_hash"]
    return {
        "python": expected["required_python"],
        "torch": expected["required_torch"],
        "cuda_available": expected["required_cuda_available"],
        "cuda_runtime": expected["required_cuda_runtime"],
        "cudnn": 999,
        "gpu_name": expected["required_gpu_name"],
        "gpu_driver": "test",
        "vram": {
            "free_bytes": 7 * 2**30,
            "total_bytes": 8 * 2**30,
            "allocated_bytes": 0,
            "reserved_bytes": 0,
        },
        "executable": str((ROOT / expected["required_venv_executable"]).resolve()),
        "repository_root": str(ROOT),
        "runtime_provenance": runtime,
        "runtime_provenance_hash": canonical_hash(runtime),
    }


def test_frozen_executor_identity_and_stable_run_id(frozen):
    contract, protocol, plan, _ = frozen
    identity = scientific.run_identity(contract, protocol, plan)
    assert plan["family"] == "TCN"
    assert plan["configuration_id"] == "tcn_01"
    assert plan["fit_count"] == 91
    assert plan["maximum_fit_epochs"] == 2730
    assert plan["plan_id"] == "7ce43090c956332242e87503c1325cd75cb221f0155c8b5d15a294409686cbe0"
    assert identity["identity_hash"] == contract["run_identity"]["expected_identity_hash"]
    assert identity["run_id"] == contract["run_identity"]["expected_run_id"]
    assert identity["run_id"] != "run_1e686ddb6cd861d97591"
    assert scientific.run_identity(contract, protocol, plan) == identity


def test_scientific_root_is_exact_and_timestamp_free(frozen):
    contract, protocol, plan, _ = frozen
    root = scientific.scientific_run_root(ROOT, contract, protocol, plan)
    assert root == (
        ROOT
        / "experiments/deep/phase5b_tcn"
        / "phase5b_deep_temporal_v1_1_compute_amendment"
        / contract["run_identity"]["expected_run_id"]
    )


def test_data_boundaries_cover_all_fits_and_end_before_holdout(frozen):
    contract, protocol, plan, _ = frozen
    report = scientific.validate_scientific_boundaries(contract, protocol, plan)
    assert report["fit_intervals_validated"] == 91
    assert report["maximum_target_time"] == "2024-12-02T18:00:00+08:00"
    assert report["bounded_loader_end_exclusive"] == "2024-12-02T19:00:00+08:00"
    assert report["holdout_start"] == "2025-05-31T19:00:00+08:00"
    assert report["final_holdout_access_allowed"] is False


def test_changed_boundary_rejected_before_data_loading(frozen):
    contract, protocol, plan, _ = frozen
    changed = json.loads(json.dumps(plan))
    changed["fits"][-1]["validation_interval"][1] = protocol["scope"]["holdout_start"]
    with pytest.raises(PlanMismatchError, match="holdout"):
        scientific.validate_scientific_boundaries(contract, protocol, changed)


def test_wrong_budget_or_config_contract_rejected(frozen):
    contract, _, _, _ = frozen
    p1 = json.loads((ROOT / contract["p1_6a_runner_contract"]).read_text("utf-8"))
    changed = json.loads(json.dumps(contract))
    changed["budget"]["reserved_gru_hours"] -= 1
    with pytest.raises(PlanMismatchError, match="reservation"):
        scientific.validate_budget_contract(changed, p1)


def test_environment_mismatch_blocks_launch(frozen, fake_environment):
    contract, _, _, _ = frozen
    changed = dict(fake_environment)
    changed["torch"] = "wrong"
    with pytest.raises(ResourceConditionError, match="environment"):
        scientific.validate_environment(ROOT, contract, changed)


def test_acknowledgement_is_exact_and_plan_bound(frozen):
    contract, _, _, _ = frozen
    with pytest.raises(PermissionError, match="blocked"):
        scientific.require_scientific_acknowledgement(contract, None)
    with pytest.raises(PermissionError, match="blocked"):
        scientific.require_scientific_acknowledgement(contract, "yes")
    scientific.require_scientific_acknowledgement(contract, contract["required_acknowledgement"])


def test_dry_run_has_no_training_and_reports_absent_scientific_state(
    frozen, fake_environment, capsys, mocked_population_certification, monkeypatch, tmp_path
):
    contract, _, _, _ = frozen
    monkeypatch.setattr(scientific, "scientific_run_root", lambda *_: tmp_path / "absent")
    code = scientific.main(["dry-run"], root=ROOT, environment_probe=lambda _: fake_environment)
    report = json.loads(capsys.readouterr().out)
    assert code == 0
    assert len(mocked_population_certification) == 1
    assert report["gates"]["population_certification"] is True
    assert report["mode"] == "DRY_RUN_NO_TRAINING"
    assert report["scientific_training_started"] is False
    assert report["outer_validation_evaluated"] is False
    assert report["run_state"]["status"] == "NEW_RUN_ROOT_ABSENT"
    assert report["run_state"]["fit_counts"]["PENDING"] == 91
    assert report["scientific_execution_acknowledgement"]["received_and_exact"] is False
    assert (
        report["scientific_execution_acknowledgement"]["required_value"]
        == contract["required_acknowledgement"]
    )


def test_missing_acknowledgement_stops_before_environment_or_executor(frozen):
    called = False

    def forbidden_probe(_: Path):
        nonlocal called
        called = True
        raise AssertionError("environment probe must not run")

    with pytest.raises(PermissionError, match="blocked"):
        scientific.main(["launch"], root=ROOT, environment_probe=forbidden_probe)
    assert called is False


def test_cli_launch_wires_mock_executor_without_real_fit(
    tmp_path, frozen, fake_environment, monkeypatch, capsys, mocked_population_certification
):
    contract, _, _, _ = frozen
    run_root = tmp_path / "scientific" / "run_exact"
    monkeypatch.setattr(scientific, "scientific_run_root", lambda *_: run_root)
    events: list[str] = []

    class FakeLedger:
        def charge_external_elapsed(self, seconds, event):
            assert seconds >= 0
            events.append(event)

    class FakeGuard:
        def assert_safe(self, *args):
            return {"safe": True}

    class FakeRunner:
        def __init__(self, layout, *args, scientific_execution_authorised=False, **kwargs):
            assert scientific_execution_authorised is True
            self.layout = layout
            self.layout.create()
            self.ledger = FakeLedger()
            self.budget = FakeGuard()
            self.disk = FakeGuard()
            events.append("runner")

        def write_snapshot(self):
            events.append("snapshot")

        def run(self, executor):
            assert executor.prepared
            events.append("run_called")
            return {"remaining_fit_count": 1}

        def close(self):
            events.append("closed")

    class FakeExecutor:
        def __init__(self, *args):
            self.prepared = False
            events.append("executor")

        def prepare(self):
            self.prepared = True
            events.append("prepared")

    code = scientific.main(
        [
            "launch",
            "--acknowledge-scientific-execution",
            contract["required_acknowledgement"],
        ],
        root=ROOT,
        environment_probe=lambda _: fake_environment,
        runner_factory=FakeRunner,
        executor_factory=FakeExecutor,
    )
    capsys.readouterr()
    assert code == 0
    assert len(mocked_population_certification) == 2
    assert events.index("prepared") < events.index("run_called")
    assert "SCIENTIFIC_DEVELOPMENT_INPUT_PREPARATION" in events
    assert (run_root / "manifest/scientific_run_identity.json").is_file()


def test_resume_requires_same_existing_scientific_identity(tmp_path, frozen, fake_environment):
    contract, protocol, plan, _ = frozen
    layout = RunLayout(tmp_path / "run")
    budget, disk = scientific.policies(contract)
    runtime = scientific.authorised_runtime(fake_environment, contract)
    runner = LongRunOrchestrator(
        layout,
        plan,
        canonical_hash(protocol),
        runtime,
        budget,
        disk,
        scientific.EXECUTION_MODE,
        scientific_execution_authorised=True,
    )
    runner.close()
    state = scientific.inspect_run_state(
        layout, plan, canonical_hash(protocol), canonical_hash(runtime)
    )
    assert state["valid_for_initial_launch"] is False
    assert state["valid_for_resume"] is True
    assert state["fit_counts"]["PENDING"] == 91
    wrong_runtime = canonical_hash({**runtime, "changed": True})
    with pytest.raises(Exception, match="manifest"):
        scientific.inspect_run_state(layout, plan, canonical_hash(protocol), wrong_runtime)


def test_resume_does_not_create_a_missing_run_root(tmp_path, frozen, fake_environment, monkeypatch):
    contract, _, _, _ = frozen
    run_root = tmp_path / "must_not_be_created"
    monkeypatch.setattr(scientific, "scientific_run_root", lambda *_: run_root)
    with pytest.raises(Exception, match="Resume requires"):
        scientific.main(
            [
                "resume",
                "--acknowledge-scientific-execution",
                contract["required_acknowledgement"],
            ],
            root=ROOT,
            environment_probe=lambda _: fake_environment,
        )
    assert not run_root.exists()


def test_holdout_guard_path_rule_blocks_all_unbounded_pm25_containers(tmp_path):
    root = tmp_path
    wide = root / "data/processed/pm25/pm25_regional_hourly_wide.csv"
    holdout_bearing = root / "data/raw/pm25/final.csv"
    modelling_rows = root / "data/processed/pm25/modeling_rows.csv"
    unrelated = root / "reports/safe.json"
    assert scientific.pm25_container_open_allowed(root, wide, bounded_wide_open=True)
    assert not scientific.pm25_container_open_allowed(root, wide, bounded_wide_open=False)
    assert not scientific.pm25_container_open_allowed(
        root, holdout_bearing, bounded_wide_open=False
    )
    assert not scientific.pm25_container_open_allowed(root, modelling_rows, bounded_wide_open=False)
    assert scientific.pm25_container_open_allowed(root, unrelated, bounded_wide_open=False)


def test_outer_evaluation_calls_release_barrier_before_preparation():
    executor = object.__new__(scientific.ScientificTCNExecutor)
    executor.prepared = False
    executor.prepare = lambda: (_ for _ in ()).throw(AssertionError("must not prepare"))

    class BlockedRunner:
        def assert_outer_score_release_allowed(self):
            raise RuntimeError("family lock required")

    with pytest.raises(RuntimeError, match="family lock"):
        executor.evaluate_after_family_lock(BlockedRunner())


def test_training_module_exposes_existing_fit_primitive_not_a_second_loop():
    import inspect

    from pm25_forecasting.deep.training import fit_stage

    assert "scientific_run" in inspect.signature(fit_stage).parameters
    source = inspect.getsource(scientific.ScientificTCNExecutor.__call__)
    assert "training.fit_stage(" in source

"""No-training contract tests for the predeclared Phase 5B GRU baseline."""

from __future__ import annotations

from pathlib import Path

import pytest

from pm25_forecasting.deep.gru_scientific import (
    EXECUTION_CONTRACT,
    PLAN_SCHEMA,
    GRULongRunOrchestrator,
    build_gru_fit_plan,
    require_scientific_acknowledgement,
    run_identity,
    validate_gru_fit_plan,
)
from pm25_forecasting.deep.models import build_model
from pm25_forecasting.deep.orchestration import (
    LedgerStateError,
    build_tcn_fit_plan,
    load_amended_protocol,
    load_split_manifest,
    read_json,
)

ROOT = Path(__file__).resolve().parents[1]


def frozen_inputs() -> tuple[dict, dict, dict, dict]:
    contract = read_json(ROOT / EXECUTION_CONTRACT)
    runner = read_json(ROOT / "configs/phase5b_p1_6a_tcn_runner.json")
    protocol = load_amended_protocol(ROOT, runner)
    tcn_plan = build_tcn_fit_plan(protocol, load_split_manifest(ROOT, protocol))
    gru_plan = build_gru_fit_plan(protocol, tcn_plan)
    return contract, protocol, tcn_plan, gru_plan


def test_gru_plan_is_exact_matched_91_fit_counterpart() -> None:
    contract, protocol, tcn_plan, plan = frozen_inputs()
    validate_gru_fit_plan(plan, protocol, tcn_plan, contract["expected_plan_id"])
    assert plan == read_json(ROOT / contract["frozen_plan"])
    assert plan["fit_count"] == 91
    assert plan["maximum_fit_epochs"] == 2730
    assert {fit["max_epochs"] for fit in plan["fits"]} == {30}
    assert [fit["stage"] for fit in plan["fits"]].count("epoch_selection") == 18
    assert [fit["stage"] for fit in plan["fits"]].count("full_inner_refit") == 18
    assert [fit["stage"] for fit in plan["fits"]].count("outer_refit") == 54
    assert [fit["stage"] for fit in plan["fits"]].count("repeat") == 1


def test_gru_architecture_is_frozen_and_compact() -> None:
    _, protocol, _, _ = frozen_inputs()
    config = next(c for c in protocol["training"]["candidates"] if c["id"] == "gru_01")
    assert config == {
        "id": "gru_01",
        "family": "GRU",
        "width": 64,
        "layers": 1,
        "encoder_dropout": 0.0,
        "head_dropout": 0.1,
        "learning_rate": 0.001,
    }
    model = build_model(config, protocol)
    assert sum(parameter.numel() for parameter in model.parameters()) == 17089
    assert model.encoder.input_size == 10
    assert model.encoder.hidden_size == 64
    assert model.encoder.num_layers == 1
    assert model.encoder.bidirectional is False
    assert model.encoder.batch_first is True


def test_budget_is_preserved_without_reallocation() -> None:
    contract, _, _, _ = frozen_inputs()
    budget = contract["budget"]
    assert budget["gru_training_hours"] * budget["variable_overhead_multiplier"] + budget[
        "gru_fixed_overhead_hours"
    ] == pytest.approx(budget["gru_reserved_hours"])
    charged = contract["budget_evidence"]["pre_gru_accounted_elapsed_seconds"] / 3600
    assert charged + budget["gru_reserved_hours"] == pytest.approx(23.778583168688293)
    assert 48 - charged - budget["gru_reserved_hours"] == pytest.approx(24.221416831311707)


def test_launch_acknowledgement_and_orchestrator_fail_closed() -> None:
    contract, _, _, _ = frozen_inputs()
    with pytest.raises(PermissionError, match="exact acknowledgement"):
        require_scientific_acknowledgement(contract, None)
    runner = object.__new__(GRULongRunOrchestrator)
    runner.plan = {"schema_version": PLAN_SCHEMA}
    runner.scientific_execution_authorised = False
    with pytest.raises(LedgerStateError, match="not authorised"):
        runner.run(lambda *_: {})


def test_saved_preflight_records_no_training_and_absent_run_root() -> None:
    contract, protocol, _, plan = frozen_inputs()
    report = read_json(ROOT / "reports/tables/phase5b_gru_preflight.json")
    identity = run_identity(contract, protocol, plan)
    assert report["run_identity"]["run_id"] == identity["run_id"]
    assert report["run_state"]["exists"] is False
    assert report["run_state"]["status"] == "NEW_RUN_ROOT_ABSENT"
    assert report["run_state"]["fit_counts"] == {
        "COMPLETE": 0,
        "FAILED": 0,
        "INTERRUPTED": 0,
        "PENDING": 91,
        "RUNNING": 0,
    }
    assert report["scientific_fits_executed"] == 0
    assert report["scientific_training_started"] is False
    assert report["outer_validation_evaluated"] is False
    assert report["final_holdout_accessed"] is False
    assert report["population_certification"]["status"] == "PASS"
    assert report["population_certification"]["gru_matched_population"]["status"] == "PASS"

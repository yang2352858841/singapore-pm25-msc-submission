"""B2 identity tests: synthetic frames, immutable metadata, and no scientific fits."""

from __future__ import annotations

import copy
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from pm25_forecasting.deep import continuation, scientific
from pm25_forecasting.deep import population as pop
from pm25_forecasting.deep.orchestration import LedgerStateError, RunLayout, read_json

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def frozen():
    ctx = continuation.load_context(ROOT)
    return ctx.legacy, ctx.protocol, ctx.plan, ctx.splits


@pytest.fixture
def frames(frozen):
    definition = pop.population_definition(frozen[1], frozen[2])
    bounds = definition["boundaries"]
    bounds.update(
        earliest_context="2024-12-02T10:00:00+08:00",
        training_issue_start="2024-12-02T10:00:00+08:00",
    )
    issues = pd.date_range(
        bounds["training_issue_start"], bounds["maximum_validation_issue_time"], freq="h"
    )
    rows = pd.DataFrame(
        [
            (t, t + pd.Timedelta(hours=1), r, 1, float(i))
            for t in issues
            for i, r in enumerate(pop.REGIONS)
        ],
        columns=pop.TARGET_COLUMNS,
    )
    history = pd.DataFrame(
        {
            "timestamp_sgt": pd.date_range(
                bounds["earliest_context"], bounds["maximum_target_time"], freq="h"
            )
        }
    )
    for region in pop.REGIONS:
        history[region] = np.arange(len(history), dtype="float64")
    history["quality_flag"] = "valid"
    return definition, rows, history


def test_corrected_frozen_counts_bounds_and_exact_plan(frozen):
    execution, protocol, plan, _ = frozen
    contract = pop.load_population_contract(ROOT, execution, protocol, plan)
    assert [p["row_count"] for p in contract["identity"]["populations"]] == [347085] * 3
    assert [p["missing_target_exclusions"] for p in contract["identity"]["populations"]] == [20] * 3
    assert contract["definition"]["target_hash_columns"] == pop.TARGET_COLUMNS
    bounds = contract["definition"]["boundaries"]
    assert bounds["maximum_validation_issue_time"] == "2024-12-02T12:00:00+08:00"
    assert bounds["maximum_target_time"] == "2024-12-02T18:00:00+08:00"
    assert bounds["bounded_loader_end_exclusive"] == "2024-12-02T19:00:00+08:00"
    assert bounds["holdout_start"] == "2025-05-31T19:00:00+08:00"
    assert plan == read_json(ROOT / execution["frozen_plan"])
    assert len(plan["fits"]) == 91
    assert plan["maximum_fit_epochs"] == 2730
    assert len(contract["identity"]["stages"]) == 54


def test_canonical_order_timezone_and_key_bound_targets(frames):
    definition, rows, _ = frames
    canonical = pop.canonical_rows(rows, 1, definition)
    assert list(canonical.region[:5]) == ["central", "east", "north", "south", "west"]
    alternate = rows.copy()
    for key in pop.KEYS[:2]:
        alternate[key] = alternate[key].dt.tz_convert("UTC")
    pd.testing.assert_frame_equal(pop.canonical_rows(alternate, 1, definition), canonical)
    original = pop.frame_identity(canonical)
    changed = canonical.copy()
    changed.loc[0, "region"] = (
        "north"  # unchanged values must still have a different target identity
    )
    assert pop.frame_identity(changed)["target_hash"] != original["target_hash"]
    changed = canonical.copy()
    changed.loc[[0, 1], "target_pm25_ugm3"] = changed.loc[[1, 0], "target_pm25_ugm3"].to_numpy()
    assert pop.frame_identity(changed)["row_hash"] == original["row_hash"]
    assert pop.frame_identity(changed)["target_hash"] != original["target_hash"]


def test_row_order_and_december_31_rejected(frames):
    definition, rows, _ = frames
    with pytest.raises(pop.PopulationMismatchError, match="ordering"):
        pop.canonical_rows(rows.iloc[::-1], 1, definition)
    wider = rows.copy()
    wider.loc[wider.index[-5:], "issue_time_sgt"] = pd.Timestamp("2024-12-31T12:00:00+08:00")
    wider.loc[wider.index[-5:], "target_time_sgt"] = pd.Timestamp("2024-12-31T13:00:00+08:00")
    with pytest.raises(pop.PopulationMismatchError, match="boundary"):
        pop.canonical_rows(wider, 1, definition)


@pytest.mark.parametrize("mutation", ["count", "order", "boundary"])
def test_history_extent_order_count_rejected(frames, mutation):
    definition, _, history = frames
    if mutation == "count":
        history = history.iloc[1:]
    elif mutation == "order":
        history = history.iloc[::-1]
    else:
        history.loc[history.index[-1], "timestamp_sgt"] = pd.Timestamp("2024-12-31T18:00:00+08:00")
    with pytest.raises(pop.PopulationMismatchError, match="boundary/count/order"):
        pop.canonical_history(history, definition)


@pytest.mark.parametrize(
    "category,field",
    [
        ("history", "missingness_hash"),
        ("history", "frame_hash"),
        ("populations", "row_count"),
        ("populations", "row_hash"),
        ("populations", "target_hash"),
        ("populations", "maximum_issue_time"),
        ("stages", "stage"),
    ],
)
def test_certification_rejects_changed_identity(category, field):
    expected = read_json(ROOT / pop.CONTRACT_PATH)["identity"]
    actual = copy.deepcopy(expected)
    target = actual[category] if category == "history" else actual[category][0]
    target[field] = "changed"
    with pytest.raises(pop.PopulationMismatchError, match=category):
        pop.verify_measured_identity(actual, expected)


def test_contract_bytes_and_wider_plan_rejected(frozen):
    execution, protocol, plan, _ = frozen
    wrong = {**execution, "population_contract_sha256": "0" * 64}
    with pytest.raises(pop.PopulationMismatchError, match="bytes"):
        pop.load_population_contract(ROOT, wrong, protocol, plan)
    wider = copy.deepcopy(plan)
    wider["fits"][-1]["validation_interval"][1] = "2024-12-31T12:00:00+08:00"
    with pytest.raises(pop.PopulationMismatchError, match="boundary"):
        pop.population_definition(protocol, wider)


def test_old_failed_run_rejected_without_opening_it(frozen, monkeypatch):
    monkeypatch.setattr(
        scientific, "read_json", lambda *_: pytest.fail("old run must not be opened")
    )
    with pytest.raises(LedgerStateError, match="cannot be resumed"):
        scientific.inspect_run_state(
            RunLayout(ROOT / "run_1e686ddb6cd861d97591"), frozen[2], "x", "y"
        )


def test_identity_binds_population_executor_runtime_and_predecessor(frozen):
    execution, protocol, plan, _ = frozen
    original = scientific.run_identity(execution, protocol, plan)
    assert original == scientific.run_identity(execution, protocol, plan)
    assert original["run_id"] != "run_1e686ddb6cd861d97591"
    for path in [
        ("population_contract_sha256",),
        ("run_identity", "required_executor_code_hash"),
        ("environment", "required_runtime_provenance_hash"),
    ]:
        changed = copy.deepcopy(execution)
        target = changed if len(path) == 1 else changed[path[0]]
        target[path[-1]] = "0" * 64
        assert scientific.run_identity(changed, protocol, plan)["run_id"] != original["run_id"]


def test_failed_certification_stops_preflight_before_environment(frozen, monkeypatch):
    def fail(*_):
        raise pop.PopulationMismatchError("injected target mismatch")

    monkeypatch.setattr(scientific, "certify_population", fail)
    monkeypatch.setattr(scientific, "load_frozen_execution", lambda *_: frozen)
    with pytest.raises(pop.PopulationMismatchError, match="target mismatch"):
        scientific.build_preflight_report(
            ROOT, environment_probe=lambda _: pytest.fail("must stop before environment")
        )


def test_executor_preparation_uses_same_certificate_before_trainer_import(frozen, monkeypatch):
    def fail(*_):
        raise pop.PopulationMismatchError("shared path")

    monkeypatch.setattr(scientific, "certify_population", fail)
    executor = object.__new__(scientific.ScientificTCNExecutor)
    executor.prepared = False
    executor.root, executor.contract, executor.protocol, executor.plan = ROOT, *frozen[:3]
    with pytest.raises(pop.PopulationMismatchError, match="shared path"):
        executor.prepare()


def test_predecessor_cost_is_counted_once_without_reallocation(frozen):
    execution = frozen[0]
    policy, _ = scientific.policies(execution)
    ledger = SimpleNamespace(
        rows=lambda: [{"status": "PENDING", "elapsed_seconds": 0.0}] * 91,
        global_elapsed_seconds=lambda: 10.0,
    )
    result = policy.snapshot(ledger)
    assert result["accounted_global_elapsed_seconds"] == 19.514957899984438
    assert result == policy.snapshot(ledger)
    assert result["budget_ceiling_seconds"] == 48 * 3600
    assert (
        execution["budget"]
        == read_json(ROOT / "configs/phase5b_p1_6b_tcn_execution.json")["budget"]
    )


def test_guard_blocks_excess_request_before_container_open():
    code = """
from pathlib import Path
from pm25_forecasting.deep.scientific import install_scientific_holdout_guard
from pm25_forecasting.features import pm25_features
root = Path.cwd()
install_scientific_holdout_guard(root, {"development_prefix_loader_end":"2024-12-02T19:00:00+08:00"})
wide = root / "data/processed/pm25/pm25_regional_hourly_wide.csv"
try:
    pm25_features.load_issue_history_wide(wide, {}, "2024-12-31T19:00:00+08:00")
except PermissionError:
    print("OVER_CAP_BLOCKED")
else:
    raise AssertionError("over-cap request accepted")
try:
    wide.open("rb")
except PermissionError:
    print("UNBOUNDED_OPEN_BLOCKED")
else:
    raise AssertionError("unbounded open accepted")
"""
    result = subprocess.run(
        [sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, check=True
    )
    assert result.stdout.splitlines() == ["OVER_CAP_BLOCKED", "UNBOUNDED_OPEN_BLOCKED"]


def test_real_corrected_preflight_certified_current_bounded_population(frozen):
    report = read_json(ROOT / "reports/tables/phase5b_p1_6b2_corrected_preflight.json")
    contract = read_json(ROOT / pop.CONTRACT_PATH)
    certificate = report["population_certification"]
    assert certificate["status"] == "PASS"
    assert certificate["identity"] == contract["identity"]
    assert certificate["p1_stage_checks"] == 54
    assert certificate["retained_fg0_keys_targets_checks"] == 18
    assert report["dry_run_safe"] is True
    assert report["run_state"]["fit_counts"] == {
        "PENDING": 91,
        "COMPLETE": 0,
        "FAILED": 0,
        "RUNNING": 0,
        "INTERRUPTED": 0,
    }
    assert report["run_identity"]["run_id"] == frozen[0]["run_identity"]["expected_run_id"]
    assert report["final_holdout_accessed"] is False
    # This preserved B2 preflight is a historical absent-root snapshot, not live state.
    assert report["scientific_training_started"] is False

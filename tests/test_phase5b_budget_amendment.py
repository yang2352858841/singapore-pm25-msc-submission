"""Metadata-only P1.5 checks: no observations, model imports or fitting."""

import csv
import hashlib
import json
import math
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def read_json(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def read_csv(path):
    with (ROOT / path).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


BASE = read_json("configs/phase5b_deep_temporal.json")
AMENDED = read_json("configs/phase5b_deep_temporal_amended.json")
A = AMENDED["amendment"]
ROWS = read_csv(A["budget_table"])
CONTRACT = read_csv("reports/tables/phase5b_model_comparison_contract.csv")
SMOKE = read_csv("reports/tables/phase5b_p1_smoke_benchmark.csv")


@pytest.mark.parametrize("path,expected", A["historical_inputs_sha256"].items())
def test_historical_metadata_bytes_preserved(path, expected):
    assert Path(path).parts[0] in {"configs", "reports"}
    assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == expected


def test_only_declared_protocol_fields_change():
    expected = json.loads(json.dumps(BASE))
    for field in (
        "protocol_version",
        "frozen_date",
        "report",
        "task_type",
        "verdict",
        "next_task_proposed_not_authorized",
    ):
        expected[field] = AMENDED[field]
    expected["nested_selection"]["max_epochs"] = 30
    expected["nested_selection"]["candidate_selection"] = (
        "singleton_frozen_by_resource_evidence;90day_inner_score_recorded_once;"
        "no_architecture_or_seed_choice"
    )
    expected["training"]["candidates"] = [
        c for c in BASE["training"]["candidates"] if c["id"] in {"tcn_01", "gru_01"}
    ]
    expected["budget"].update(
        candidates_per_family=1,
        inner_fits_per_family=36,
        max_fits_per_family=91,
        max_total_fits=182,
        max_total_fit_epochs=5460,
    )
    expected["amendment"] = A
    assert AMENDED == expected
    assert A["retained_candidates"] == ["tcn_01", "gru_01"]
    assert set(A["excluded_candidates"]) == {"tcn_02", "tcn_03", "gru_02", "gru_03"}


def test_exact_comparison_population_metadata():
    assert len(CONTRACT) == 72
    models = {"Persistence", "XGBoost_FG0_PM25", "TCN", "GRU"}
    assert {r["model"] for r in CONTRACT} == models
    keys = {(r["outer_fold"], int(r["horizon_hours"])) for r in CONTRACT}
    assert len(keys) == 18
    for fold, horizon in keys:
        cell = [
            r for r in CONTRACT if r["outer_fold"] == fold and int(r["horizon_hours"]) == horizon
        ]
        assert len(cell) == 4
        for field in (
            "train_start",
            "train_end",
            "train_rows",
            "validation_start",
            "validation_end",
            "validation_rows",
            "inner_train_start",
            "inner_train_end",
            "inner_validation_start",
            "inner_validation_end",
            "reference_prediction_row_order_hash",
            "whole_common_period_row_hash",
            "whole_common_period_target_hash",
        ):
            assert len({r[field] for r in cell}) == 1
        assert all(r["outer_evaluation_used_for_tuning"].lower() == "false" for r in cell)
        assert all(int(r["shared_embargo_hours"]) == 6 for r in cell)
        assert all(int(r["validation_rows"]) == 10800 for r in cell)


@pytest.mark.parametrize(
    "schedule,cap,configs,fits",
    [
        ("old_proxy", 60, 3, 163),
        ("amended", 30, 1, 91),
    ],
)
@pytest.mark.parametrize("family", ["TCN", "GRU"])
def test_stage_counts_and_independent_timing(schedule, cap, configs, fits, family):
    stages = [
        r
        for r in ROWS
        if r["schedule"] == schedule
        and r["model_family"] == family
        and int(r["number_of_fits"]) > 0
    ]
    assert len(stages) == 4
    assert sum(int(r["number_of_fits"]) for r in stages) == fits
    timing = next(r for r in SMOKE if r["model"] == family.lower() + "_01")
    steps = math.ceil(max(int(r["train_rows"]) for r in CONTRACT) / 256)
    assert steps == 1314
    seconds_per_step = float(timing["epoch2_training_seconds"]) / int(timing["steps_per_epoch"])
    assert steps * seconds_per_step == pytest.approx(
        float(timing["projected_largest_fold_seconds_per_epoch"])
    )
    for row in stages:
        expected_fits = (
            int(row["configuration_count"])
            * len(row["seeds"].split(";"))
            * len(row["horizons"].split(";"))
            * len(row["folds_inner_stages"].split(";"))
        )
        assert int(row["number_of_fits"]) == expected_fits
        assert int(row["max_epochs"]) == cap
        assert float(row["estimated_hours"]) == pytest.approx(
            expected_fits * cap * steps * seconds_per_step / 3600, abs=1e-9
        )
        if row["stage"] in {"epoch_selection", "full_inner_refit"}:
            assert int(row["configuration_count"]) == configs
            assert row["role"] == "selection"
        elif row["stage"] == "outer_refit":
            assert row["role"] == "evaluation"
            assert row["seeds"] == "20260713;20260714;20260715"
        else:
            assert row["role"] == "integrity"
            assert row["folds_inner_stages"] == "01" and row["horizons"] == "1"


def test_total_projection_allowances_and_safety_margin():
    totals = []
    for family in ("TCN", "GRU"):
        rows = [r for r in ROWS if r["schedule"] == "amended" and r["model_family"] == family]
        training = sum(float(r["estimated_hours"]) for r in rows if int(r["number_of_fits"]) > 0)
        variable = next(
            float(r["estimated_hours"]) for r in rows if r["stage"] == "variable_overhead"
        )
        fixed = next(float(r["estimated_hours"]) for r in rows if r["stage"] == "fixed_overhead")
        assert variable == pytest.approx(training * 0.25, abs=2e-9)
        assert fixed == (1.5 if family == "TCN" else 0.5)
        total = training + variable + fixed
        assert total == pytest.approx(A["projection_family"][family]["projected_hours"])
        totals.append(total)
    assert sum(totals) == pytest.approx(40.24153078239933)
    assert A["projected_total_hours"] == pytest.approx(sum(totals))
    assert A["safety_margin_hours"] == pytest.approx(48 - sum(totals))
    assert A["safety_margin_hours"] >= A["minimum_planned_safety_margin_hours"] == 6
    assert sum(totals) <= AMENDED["budget"]["max_total_training_wall_hours"] == 48
    assert totals[0] > 2 * totals[1]
    old = sum(float(r["projected_163fits_at_largest_fold_60epochs_hours"]) for r in SMOKE)
    assert A["old_training_only_smallest_candidate_proxy_hours"] == pytest.approx(old)
    for schedule, hours, count in [("old_proxy", old, 326), ("amended", sum(totals), 182)]:
        summary = next(
            r for r in ROWS if r["schedule"] == schedule and r["stage"] == "summary_total"
        )
        assert int(summary["number_of_fits"]) == count
        assert float(summary["estimated_hours"]) == pytest.approx(hours)


def test_authorization_and_score_barriers():
    for key in (
        "training_allowed_now",
        "executable_training_config",
        "holdout_access_allowed",
        "xgboost_refit_allowed",
        "weather_acquisition_allowed",
        "vision_allowed",
        "deployment_extension_allowed",
    ):
        assert AMENDED[key] is False
    for key in (
        "outer_performance_used_for_budget",
        "smoke_loss_used_for_budget",
        "outer_seed_selection_allowed",
        "outer_driven_gru_allocation_allowed",
        "unused_budget_reallocation_allowed",
        "projection_is_measured_upper_bound",
    ):
        assert A[key] is False
    assert A["accuracy_blind"] is True
    assert A["runner_integration_required"] is True
    assert AMENDED["promotion"] == BASE["promotion"]
    assert A["next_task_expected_fits"] == 91
    assert A["next_task_expected_hours"] == A["projection_family"]["TCN"]["projected_hours"]
    assert A["next_task_does_not_execute_gru"] is True
    order = A["stage_order"]
    assert order.index("TCN_repeat") < order.index("TCN_outer_evaluation_release")
    assert order.index("TCN_outer_evaluation_release") < order.index("GRU_epoch_selection")
    assert order.index("GRU_repeat") < order.index("GRU_outer_evaluation_release")

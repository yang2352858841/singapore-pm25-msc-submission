"""Scope, formula, bootstrap-boundary, and output tests for Phase 4B-C."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import average_precision_score

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.evaluation.phase4bc_credibility_patch import (  # noqa: E402
    CALIBRATION_POPULATION_WORDING,
    EMPIRICAL_BAND_QUALIFICATION,
    FIXED_EVENT_LABEL,
    FOLDS,
    HORIZONS,
    POSTHOC_TAIL_LABEL,
    REGIONS,
    TRAINING_EVENT_LABELS,
    bootstrap_boundary_audit,
    corrected_paired_block_bootstrap,
    event_definition_inventory,
    fixed55_event_metrics,
    posthoc_tail_audit,
    sample_fold_issue_indices,
    sha256_file,
    validate_frozen_invariants,
)


@pytest.fixture(scope="module")
def config() -> dict:
    return json.loads((ROOT / "configs/phase4bc_credibility_patch.json").read_text("utf-8"))


@pytest.fixture(scope="module")
def invariant_checks(config: dict) -> dict:
    return validate_frozen_invariants(ROOT, config)


def _synthetic_population(hours: int = 200) -> pd.DataFrame:
    rows: list[dict] = []
    for fold_index, fold in enumerate(FOLDS):
        fold_start = pd.Timestamp("2024-01-01", tz="Asia/Singapore") + pd.Timedelta(
            hours=fold_index * 400
        )
        for hour in range(hours):
            issue = fold_start + pd.Timedelta(hours=hour)
            for region_index, region in enumerate(REGIONS):
                target = float(20 + fold_index * 2 + region_index + (hour % 7))
                rows.append(
                    {
                        "issue_time_sgt": issue,
                        "target_time_sgt": issue + pd.Timedelta(hours=1),
                        "horizon_hours": 1,
                        "fold": fold,
                        "region": region,
                        "target_pm25_ugm3": target,
                        "persistence_prediction": target - 3.0,
                        "fg0_prediction": target - 2.0,
                        "fg_wind_prediction": target - (1.0 + fold_index / 10),
                        "fg_wind_high_error_tail": "OTHER_95_PERCENT",
                    }
                )
    return pd.DataFrame(rows)


def test_frozen_prediction_row_count_hash_and_scope(invariant_checks: dict, config: dict) -> None:
    assert invariant_checks["status"] == "PASS"
    assert config["frozen_invariants"]["prediction_rows"] == 194_400
    assert config["frozen_invariants"]["ordered_prediction_population_hash"] == (
        "a1ab5d2f0e3ed63aac58501ab078c52de6a607d882884b9a57176f5763f79f18"
    )
    manifest = json.loads(
        (ROOT / "experiments/manifests/phase4b_input_manifest.json").read_text("utf-8")
    )
    assert manifest["prediction_population"]["ordered_hash"] == config["frozen_invariants"][
        "ordered_prediction_population_hash"
    ]
    assert manifest["prediction_population"]["horizons"] == [1, 3, 6]
    assert manifest["prediction_population"]["folds"] == list(FOLDS)
    assert set(manifest["prediction_population"]["regions"]) == set(REGIONS)


def test_fg0_fgwind_scenario_latency_and_checksum_frozen(
    invariant_checks: dict, config: dict
) -> None:
    assert invariant_checks["feature_groups_pass"]
    assert invariant_checks["frozen_candidate_pass"]
    assert invariant_checks["scenario_b_pass"]
    assert invariant_checks["latency_pass"]
    assert invariant_checks["raw_pm25_sha256"] == (
        "463bc213c94f0775358a202240f6f0d89aed1f83c9744611a068a8bc7fbe2a69"
    )
    assert sha256_file(ROOT / config["inputs"]["raw_pm25_path"]) == invariant_checks[
        "raw_pm25_sha256"
    ]


def test_fixed_event_is_strictly_greater_than_55() -> None:
    frame = pd.DataFrame(
        {
            "horizon_hours": [1, 1, 1],
            "target_pm25_ugm3": [55.0, 55.1, 80.0],
            "persistence_prediction": [56.0, 55.0, 70.0],
            "fg0_prediction": [55.0, 55.1, 60.0],
            "fg_wind_prediction": [54.0, 56.0, 54.0],
        }
    )
    metrics, _ = fixed55_event_metrics(frame, 55.0)
    wind = metrics[metrics["model"] == "FG_WIND"].iloc[0]
    assert wind["event_definition"] == FIXED_EVENT_LABEL
    assert wind["comparison_operator"] == ">"
    assert wind["positive_event_support"] == 2
    assert wind["predicted_positive_count"] == 1
    assert wind["true_positives"] == 1
    assert wind["false_negatives"] == 1


def test_average_precision_uses_continuous_prediction_and_no_threshold_optimization() -> None:
    frame = pd.DataFrame(
        {
            "horizon_hours": [1, 1, 1, 1],
            "target_pm25_ugm3": [10.0, 60.0, 20.0, 70.0],
            "persistence_prediction": [1.0, 4.0, 3.0, 2.0],
            "fg0_prediction": [1.0, 4.0, 3.0, 2.0],
            "fg_wind_prediction": [1.0, 4.0, 3.0, 2.0],
        }
    )
    _, ap = fixed55_event_metrics(frame, 55.0)
    wind = ap[ap["model"] == "FG_WIND"].iloc[0]
    expected = average_precision_score(np.array([False, True, False, True]), [1, 4, 3, 2])
    assert wind["ranking_score"] == "continuous_predicted_pm25_ugm3"
    assert wind["average_precision_pr_auc"] == expected
    assert not bool(wind["classification_threshold_optimized"])


def test_training_relative_event_labels_are_unambiguous() -> None:
    thresholds = pd.DataFrame({"q90": [25.0, 30.0], "q95": [30.0, 40.0]})
    inventory = event_definition_inventory(55.0, thresholds)
    assert set(TRAINING_EVENT_LABELS.values()).issubset(set(inventory["event_definition"]))
    fixed = inventory[inventory["event_definition"] == FIXED_EVENT_LABEL].iloc[0]
    assert not bool(fixed["training_relative"])
    relative = inventory[inventory["training_relative"]]
    assert not relative["official_fixed_band_diagnostic"].any()
    assert not inventory["outer_validation_optimized"].any()


def test_sampled_blocks_are_contiguous_with_only_final_truncation() -> None:
    generator = np.random.default_rng(42)
    indices = sample_fold_issue_indices(200, 24, generator)
    assert len(indices) == 200
    for start in range(0, len(indices), 24):
        block = indices[start : start + 24]
        assert np.all(np.diff(block) == 1)


def test_bootstrap_blocks_never_cross_fold_and_joint_regions_are_required() -> None:
    population = _synthetic_population()
    audit = bootstrap_boundary_audit(population, [24, 168])
    assert len(audit) == len(FOLDS) * 2
    assert (audit["blocks_cross_fold_count"] == 0).all()
    assert (audit["noncontiguous_candidate_block_count"] == 0).all()
    assert audit["joint_regional_resampling_pass"].all()
    assert audit["fg0_fg_wind_row_pairing_pass"].all()
    assert audit["target_prediction_pairing_pass"].all()
    incomplete = population[~((population["fold"] == FOLDS[0]) & (population["region"] == "north"))]
    with pytest.raises(ValueError, match="all five regions"):
        corrected_paired_block_bootstrap(incomplete, 1000, 24, 42)


def test_bootstrap_is_deterministic_for_24_and_168_hours() -> None:
    population = _synthetic_population()
    for block_length in (24, 168):
        first = corrected_paired_block_bootstrap(population, 1000, block_length, 42)
        second = corrected_paired_block_bootstrap(population, 1000, block_length, 42)
        pd.testing.assert_frame_equal(first, second)
        assert first.iloc[0]["issue_time_count_per_fold"] == ";".join(["200"] * 6)


def test_posthoc_tail_is_conditioned_and_not_comparative() -> None:
    population = _synthetic_population()
    population.loc[population.index[:10], "fg_wind_high_error_tail"] = "TOP_5_PERCENT"
    result = posthoc_tail_audit(population)
    assert set(result["corrected_label"]) == {POSTHOC_TAIL_LABEL}
    assert not result["comparative_model_superiority_inference_allowed"].any()
    assert result["qualification"].str.contains("not used to infer comparative model superiority").all()


def test_calibration_population_and_empirical_band_wording() -> None:
    assert "194,400 unique fold-horizon calibration row instances per execution" in (
        CALIBRATION_POPULATION_WORDING
    )
    assert "388,800 refers to computational row executions" in CALIBRATION_POPULATION_WORDING
    assert "does not represent 388,800 independent observations" in CALIBRATION_POPULATION_WORDING
    assert "pre-calibration-tail models" in EMPIRICAL_BAND_QUALIFICATION
    assert "not identical" in EMPIRICAL_BAND_QUALIFICATION
    assert "transfer-calibrated empirical residual bands" in EMPIRICAL_BAND_QUALIFICATION
    assert "do not inherit formal split-conformal finite-sample coverage guarantees" in (
        EMPIRICAL_BAND_QUALIFICATION
    )


def test_required_reports_preserve_north_and_central_limitations() -> None:
    report = (ROOT / "reports/phase4bc_credibility_and_alignment_patch.md").read_text("utf-8")
    assert "North has zero usable local wind measurements" in report
    assert "no observed North wind interpretation is allowed" in report
    assert "Central primary results depend materially on the frozen station mapping" in report
    assert "Central results are not mapping-independent" in report


def test_no_model_refit_shap_holdout_or_acquisition_paths(config: dict) -> None:
    assert not config["scope"]["model_refitting_allowed"]
    assert not config["scope"]["parameter_selection_allowed"]
    assert not config["scope"]["shap_recalculation_allowed"]
    assert not config["scope"]["final_holdout_access_allowed"]
    assert not config["scope"]["weather_2025_2026_acquisition_allowed"]
    runner = (ROOT / "scripts/run_phase4bc_credibility_patch.py").read_text("utf-8")
    module = (
        ROOT / "src/pm25_forecasting/evaluation/phase4bc_credibility_patch.py"
    ).read_text("utf-8")
    forbidden = ("build_xgboost_model", "TreeExplainer", "shap_values", "fit_or_load_calibration")
    assert not any(token in runner or token in module for token in forbidden)


def test_generated_output_scope_and_reproducibility() -> None:
    output = json.loads(
        (ROOT / "experiments/manifests/phase4bc_output_manifest.json").read_text("utf-8")
    )
    assert output["patch_verdict"] == "PHASE 4B BOOTSTRAP CORRECTION REQUIRED AND COMPLETED"
    assert output["bootstrap_correction_required"]
    assert output["bootstrap_correction_completed"]
    assert output["reproducibility_pass"]
    assert output["phase4b_sources_unchanged"]
    assert not output["model_refitted"]
    assert not output["model_selection_performed"]
    assert not output["shap_rerun"]
    assert not output["final_holdout_loaded"]
    assert not output["final_holdout_evaluated"]
    assert not output["weather_2025_2026_acquired"]
    assert output["fg_wind_remains_frozen"]
    assert not output["later_phase_started"]
    reproducibility = pd.read_csv(ROOT / "reports/tables/phase4bc_reproducibility.csv")
    assert bool(reproducibility.iloc[0]["corrected_bootstrap_deterministic"])
    assert bool(reproducibility.iloc[0]["fixed55_metrics_deterministic"])
    assert bool(reproducibility.iloc[0]["fixed55_pr_auc_deterministic"])


def test_optional_diagnostic_status_is_explicit() -> None:
    rainfall = pd.read_csv(ROOT / "reports/tables/phase4bc_rainfall_evaluation_diagnostic.csv")
    assert rainfall.iloc[0]["status"] == (
        "RAINFALL FAILURE-SLICE PATCH NOT EXECUTABLE FROM FROZEN ARTEFACTS"
    )
    assert not bool(rainfall.iloc[0]["blocks_patch"])
    wind = pd.read_csv(ROOT / "reports/tables/phase4bc_low_wind_diagnostic.csv")
    assert "MISSING_WIND" in set(wind["wind_speed_bin_knots"])
    assert set(wind["horizon_hours"]) == set(HORIZONS)


def test_original_phase4b_files_match_phase4bc_input_manifest() -> None:
    manifest = json.loads(
        (ROOT / "experiments/manifests/phase4bc_input_manifest.json").read_text("utf-8")
    )
    assert manifest["phase4b_sources_unchanged"]
    assert manifest["phase4b_source_hashes_before"] == manifest["phase4b_source_hashes_after"]
    population_path = ROOT / manifest["phase4b_prediction_population"]["path"]
    digest = sha256_file(population_path)
    assert digest == manifest["phase4b_prediction_population"]["file_sha256"]

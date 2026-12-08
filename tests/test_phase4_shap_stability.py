"""Focused integrity tests for the frozen Phase 4 SHAP analysis."""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

from pm25_forecasting.explainability.phase4_shap_stability import (
    FG_WIND,
    PRIMARY_FAMILIES,
    WIND_DIRECTION_VALUES,
    WIND_SPEED_VALUE,
    availability_strata,
    classify_feature_families,
    load_shap_checkpoint,
)

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "configs/phase4_shap_stability.json").read_text())


def _table(name: str) -> pd.DataFrame:
    path = ROOT / "reports/tables" / name
    assert path.is_file(), f"Run scripts/run_phase4_shap_stability.py first: {path}"
    return pd.read_csv(path)


def _manifest(name: str) -> dict:
    path = ROOT / "experiments/manifests" / name
    assert path.is_file(), f"Run scripts/run_phase4_shap_stability.py first: {path}"
    return json.loads(path.read_text())


def test_frozen_primary_model_scope_and_configuration() -> None:
    lineage = _table("phase4_model_lineage.csv")
    primary = lineage[(lineage["mapping_scenario"] == "primary") & (lineage["run_id"] == "run_1")]
    assert len(primary) == 18
    assert set(primary["horizon_hours"]) == {1, 3, 6}
    assert set(primary["fold"]) == {f"validation_fold_{index:02d}" for index in range(1, 7)}
    assert set(primary["parameter_set_id"]) == {"xgb_p03_deeper_regularized"}
    assert set(primary["feature_count"]) == {114}
    assert set(primary["ordered_feature_hash"]) == {
        "051c56b6d0f1d8795fbf24051fbdc5fcbe2c9bf49eab5950572af20fe87e81d2"
    }


def test_feature_family_partition_and_exact_wind_definitions() -> None:
    input_manifest = _manifest("phase4_shap_input_manifest.json")
    inventory = pd.DataFrame(input_manifest["feature_inventory"])
    rebuilt = classify_feature_families(
        input_manifest["preflight"]["fg_wind_feature_names"],
        input_manifest["preflight"]["wind_measurement_columns"],
        input_manifest["preflight"]["wind_control_columns"],
    )
    assert len(inventory) == inventory["feature_name"].nunique() == 114
    assert set(inventory["feature_family"]) == set(PRIMARY_FAMILIES)
    assert inventory["feature_name"].tolist() == rebuilt["feature_name"].tolist()
    measurements = set(inventory.loc[inventory["is_wind_measurement"], "feature_name"])
    assert measurements == {WIND_SPEED_VALUE, *WIND_DIRECTION_VALUES}
    controls = set(inventory.loc[inventory["is_wind_control"], "feature_name"])
    assert controls == set(input_manifest["preflight"]["wind_control_columns"])
    assert len(controls) == 14


def test_model_prediction_reproduction_and_identical_validation_rows() -> None:
    reproduction = _table("phase4_shap_reproducibility.csv")
    assert len(reproduction) == 18
    assert reproduction["row_order_identical"].all()
    assert reproduction["target_order_identical"].all()
    assert reproduction["feature_order_identical"].all()
    assert reproduction["model_lineage_identical"].all()
    assert reproduction["prediction_reproduction_pass"].all()
    assert reproduction["prediction_reproduction_max_difference"].max() <= 1e-12


def test_shap_additivity_for_all_18_models() -> None:
    additivity = _table("phase4_shap_additivity.csv")
    assert len(additivity) == 18
    assert additivity["pass"].all()
    assert (additivity["failure_count"] == 0).all()
    assert (additivity["maximum_absolute_additivity_error"] <= additivity["tolerance"]).all()


def test_coverage_has_all_six_folds_and_drops_no_rows() -> None:
    coverage = _table("phase4_wind_coverage_by_fold_region.csv")
    assert set(coverage["fold"]) == {f"validation_fold_{index:02d}" for index in range(1, 7)}
    assert set(coverage["horizon_hours"]) == {1, 3, 6}
    assert set(coverage["region"]) == {"north", "south", "east", "west", "central"}
    assert set(coverage["variable"]) == {"wind_speed", "wind_direction"}
    assert len(coverage) == 3 * 6 * 5 * 2
    assert (
        coverage["usable_measurement_rows"] + coverage["missing_measurement_rows"]
        == coverage["total_validation_rows"]
    ).all()


def test_availability_strata_are_exhaustive_and_keep_missing_rows() -> None:
    sample = pd.DataFrame(
        {
            WIND_SPEED_VALUE: [1.0, 1.0, np.nan, np.nan],
            WIND_DIRECTION_VALUES[0]: [0.0, np.nan, 0.0, np.nan],
        }
    )
    assert availability_strata(sample).tolist() == ["A", "B", "C", "D"]
    strata = _table("phase4_wind_availability_strata.csv")
    assert set(strata["wind_availability_stratum"]) == {"A", "B", "C", "D"}
    assert strata["all_rows_covered"].all()
    assert strata["strata_mutually_exclusive"].all()
    assert (~strata["weather_missingness_dropped_rows"]).all()
    grouped = strata.groupby(["horizon_hours", "fold", "region"])
    assert (grouped["row_count"].sum() == 2160).all()


def test_observed_and_missing_attribution_remain_separate() -> None:
    attribution = _table("phase4_wind_measurement_attribution.csv")
    assert set(attribution["availability_condition"]) == {"observed_both", "partial_or_missing"}
    labels = dict(
        attribution[["availability_condition", "interpretation"]]
        .drop_duplicates()
        .itertuples(index=False, name=None)
    )
    assert labels["observed_both"] == "measurement-related model attribution"
    assert labels["partial_or_missing"] == "missing-path attribution"


def test_north_and_central_diagnostics_are_complete() -> None:
    north = _table("phase4_north_diagnostic.csv")
    assert len(north) == 18
    assert set(north["horizon_hours"]) == {1, 3, 6}
    assert set(north["fold"]) == {f"validation_fold_{index:02d}" for index in range(1, 7)}
    assert (north["usable_wind_rows"] + north["missing_wind_rows"] == north["total_rows"]).all()
    central = _table("phase4_central_mapping_sensitivity.csv")
    assert set(central["mapping_scenario"]) == {"primary", "exclude_high_uncertainty_stations"}
    assert set(central["feature_family"]) == set(PRIMARY_FAMILIES)
    assert set(central["additional_tuning_performed"]) == {False}


def test_deterministic_outputs_and_resumable_checkpoint_validation() -> None:
    reproduction = _table("phase4_shap_reproducibility.csv")
    assert reproduction["shap_exactly_identical"].all()
    assert reproduction["feature_importance_identical"].all()
    assert reproduction["family_importance_identical"].all()
    assert reproduction["rank_stability_identical"].all()
    assert reproduction["scientific_verdict_identical"].all()
    lineage = _table("phase4_model_lineage.csv")
    first = ROOT / lineage.iloc[0]["checkpoint_path"]
    with np.load(first, allow_pickle=False) as archive:
        signature = json.loads(str(archive["metadata_json"].item()))["input_signature"]
    loaded = load_shap_checkpoint(first, signature)
    assert loaded is not None and loaded["checkpoint_reused"]


def test_scope_guards_and_unchanged_pm25_checksum() -> None:
    model = _manifest("phase4_shap_model_manifest.json")
    assert model["final_holdout_loaded"] is False
    assert model["final_holdout_evaluated"] is False
    assert model["weather_2025_2026_acquired"] is False
    assert model["rainfall_used"] is False
    assert model["later_phase_started"] is False
    assert all(
        "rain" not in name.lower()
        for name in _manifest("phase4_shap_input_manifest.json")["preflight"][
            "fg_wind_feature_names"
        ]
    )
    pm25 = ROOT / CONFIG["inputs"]["raw_pm25_path"]
    digest = hashlib.sha256(pm25.read_bytes()).hexdigest()
    assert digest == CONFIG["inputs"]["raw_pm25_sha256"]


def test_raw_weather_and_large_shap_artifacts_are_git_ignored() -> None:
    targets = [
        "data/raw/weather/phase3a_probe/ignored.csv",
        "experiments/shap/phase4/run_1/example.npz",
    ]
    result = subprocess.run(
        ["git", "check-ignore", *targets],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0
    assert set(result.stdout.splitlines()) == set(targets)


def test_manifest_declares_full_validation_population() -> None:
    manifest = _manifest("phase4_shap_input_manifest.json")
    assert manifest["explanation_population"] == "all untouched outer-validation rows"
    assert manifest["full_row_numerical_shap"] is True
    assert manifest["sample_based"] is False
    assert manifest["feature_count"] == 114
    assert manifest["ordered_feature_hash"] == CONFIG["frozen_model"]["ordered_feature_hash"]
    assert FG_WIND == "FG_WIND"

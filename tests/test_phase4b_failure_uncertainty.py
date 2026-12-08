"""Focused scope, leakage, formula and reproducibility tests for Phase 4B."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.evaluation.phase3b2_weather_comparison import CheckpointStore
from pm25_forecasting.evaluation.phase4b_failure_uncertainty import (
    FOLDS,
    HORIZONS,
    NOMINAL_LEVELS,
    REGIONS,
    apply_interval_quantiles,
    assign_ramp_strata,
    assign_target_strata,
    calibration_windows,
    deterministic_worst_cases,
    finite_sample_absolute_quantile,
    interval_score,
    paired_block_bootstrap,
    validate_phase4b_preflight,
)
from pm25_forecasting.explainability.phase4_shap_stability import availability_strata


@pytest.fixture(scope="module")
def config() -> dict:
    return json.loads((ROOT / "configs/phase4b_failure_uncertainty.json").read_text("utf-8"))


@pytest.fixture(scope="module")
def preflight(config: dict) -> dict:
    return validate_phase4b_preflight(ROOT, config)


def test_exact_scope_constants() -> None:
    assert HORIZONS == (1, 3, 6)
    assert FOLDS == tuple(f"validation_fold_{index:02d}" for index in range(1, 7))
    assert REGIONS == ("north", "south", "east", "west", "central")
    assert NOMINAL_LEVELS == (0.8, 0.9, 0.95)


def test_frozen_feature_counts_and_hashes(preflight: dict) -> None:
    assert preflight["status"] == "PASS"
    assert len(preflight["fg0_feature_names"]) == 96
    assert preflight["fg0_hash"] == "9fba69ac579fd1d88ccff18783376444a723b0ccf34991a148958bcda47f74b4"
    assert len(preflight["fg_wind_feature_names"]) == 114
    assert preflight["fg_wind_hash"] == "051c56b6d0f1d8795fbf24051fbdc5fcbe2c9bf49eab5950572af20fe87e81d2"


def test_fixed_p03_all_primary_models(preflight: dict) -> None:
    assert preflight["exact_primary_models_pass"]
    assert preflight["fixed_p03_pass"]
    assert preflight["selected_candidate_pass"]


def test_frozen_predictions_and_shap_reproduce(preflight: dict) -> None:
    assert preflight["phase3_predictions_reproduce_pass"]
    assert preflight["phase4_predictions_reproduce_pass"]


def test_exact_recorded_outer_prediction_checkpoints(config: dict) -> None:
    phase3 = json.loads((ROOT / config["inputs"]["phase3b2_config"]).read_text("utf-8"))
    store = CheckpointStore(
        ROOT / config["inputs"]["phase3b2_checkpoint_database"],
        phase3["checkpoint"]["schema_version"],
    )
    lineage = store.lineage_frame()
    store.close()
    primary = lineage[
        (lineage["run_id"] == "primary")
        & (lineage["stage"] == "outer")
        & (lineage["feature_group"].isin(["FG0_PM25", "FG_WIND"]))
    ]
    assert len(primary) == 36
    assert set(primary["horizon_hours"]) == set(HORIZONS)
    assert set(primary["outer_fold"]) == set(FOLDS)
    assert set(primary["parameter_set_id"]) == {"xgb_p03_deeper_regularized"}
    assert primary["prediction_hash"].str.fullmatch(r"[0-9a-f]{64}").all()


def test_phase4_population_proves_no_rows_dropped() -> None:
    additivity = pd.read_csv(ROOT / "reports/tables/phase4_shap_additivity.csv")
    assert len(additivity) == 18
    assert additivity["row_count"].sum() == 194_400
    assert (additivity["row_count"] == 10_800).all()


def test_wind_availability_strata_exhaustive() -> None:
    frame = pd.DataFrame(
        {
            "weather_wind_speed_latest_completed_hour_knots": [1.0, 1.0, np.nan, np.nan],
            "weather_wind_direction_latest_completed_hour_sin": [0.0, np.nan, 0.0, np.nan],
        }
    )
    assert availability_strata(frame).tolist() == ["A", "B", "C", "D"]


def test_target_strata_use_supplied_training_thresholds() -> None:
    target = pd.Series([1, 2, 3, 4, 5], dtype=float)
    result = assign_target_strata(target, {"q50": 1, "q75": 2, "q90": 3, "q95": 4})
    assert result.tolist() == ["LOW", "MODERATE", "ELEVATED", "HIGH", "EXTREME"]


def test_ramp_strata_use_supplied_training_thresholds() -> None:
    magnitude, direction = assign_ramp_strata(
        pd.Series([-5.0, -0.2, 1.5, 5.0]), {"q50": 1.0, "q90": 3.0}, 0.5
    )
    assert magnitude.tolist() == ["RAPID_CHANGE", "STABLE", "MODERATE_CHANGE", "RAPID_CHANGE"]
    assert direction.tolist() == ["FALLING", "APPROXIMATELY_STABLE", "RISING", "RISING"]


def test_calibration_tail_strictly_precedes_validation_and_has_six_hour_embargo() -> None:
    split = {
        "outer_training_start": "2020-01-01T00:00:00+08:00",
        "outer_training_end": "2023-06-11T06:00:00+08:00",
        "outer_validation_start": "2023-06-11T13:00:00+08:00",
    }
    windows = calibration_windows(split, 90, 6)
    assert windows["calibration_end"] < windows["outer_validation_start"]
    assert windows["calibration_start"] - windows["fit_end"] == pd.Timedelta(hours=7)
    assert windows["calibration_end"] - windows["calibration_start"] == pd.Timedelta(
        days=90, hours=-1
    )


def test_finite_sample_order_statistic() -> None:
    value, k = finite_sample_absolute_quantile(np.arange(1.0, 11.0), 0.8)
    assert k == 9
    assert value == 9.0
    value, k = finite_sample_absolute_quantile(np.arange(1.0, 4.0), 0.95)
    assert k == 3
    assert value == 3.0


def test_interval_score_formula() -> None:
    target = np.array([1.0, -1.0, 4.0])
    lower = np.array([0.0, 0.0, 0.0])
    upper = np.array([2.0, 2.0, 2.0])
    assert np.allclose(interval_score(target, lower, upper, 0.8), [2.0, 12.0, 22.0])


def test_primary_unclipped_and_display_bounds_are_separate() -> None:
    population = pd.DataFrame(
        {
            "issue_time_sgt": [pd.Timestamp("2024-01-01", tz="Asia/Singapore")],
            "target_time_sgt": [pd.Timestamp("2024-01-01 01:00", tz="Asia/Singapore")],
            "region": ["north"],
            "horizon_hours": [1],
            "fold": ["validation_fold_01"],
            "target_pm25_ugm3": [1.0],
            "fg_wind_prediction": [1.0],
            "target_concentration_stratum": ["LOW"],
            "ramp_stratum": ["STABLE"],
            "ramp_direction": ["APPROXIMATELY_STABLE"],
            "wind_availability_stratum": ["D"],
            "month": [1],
            "hour": [0],
        }
    )
    quantiles = pd.DataFrame(
        [
            {
                "run_id": "run_1",
                "band_method": "HORIZON_SYMMETRIC",
                "horizon_hours": 1,
                "fold": "validation_fold_01",
                "region_condition": "ALL",
                "nominal_coverage": 0.9,
                "lower_residual_quantile": -3.0,
                "upper_residual_quantile": 3.0,
            }
        ]
    )
    result = apply_interval_quantiles(population, quantiles).iloc[0]
    assert result["lower"] == -2.0
    assert result["display_lower"] == 0.0
    assert result["upper"] == result["display_upper"] == 4.0


def _synthetic_population(hours: int = 200) -> pd.DataFrame:
    rows = []
    for fold_index in (1, 2):
        for hour in range(hours):
            issue = pd.Timestamp("2024-01-01", tz="Asia/Singapore") + pd.Timedelta(
                hours=hour + fold_index * 300
            )
            for region_index, region in enumerate(REGIONS):
                target = float((hour + region_index) % 20)
                rows.append(
                    {
                        "issue_time_sgt": issue,
                        "target_time_sgt": issue + pd.Timedelta(hours=1),
                        "horizon_hours": 1,
                        "fold": f"validation_fold_{fold_index:02d}",
                        "region": region,
                        "target_pm25_ugm3": target,
                        "fg0_prediction": target - 2.0,
                        "fg_wind_prediction": target - 1.0,
                        "persistence_prediction": target - 3.0,
                        "latest_available_pm25": target - 3.0,
                        "wind_availability_stratum": "A",
                        "target_concentration_stratum": "LOW",
                        "ramp_stratum": "STABLE",
                        "ramp_direction": "RISING",
                        "month": 1,
                        "hour": issue.hour,
                        "wind_speed_usable": True,
                        "wind_direction_usable": True,
                    }
                )
    return pd.DataFrame(rows)


def test_paired_bootstrap_preserves_pairing_and_issue_time_groups() -> None:
    population = _synthetic_population()
    first = paired_block_bootstrap(population, 100, 24, 42)
    second = paired_block_bootstrap(population, 100, 24, 42)
    pd.testing.assert_frame_equal(first, second)
    assert first.iloc[0]["observed_paired_mae_delta"] == -1.0
    assert first.iloc[0]["issue_time_count"] == 400
    assert first.iloc[0]["bootstrap_mean_delta"] == -1.0


def test_worst_case_selection_is_deterministic_and_deduplicated() -> None:
    population = _synthetic_population(30)
    first = deterministic_worst_cases(population, 10)
    second = deterministic_worst_cases(population, 10)
    pd.testing.assert_frame_equal(first, second)
    assert not first.duplicated(
        ["issue_time_sgt", "target_time_sgt", "horizon_hours", "fold", "region"]
    ).any()
    assert first["category"].str.len().gt(0).all()


def test_north_zero_wind_diagnostic_is_preserved(preflight: dict) -> None:
    assert preflight["north_zero_usable_wind_pass"]


def test_central_mapping_limitation_is_preserved(config: dict) -> None:
    central = pd.read_csv(ROOT / config["inputs"]["phase4_central_diagnostic"])
    assert set(central["mapping_scenario"]) == {"primary", "exclude_high_uncertainty_stations"}
    sensitivity = central[central["mapping_scenario"] == "exclude_high_uncertainty_stations"]
    assert (sensitivity["usable_wind_percentage"] == 0).all()


def test_final_holdout_is_forbidden(config: dict, preflight: dict) -> None:
    assert not config["scope"]["final_holdout_access_allowed"]
    assert preflight["holdout_sealed_pass"]


def test_no_2025_2026_weather_or_rainfall_or_retuning(config: dict, preflight: dict) -> None:
    assert not config["scope"]["weather_2025_2026_acquisition_allowed"]
    assert not config["scope"]["rainfall_allowed"]
    assert not config["scope"]["parameter_selection_allowed"]
    assert preflight["no_2025_2026_weather_pass"]
    assert preflight["rainfall_absent_pass"]
    assert preflight["no_retuning_pass"]


def test_raw_and_large_uncertainty_paths_are_git_ignored() -> None:
    for path in (
        "data/raw/weather/probe.csv",
        "experiments/uncertainty/phase4b/probe.csv",
    ):
        result = subprocess.run(
            ["git", "check-ignore", "-q", path], cwd=ROOT, check=False
        )
        assert result.returncode == 0


def test_pm25_checksum_unchanged(preflight: dict) -> None:
    assert preflight["pm25_hash"] == "463bc213c94f0775358a202240f6f0d89aed1f83c9744611a068a8bc7fbe2a69"


def test_calibration_checkpoint_design_is_resumable(config: dict) -> None:
    assert config["artifacts"]["atomic_write"]
    assert config["artifacts"]["checkpoint_schema_version"] == "phase4b_checkpoint_v1"
    assert config["reproducibility"]["runs"] == ["run_1", "run_2"]


def test_no_shap_rerun(preflight: dict) -> None:
    assert preflight["no_shap_rerun_pass"]


def test_executed_prediction_population_is_exact_and_unchanged() -> None:
    manifest = json.loads(
        (ROOT / "experiments/manifests/phase4b_input_manifest.json").read_text("utf-8")
    )
    population = manifest["prediction_population"]
    assert population["rows"] == 194_400
    assert population["horizons"] == [1, 3, 6]
    assert population["folds"] == list(FOLDS)
    assert population["regions"] == list(REGIONS)
    assert len(manifest["frozen_prediction_lineage"]) == 36


def test_executed_training_threshold_tables_are_complete() -> None:
    targets = pd.read_csv(ROOT / "reports/tables/phase4b_target_stratum_thresholds.csv")
    ramps = pd.read_csv(ROOT / "reports/tables/phase4b_ramp_stratum_thresholds.csv")
    assert len(targets) == len(ramps) == 18
    assert set(targets["horizon_hours"]) == set(HORIZONS)
    assert set(targets["fold"]) == set(FOLDS)
    assert (targets[["q50", "q75", "q90", "q95"]].diff(axis=1).iloc[:, 1:] >= 0).all().all()
    assert ramps[["q50", "q90"]].notna().all().all()
    assert (ramps["q90"] >= ramps["q50"]).all()
    assert (
        ramps["usable_ramp_training_rows"] + ramps["missing_ramp_reference_rows"]
        == ramps["training_rows"]
    ).all()


def test_executed_calibration_windows_exclude_tail_and_outer_validation() -> None:
    manifest = json.loads(
        (ROOT / "experiments/manifests/phase4b_calibration_manifest.json").read_text("utf-8")
    )
    assert len(manifest["lineage"]) == 36
    for row in manifest["lineage"]:
        assert pd.Timestamp(row["maximum_fit_target_time"]) < pd.Timestamp(
            row["calibration_start"]
        )
        assert pd.Timestamp(row["calibration_end"]) < pd.Timestamp(
            row["outer_validation_start"]
        )
        assert row["parameter_set_id"] == "xgb_p03_deeper_regularized"
        assert row["feature_count"] == 114


def test_executed_interval_quantiles_have_exact_levels_and_order_indices() -> None:
    quantiles = pd.read_csv(ROOT / "reports/tables/phase4b_interval_quantiles.csv")
    assert set(quantiles["nominal_coverage"]) == set(NOMINAL_LEVELS)
    primary = quantiles[quantiles["band_method"] == "HORIZON_SYMMETRIC"]
    assert (primary["calibration_n"] == 10_800).all()
    expected = np.ceil((primary["calibration_n"] + 1) * primary["nominal_coverage"])
    expected = np.minimum(expected, primary["calibration_n"])
    assert np.array_equal(primary["lower_order_index"].to_numpy(), expected.to_numpy())


def test_executed_primary_intervals_cover_every_outer_row_per_level() -> None:
    metrics = pd.read_csv(ROOT / "reports/tables/phase4b_interval_metrics_overall.csv")
    primary = metrics[
        (metrics["run_id"] == "run_1")
        & (metrics["band_method"] == "HORIZON_SYMMETRIC")
    ]
    assert len(primary) == 9
    assert (primary["n"] == 64_800).all()
    assert np.isfinite(primary["mean_interval_width"]).all()
    assert np.isfinite(primary["mean_interval_score"]).all()


def test_executed_reproducibility_and_resumability_pass() -> None:
    reproducibility = pd.read_csv(ROOT / "reports/tables/phase4b_reproducibility.csv")
    assert bool(reproducibility.iloc[0]["reproducibility_pass"])
    assert reproducibility.iloc[0]["maximum_calibration_prediction_difference"] == 0
    assert reproducibility.iloc[0]["maximum_residual_quantile_difference"] == 0
    output = json.loads(
        (ROOT / "experiments/manifests/phase4b_output_manifest.json").read_text("utf-8")
    )
    assert output["latest_invocation_runtime"]["calibration_checkpoints_reused"] == 36
    assert output["reproducibility_pass"]


def test_executed_scope_audit_keeps_holdout_sealed() -> None:
    output = json.loads(
        (ROOT / "experiments/manifests/phase4b_output_manifest.json").read_text("utf-8")
    )
    assert not output["final_holdout_loaded"]
    assert not output["final_holdout_evaluated"]
    assert not output["weather_2025_2026_acquired"]
    assert not output["rainfall_used"]
    assert not output["later_phase_started"]


def test_ignored_artifacts_are_fully_manifested_and_ignored() -> None:
    output = json.loads(
        (ROOT / "experiments/manifests/phase4b_output_manifest.json").read_text("utf-8")
    )
    assert output["ignored_artifact_count"] == len(output["ignored_artifacts"]) == 41
    assert output["ignored_artifact_total_bytes"] > 0
    for artifact in output["ignored_artifacts"]:
        assert artifact["file_size_bytes"] > 0
        assert len(artifact["sha256"]) == 64
        result = subprocess.run(
            ["git", "check-ignore", "-q", artifact["path"]], cwd=ROOT, check=False
        )
        assert result.returncode == 0

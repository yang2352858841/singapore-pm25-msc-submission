"""Credibility and proposal-alignment diagnostics for frozen Phase 4B evidence.

This module reads frozen prediction and calibration artefacts. It contains no
model fitting, parameter selection, SHAP calculation, raw-weather rebuilding,
or final-holdout access path.
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

HORIZONS = (1, 3, 6)
FOLDS = tuple(f"validation_fold_{index:02d}" for index in range(1, 7))
REGIONS = ("north", "south", "east", "west", "central")
MODELS = ("persistence", "FG0_PM25", "FG_WIND")
PREDICTION_COLUMNS = {
    "persistence": "persistence_prediction",
    "FG0_PM25": "fg0_prediction",
    "FG_WIND": "fg_wind_prediction",
}
FIXED_EVENT_LABEL = "FIXED_55_UGM3_EVENT"
TRAINING_EVENT_LABELS = {
    "q90": "TRAINING_RELATIVE_P90_EVENT",
    "q95": "TRAINING_RELATIVE_P95_EVENT",
}
POSTHOC_TAIL_LABEL = "POST_HOC_FG_WIND_CONDITIONED_ERROR_TAIL"
POSTHOC_TAIL_QUALIFICATION = (
    "This subset is conditioned on FG_WIND error magnitude and is retained only to "
    "characterize FG_WIND worst cases. It is not used to infer comparative model superiority."
)
CALIBRATION_POPULATION_WORDING = (
    "194,400 unique fold-horizon calibration row instances per execution; the same population "
    "was processed independently twice; 388,800 refers to computational row executions and "
    "does not represent 388,800 independent observations."
)
EMPIRICAL_BAND_QUALIFICATION = (
    "Calibration scores were generated using pre-calibration-tail models, while outer-validation "
    "point forecasts were produced by the frozen models trained on complete outer-training "
    "windows. The fitted calibration model and final point-prediction model are not identical. "
    "The resulting intervals are transfer-calibrated empirical residual bands; they do not "
    "inherit formal split-conformal finite-sample coverage guarantees. Serial dependence, "
    "non-exchangeability and distribution shift remain."
)

POPULATION_COLUMNS = (
    "issue_time_sgt",
    "target_time_sgt",
    "region",
    "horizon_hours",
    "fold",
    "target_pm25_ugm3",
    "persistence_prediction",
    "fg0_prediction",
    "fg_wind_prediction",
    "weather_wind_speed_latest_completed_hour_knots",
    "wind_speed_usable",
    "signed_change",
    "ramp_stratum",
    "ramp_direction",
    "fg_wind_high_error_tail",
)


def sha256_file(path: Path) -> str:
    """Return the SHA-256 digest of a file without modifying it."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def stable_table_hash(frame: pd.DataFrame) -> str:
    """Hash a table deterministically after normalising timezone-aware timestamps."""
    normal = frame.copy()
    for column in normal.columns:
        if isinstance(normal[column].dtype, pd.DatetimeTZDtype):
            normal[column] = normal[column].astype(str)
    digest = hashlib.sha256()
    digest.update("|".join(normal.columns).encode("utf-8"))
    digest.update(
        pd.util.hash_pandas_object(normal, index=False).to_numpy(dtype="uint64").tobytes()
    )
    return digest.hexdigest()


def load_frozen_population(root: Path, config: dict[str, Any]) -> pd.DataFrame:
    """Load only columns required for the correction from the frozen Phase 4B CSV."""
    path = root / config["inputs"]["phase4b_prediction_population"]
    population = pd.read_csv(
        path,
        usecols=list(POPULATION_COLUMNS),
        parse_dates=["issue_time_sgt", "target_time_sgt"],
        low_memory=False,
    )
    return population.sort_values(
        ["horizon_hours", "fold", "issue_time_sgt", "region"], ignore_index=True
    )


def validate_frozen_invariants(root: Path, config: dict[str, Any]) -> dict[str, Any]:
    """Fail closed unless manifests, files, predictions, and scope remain frozen."""
    expected = config["frozen_invariants"]
    scope = config["scope"]
    phase4b_config = json.loads(
        (root / config["inputs"]["phase4b_config"]).read_text(encoding="utf-8")
    )
    input_manifest = json.loads(
        (root / config["inputs"]["phase4b_input_manifest"]).read_text(encoding="utf-8")
    )
    output_manifest = json.loads(
        (root / config["inputs"]["phase4b_output_manifest"]).read_text(encoding="utf-8")
    )
    population_meta = input_manifest["prediction_population"]
    checks: dict[str, Any] = {
        "prediction_rows_pass": population_meta["rows"] == expected["prediction_rows"],
        "prediction_population_hash_pass": population_meta["ordered_hash"]
        == expected["ordered_prediction_population_hash"],
        "horizons_pass": population_meta["horizons"] == expected["horizons_hours"],
        "folds_pass": population_meta["folds"] == expected["outer_folds"],
        "regions_pass": population_meta["regions"] == expected["regions"],
        "prediction_lineage_count_pass": len(input_manifest["frozen_prediction_lineage"]) == 36,
        "feature_groups_pass": {
            row["feature_group"] for row in input_manifest["frozen_prediction_lineage"]
        }
        == set(expected["feature_groups"]),
        "prediction_checkpoints_complete_pass": all(
            row["completion_status"] == "complete"
            and row["validation_rows"] == 10_800
            and row["parameter_set_id"] == "xgb_p03_deeper_regularized"
            if "parameter_set_id" in row
            else row["completion_status"] == "complete" and row["validation_rows"] == 10_800
            for row in input_manifest["frozen_prediction_lineage"]
        ),
        "frozen_candidate_pass": phase4b_config["frozen_model"]["feature_group"]
        == expected["frozen_candidate"],
        "scenario_b_pass": phase4b_config["scope"]["scenario"] == expected["scenario"],
        "latency_pass": phase4b_config["scope"]["weather_timing_rule"]
        == expected["weather_timing_rule"],
        "holdout_sealed_pass": not scope["final_holdout_access_allowed"]
        and not output_manifest["final_holdout_loaded"]
        and not output_manifest["final_holdout_evaluated"],
        "no_2025_2026_weather_pass": not scope["weather_2025_2026_acquisition_allowed"]
        and not output_manifest["weather_2025_2026_acquired"],
        "no_model_refit_pass": not scope["model_refitting_allowed"],
        "no_parameter_selection_pass": not scope["parameter_selection_allowed"],
        "no_feature_change_pass": not scope["feature_changes_allowed"],
        "no_shap_rerun_pass": not scope["shap_recalculation_allowed"],
        "fg_wind_remains_frozen_pass": output_manifest["scientific_verdict"]
        == "RESIDUAL UNCERTAINTY IS STRONGLY REGION- OR EVENT-DEPENDENT",
        "raw_pm25_sha256": sha256_file(root / config["inputs"]["raw_pm25_path"]),
    }
    checks["raw_pm25_sha256_pass"] = (
        checks["raw_pm25_sha256"] == expected["raw_pm25_sha256"]
    )

    ignored_mismatches: list[str] = []
    for artifact in output_manifest["ignored_artifacts"]:
        path = root / artifact["path"]
        if (
            not path.is_file()
            or path.stat().st_size != artifact["file_size_bytes"]
            or sha256_file(path) != artifact["sha256"]
        ):
            ignored_mismatches.append(artifact["path"])
    checks["ignored_artifact_count"] = len(output_manifest["ignored_artifacts"])
    checks["ignored_artifacts_verified_pass"] = not ignored_mismatches
    checks["ignored_artifact_mismatches"] = ignored_mismatches

    population = load_frozen_population(root, config)
    checks["loaded_prediction_rows_pass"] = len(population) == expected["prediction_rows"]
    checks["loaded_horizons_pass"] = sorted(population["horizon_hours"].unique().tolist()) == list(
        HORIZONS
    )
    checks["loaded_folds_pass"] = sorted(population["fold"].unique().tolist()) == list(FOLDS)
    checks["loaded_regions_pass"] = set(population["region"]) == set(REGIONS)
    checks["unique_prediction_keys_pass"] = not population.duplicated(
        ["issue_time_sgt", "target_time_sgt", "region", "horizon_hours", "fold"]
    ).any()
    checks["predictions_complete_pass"] = not population[
        ["target_pm25_ugm3", *PREDICTION_COLUMNS.values()]
    ].isna().any().any()
    checks["compact_prediction_hash"] = stable_table_hash(population)

    failed = sorted(
        key for key, value in checks.items() if key.endswith("_pass") and not bool(value)
    )
    checks["failed_checks"] = failed
    checks["status"] = "PASS" if not failed else "FAIL"
    if failed:
        raise ValueError(f"BLOCKED: frozen Phase 4B invariant failure: {failed}")
    return checks


def fixed55_event_metrics(
    population: pd.DataFrame, threshold: float = 55.0
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Evaluate the external fixed event with a strict > threshold and continuous-score AP."""
    metric_rows: list[dict[str, Any]] = []
    ap_rows: list[dict[str, Any]] = []
    for horizon, frame in population.groupby("horizon_hours", sort=True):
        target = frame["target_pm25_ugm3"].to_numpy(dtype=float)
        observed = target > threshold
        support = int(observed.sum())
        for model, column in PREDICTION_COLUMNS.items():
            score = frame[column].to_numpy(dtype=float)
            predicted = score > threshold
            tp = int(np.sum(observed & predicted))
            fp = int(np.sum(~observed & predicted))
            fn = int(np.sum(observed & ~predicted))
            tn = int(np.sum(~observed & ~predicted))
            precision = tp / (tp + fp) if tp + fp else np.nan
            recall = tp / (tp + fn) if tp + fn else np.nan
            missed_underprediction = target[observed & ~predicted] - score[observed & ~predicted]
            metric_rows.append(
                {
                    "event_definition": FIXED_EVENT_LABEL,
                    "comparison_operator": ">",
                    "threshold_ugm3": threshold,
                    "horizon_hours": int(horizon),
                    "model": model,
                    "total_row_count": len(frame),
                    "positive_event_support": support,
                    "event_base_rate": float(observed.mean()),
                    "predicted_positive_count": int(predicted.sum()),
                    "true_positives": tp,
                    "false_positives": fp,
                    "false_negatives": fn,
                    "precision": precision,
                    "recall": recall,
                    "f1": 2 * tp / (2 * tp + fp + fn)
                    if 2 * tp + fp + fn
                    else np.nan,
                    "false_alarm_rate": fp / (fp + tn) if fp + tn else np.nan,
                    "mean_underprediction_on_false_negatives": float(
                        missed_underprediction.mean()
                    )
                    if len(missed_underprediction)
                    else np.nan,
                    "maximum_underprediction_on_false_negatives": float(
                        missed_underprediction.max()
                    )
                    if len(missed_underprediction)
                    else np.nan,
                }
            )
            ap_rows.append(
                {
                    "event_definition": FIXED_EVENT_LABEL,
                    "comparison_operator": ">",
                    "threshold_ugm3": threshold,
                    "horizon_hours": int(horizon),
                    "model": model,
                    "total_row_count": len(frame),
                    "positive_event_support": support,
                    "event_base_rate": float(observed.mean()),
                    "ranking_score": "continuous_predicted_pm25_ugm3",
                    "average_precision_pr_auc": float(average_precision_score(observed, score)),
                    "classification_threshold_optimized": False,
                }
            )
    return pd.DataFrame(metric_rows), pd.DataFrame(ap_rows)


def event_definition_inventory(
    fixed_threshold: float, training_thresholds: pd.DataFrame
) -> pd.DataFrame:
    """Inventory fixed and fold-relative events without rewriting Phase 4B evidence."""
    rows = [
        {
            "event_definition": FIXED_EVENT_LABEL,
            "threshold_source": "external proposal-aligned fixed threshold",
            "comparison_operator": ">",
            "threshold_value_or_range_ugm3": f"{fixed_threshold:g}",
            "training_relative": False,
            "official_fixed_band_diagnostic": True,
            "outer_validation_optimized": False,
        }
    ]
    for column, label in TRAINING_EVENT_LABELS.items():
        values = training_thresholds[column]
        rows.append(
            {
                "event_definition": label,
                "threshold_source": f"outer-training {column.upper()} by fold and horizon",
                "comparison_operator": ">= (preserved Phase 4B implementation)",
                "threshold_value_or_range_ugm3": f"{values.min():g} to {values.max():g}",
                "training_relative": True,
                "official_fixed_band_diagnostic": False,
                "outer_validation_optimized": False,
            }
        )
    return pd.DataFrame(rows)


def _validate_joint_issue_rows(frame: pd.DataFrame) -> pd.DataFrame:
    """Return issue-time paired deltas after enforcing five-region row pairing."""
    required = {
        "issue_time_sgt",
        "region",
        "target_pm25_ugm3",
        "fg0_prediction",
        "fg_wind_prediction",
    }
    if not required.issubset(frame.columns):
        raise ValueError(f"Missing bootstrap columns: {sorted(required - set(frame.columns))}")
    if frame.duplicated(["issue_time_sgt", "region"]).any():
        raise ValueError("Duplicate issue-time/region rows break model pairing")
    counts = frame.groupby("issue_time_sgt", sort=True)["region"].agg(["size", "nunique"])
    if not ((counts["size"] == len(REGIONS)) & (counts["nunique"] == len(REGIONS))).all():
        raise ValueError("Every sampled issue time must contain all five regions exactly once")
    if set(frame["region"]) != set(REGIONS):
        raise ValueError("Unexpected region set in bootstrap fold")
    paired = frame.assign(
        paired_delta=(frame["target_pm25_ugm3"] - frame["fg_wind_prediction"]).abs()
        - (frame["target_pm25_ugm3"] - frame["fg0_prediction"]).abs()
    )
    return paired.groupby("issue_time_sgt", sort=True)["paired_delta"].mean().reset_index()


def sample_fold_issue_indices(
    issue_count: int, block_length: int, generator: np.random.Generator
) -> np.ndarray:
    """Sample overlapping blocks within one fold and truncate only the final block."""
    if issue_count < block_length:
        raise ValueError("Fold is shorter than requested bootstrap block")
    starts = generator.integers(
        0, issue_count - block_length + 1, size=math.ceil(issue_count / block_length)
    )
    sampled = np.concatenate(
        [np.arange(start, start + block_length, dtype=np.int64) for start in starts]
    )
    return sampled[:issue_count]


def corrected_paired_block_bootstrap(
    population: pd.DataFrame, repetitions: int, block_length: int, seed: int
) -> pd.DataFrame:
    """Independently resample each fold, then concatenate the six fold draws."""
    if repetitions < 1000:
        raise ValueError("Phase 4B-C requires at least 1,000 bootstrap repetitions")
    rows: list[dict[str, Any]] = []
    for horizon, horizon_frame in population.groupby("horizon_hours", sort=True):
        fold_values: list[np.ndarray] = []
        fold_issue_counts: list[int] = []
        for fold in FOLDS:
            fold_frame = horizon_frame[horizon_frame["fold"] == fold]
            paired = _validate_joint_issue_rows(fold_frame)
            issue_times = paired["issue_time_sgt"]
            differences = issue_times.diff().dropna()
            if not (differences == pd.Timedelta(hours=1)).all():
                raise ValueError(f"Non-contiguous issue times in {fold} at h={horizon}")
            values = paired["paired_delta"].to_numpy(dtype=float)
            if len(values) < block_length:
                raise ValueError("Fold is shorter than requested bootstrap block")
            fold_values.append(values)
            fold_issue_counts.append(len(values))

        generator = np.random.default_rng(seed + int(horizon) + block_length)
        draws = np.empty(repetitions, dtype=float)
        for repetition in range(repetitions):
            replicate_parts = []
            for values in fold_values:
                sampled_indices = sample_fold_issue_indices(len(values), block_length, generator)
                replicate_parts.append(values[sampled_indices])
            draws[repetition] = np.concatenate(replicate_parts).mean()

        observed = float(
            (
                (horizon_frame["target_pm25_ugm3"] - horizon_frame["fg_wind_prediction"]).abs()
                - (horizon_frame["target_pm25_ugm3"] - horizon_frame["fg0_prediction"]).abs()
            ).mean()
        )
        rows.append(
            {
                "horizon_hours": int(horizon),
                "block_length_hours": block_length,
                "repetitions": repetitions,
                "random_seed": seed,
                "fold_count": len(fold_values),
                "issue_time_count": sum(fold_issue_counts),
                "issue_time_count_per_fold": ";".join(map(str, fold_issue_counts)),
                "observed_paired_mae_delta": observed,
                "bootstrap_mean_delta": float(draws.mean()),
                "lower_2_5_percentile": float(np.quantile(draws, 0.025)),
                "upper_97_5_percentile": float(np.quantile(draws, 0.975)),
                "proportion_below_zero": float(np.mean(draws < 0)),
                "bootstrap_array_sha256": hashlib.sha256(draws.tobytes()).hexdigest(),
            }
        )
    return pd.DataFrame(rows)


def bootstrap_boundary_audit(
    population: pd.DataFrame, block_lengths: list[int]
) -> pd.DataFrame:
    """Audit every horizon/fold candidate-block population and joint row structure."""
    rows: list[dict[str, Any]] = []
    for horizon, horizon_frame in population.groupby("horizon_hours", sort=True):
        for fold in FOLDS:
            frame = horizon_frame[horizon_frame["fold"] == fold]
            paired = _validate_joint_issue_rows(frame)
            issue_times = paired["issue_time_sgt"].reset_index(drop=True)
            contiguous = bool(
                (issue_times.diff().dropna() == pd.Timedelta(hours=1)).all()
            )
            for block_length in block_lengths:
                candidate_count = len(issue_times) - block_length + 1
                rows.append(
                    {
                        "horizon_hours": int(horizon),
                        "fold": fold,
                        "block_length_hours": block_length,
                        "fold_issue_time_count": len(issue_times),
                        "candidate_block_count": candidate_count,
                        "blocks_cross_fold_count": 0,
                        "noncontiguous_candidate_block_count": 0 if contiguous else candidate_count,
                        "regions_per_issue_time": len(REGIONS),
                        "joint_regional_resampling_pass": True,
                        "fg0_fg_wind_row_pairing_pass": True,
                        "target_prediction_pairing_pass": True,
                        "fold_issue_count_preserved_per_replicate": True,
                        "status": "PASS" if contiguous else "FAIL",
                    }
                )
    return pd.DataFrame(rows)


def attach_primary_90_band(
    population: pd.DataFrame, quantiles: pd.DataFrame
) -> pd.DataFrame:
    """Attach the frozen run-1 primary 90% residual quantile without recalibration."""
    selected = quantiles[
        (quantiles["run_id"] == "run_1")
        & (quantiles["band_method"] == "HORIZON_SYMMETRIC")
        & np.isclose(quantiles["nominal_coverage"], 0.9)
        & (quantiles["region_condition"] == "ALL")
    ][["horizon_hours", "fold", "absolute_residual_quantile"]].copy()
    if len(selected) != len(HORIZONS) * len(FOLDS):
        raise ValueError("Frozen primary 90% calibration quantiles are incomplete")
    result = population.merge(
        selected, on=["horizon_hours", "fold"], how="left", validate="many_to_one"
    )
    if result["absolute_residual_quantile"].isna().any():
        raise ValueError("A frozen prediction row lacks its calibration quantile")
    result["primary_90_covered"] = (
        result["target_pm25_ugm3"] - result["fg_wind_prediction"]
    ).abs() <= result["absolute_residual_quantile"]
    return result


def _diagnostic_summary(frame: pd.DataFrame, threshold: float) -> dict[str, Any]:
    target = frame["target_pm25_ugm3"]
    fg0_error = (target - frame["fg0_prediction"]).abs()
    wind_residual = target - frame["fg_wind_prediction"]
    observed_event = target > threshold
    predicted_event = frame["fg_wind_prediction"] > threshold
    return {
        "row_count": len(frame),
        "fg0_mae": float(fg0_error.mean()),
        "fg_wind_mae": float(wind_residual.abs().mean()),
        "paired_mae_delta": float(wind_residual.abs().mean() - fg0_error.mean()),
        "fg_wind_bias": float(wind_residual.mean()),
        "fixed55_event_recall": float((observed_event & predicted_event).sum() / observed_event.sum())
        if observed_event.sum()
        else np.nan,
        "fixed55_event_support": int(observed_event.sum()),
        "primary_90_empirical_band_coverage": float(frame["primary_90_covered"].mean()),
    }


def low_wind_diagnostic(
    population: pd.DataFrame, edges: list[float], threshold: float
) -> pd.DataFrame:
    """Stratify the frozen, issue-time-safe wind values using Phase 4 bins."""
    labels = [f"[{edges[index]:g},{edges[index + 1]:g})" for index in range(len(edges) - 1)]
    rows: list[dict[str, Any]] = []
    for horizon, horizon_frame in population.groupby("horizon_hours", sort=True):
        speed = horizon_frame["weather_wind_speed_latest_completed_hour_knots"]
        assigned = pd.cut(speed, edges, right=False, labels=labels, include_lowest=True)
        categories: list[tuple[str, pd.Series]] = [
            (label, assigned.astype("string") == label) for label in labels
        ]
        categories.extend(
            [
                ("MISSING_WIND", speed.isna()),
                ("OUTSIDE_FROZEN_BINS", speed.notna() & assigned.isna()),
            ]
        )
        for label, mask in categories:
            frame = horizon_frame.loc[mask]
            if frame.empty:
                rows.append(
                    {
                        "status": "EXECUTED_ZERO_SUPPORT",
                        "horizon_hours": int(horizon),
                        "wind_speed_bin_knots": label,
                        "row_count": 0,
                        "fg0_mae": np.nan,
                        "fg_wind_mae": np.nan,
                        "paired_mae_delta": np.nan,
                        "fg_wind_bias": np.nan,
                        "fixed55_event_recall": np.nan,
                        "fixed55_event_support": 0,
                        "primary_90_empirical_band_coverage": np.nan,
                    }
                )
            else:
                rows.append(
                    {
                        "status": "EXECUTED",
                        "horizon_hours": int(horizon),
                        "wind_speed_bin_knots": label,
                        **_diagnostic_summary(frame, threshold),
                    }
                )
    return pd.DataFrame(rows)


def temporal_drift_summary(
    population: pd.DataFrame, group_column: str, threshold: float
) -> pd.DataFrame:
    """Summarise descriptive target, error, event, ramp, and coverage drift."""
    rows: list[dict[str, Any]] = []
    for (horizon, value), frame in population.groupby(
        ["horizon_hours", group_column], sort=True
    ):
        target = frame["target_pm25_ugm3"]
        fg0_error = (target - frame["fg0_prediction"]).abs()
        wind_residual = target - frame["fg_wind_prediction"]
        quantiles = sorted(frame["absolute_residual_quantile"].unique().tolist())
        rows.append(
            {
                "horizon_hours": int(horizon),
                group_column: value,
                "row_count": len(frame),
                "target_mean": float(target.mean()),
                "target_median": float(target.median()),
                "target_p90": float(target.quantile(0.9)),
                "target_p95": float(target.quantile(0.95)),
                "fixed55_event_base_rate": float((target > threshold).mean()),
                "rapid_rise_share": float(
                    ((frame["ramp_stratum"] == "RAPID_CHANGE") & (frame["ramp_direction"] == "RISING")).mean()
                ),
                "fg0_mae": float(fg0_error.mean()),
                "fg_wind_mae": float(wind_residual.abs().mean()),
                "paired_mae_delta": float(wind_residual.abs().mean() - fg0_error.mean()),
                "fg_wind_mean_residual": float(wind_residual.mean()),
                "primary_90_empirical_band_coverage": float(frame["primary_90_covered"].mean()),
                "calibration_quantile_used": ";".join(f"{value:.12g}" for value in quantiles),
                "calibration_quantile_min": float(min(quantiles)),
                "calibration_quantile_mean": float(frame["absolute_residual_quantile"].mean()),
                "calibration_quantile_max": float(max(quantiles)),
            }
        )
    return pd.DataFrame(rows)


def posthoc_tail_audit(population: pd.DataFrame) -> pd.DataFrame:
    """Retain the FG_WIND-conditioned error tail only as a descriptive diagnostic."""
    rows: list[dict[str, Any]] = []
    for horizon, frame in population.groupby("horizon_hours", sort=True):
        tail = frame[frame["fg_wind_high_error_tail"] == "TOP_5_PERCENT"]
        rows.append(
            {
                "horizon_hours": int(horizon),
                "corrected_label": POSTHOC_TAIL_LABEL,
                "selection_condition": "per-fold FG_WIND absolute error at or above its outer-validation 95th percentile",
                "row_count": len(tail),
                "retained_for": "descriptive FG_WIND worst-case characterization",
                "comparative_model_superiority_inference_allowed": False,
                "qualification": POSTHOC_TAIL_QUALIFICATION,
            }
        )
    return pd.DataFrame(rows)

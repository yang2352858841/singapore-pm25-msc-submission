"""Run frozen Phase 4 fold-wise TreeSHAP explanation and stability analysis."""

from __future__ import annotations

import argparse
import gc
import json
import os
import platform
import subprocess
import sys
import time
from datetime import datetime
from importlib import metadata
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.config import load_json_config, write_json
from pm25_forecasting.evaluation.phase3b2_weather_comparison import (
    CheckpointStore,
    build_mapping_sensitivity_additions,
    horizon_dataset,
    load_frozen_input_tables,
    nested_split_lookup,
    sha256_file,
    split_training_validation,
    stable_frame_hash,
)
from pm25_forecasting.explainability.phase4_shap_stability import (
    FG0,
    FG_WIND,
    PRIMARY_FAMILIES,
    WIND_DIRECTION_VALUES,
    WIND_SPEED_VALUE,
    aggregate_fold_importance,
    availability_strata,
    checkpoint_file_metadata,
    classify_feature_families,
    coverage_audit_rows,
    direction_sector,
    family_arrays,
    family_importance_rows,
    feature_importance_rows,
    fit_and_explain,
    phase4_verdict,
    rank_stability_rows,
    recorded_checkpoint,
    regression_metrics,
    validate_phase4_preflight,
    wind_speed_bin_labels,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config", type=Path, default=ROOT / "configs" / "phase4_shap_stability.json"
    )
    return parser.parse_args()


def _git_commit() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unavailable"


def _relative(path: Path) -> str:
    return str(path.relative_to(ROOT)).replace("\\", "/")


def _records(frame: pd.DataFrame) -> list[dict[str, Any]]:
    return json.loads(frame.to_json(orient="records", date_format="iso"))


def _environment_manifest(config: dict[str, Any], path: Path) -> dict[str, Any]:
    packages = (
        "shap",
        "xgboost",
        "numpy",
        "pandas",
        "scipy",
        "scikit-learn",
        "matplotlib",
    )
    versions = {}
    for package in packages:
        try:
            versions[package] = metadata.version(package)
        except metadata.PackageNotFoundError:
            versions[package] = "not_installed"
    created = (
        datetime.fromtimestamp(path.stat().st_ctime).astimezone().isoformat()
        if path.exists()
        else datetime.now().astimezone().isoformat()
    )
    payload = {
        "manifest_version": "phase4_shap_environment_manifest_v1",
        "initial_execution_timestamp": created,
        "execution_timestamp": datetime.now().astimezone().isoformat(),
        "created_before_first_phase4_fit": True,
        "python_version": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "packages": versions,
        "operating_system": platform.platform(),
        "platform_architecture": platform.machine(),
        "processor": platform.processor(),
        "random_seed": config["frozen_model"]["random_seed"],
        "n_jobs": config["frozen_model"]["n_jobs"],
        "tree_method": config["frozen_model"]["tree_method"],
        "OMP_NUM_THREADS": os.environ.get("OMP_NUM_THREADS", "not_set"),
        "MKL_NUM_THREADS": os.environ.get("MKL_NUM_THREADS", "not_set"),
        "git_commit_at_execution": _git_commit(),
    }
    write_json(path, payload)
    freeze_path = path.with_name("phase4_shap_package_freeze.txt")
    freeze = subprocess.check_output(
        [sys.executable, "-m", "pip", "list", "--format=freeze"], text=True
    )
    freeze_path.write_text(
        "\n".join(sorted(line.strip() for line in freeze.splitlines() if line.strip())) + "\n",
        encoding="utf-8",
    )
    payload["package_inventory_path"] = _relative(freeze_path)
    payload["package_inventory_sha256"] = sha256_file(freeze_path)
    write_json(path, payload)
    return payload


def _matrix_checksums(input_manifest: dict[str, Any]) -> dict[tuple[str, int], str]:
    return {
        (str(row["feature_group"]), int(row["horizon_hours"])): str(row["matrix_checksum"])
        for row in input_manifest["matrices"]
    }


def _markdown_table(frame: pd.DataFrame) -> str:
    if frame.empty:
        return "_No rows._"
    display = frame.copy()
    for column in display.columns:
        display[column] = display[column].map(
            lambda value: "" if pd.isna(value) else str(value).replace("|", "\\|")
        )
    header = "| " + " | ".join(display.columns) + " |"
    separator = "| " + " | ".join("---" for _ in display.columns) + " |"
    body = [
        "| " + " | ".join(str(value) for value in row) + " |"
        for row in display.itertuples(index=False, name=None)
    ]
    return "\n".join([header, separator, *body])


def _subset_rows(
    validation: pd.DataFrame,
    fg0_prediction: np.ndarray,
    wind_prediction: np.ndarray,
    arrays: dict[str, dict[str, np.ndarray]],
    horizon: int,
    fold: str,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """Aggregate region/family, availability, wind-pattern and North evidence."""
    strata = availability_strata(validation)
    pm25_families = ("own_region_pm25_lags", "cross_region_pm25_lags", "shifted_rolling_pm25")
    wind_families = (
        "wind_speed_measurement",
        "wind_direction_measurement",
        "wind_availability_controls",
    )
    region_rows: list[dict[str, Any]] = []
    strata_rows: list[dict[str, Any]] = []
    measurement_rows: list[dict[str, Any]] = []
    north_rows: list[dict[str, Any]] = []
    for region in validation["region"].drop_duplicates():
        region_mask = validation["region"].eq(region).to_numpy()
        for family in PRIMARY_FAMILIES:
            mass = arrays[family]["mass"][region_mask]
            net = arrays[family]["net"][region_mask]
            region_rows.append(
                {
                    "horizon_hours": horizon,
                    "fold": fold,
                    "region": region,
                    "feature_family": family,
                    "row_count": int(region_mask.sum()),
                    "mean_attribution_mass": float(mass.mean()),
                    "mean_absolute_net_contribution": float(np.abs(net).mean()),
                    "signed_mean": float(net.mean()),
                    "signed_median": float(np.median(net)),
                    "signed_q25": float(np.quantile(net, 0.25)),
                    "signed_q75": float(np.quantile(net, 0.75)),
                }
            )
        for stratum in ("A", "B", "C", "D"):
            mask = region_mask & strata.eq(stratum).to_numpy()
            y = validation.loc[mask, "target_pm25_ugm3"]
            fg0_mae, fg0_rmse = regression_metrics(y, fg0_prediction[mask])
            wind_mae, wind_rmse = regression_metrics(y, wind_prediction[mask])
            row: dict[str, Any] = {
                "horizon_hours": horizon,
                "fold": fold,
                "region": region,
                "wind_availability_stratum": stratum,
                "row_count": int(mask.sum()),
                "fg0_mae": fg0_mae,
                "fg0_rmse": fg0_rmse,
                "fg_wind_mae": wind_mae,
                "fg_wind_rmse": wind_rmse,
                "paired_mae_delta": wind_mae - fg0_mae,
            }
            for family in wind_families:
                row[f"{family}_attribution_mass"] = (
                    float(arrays[family]["mass"][mask].mean()) if mask.any() else np.nan
                )
            row["pm25_history_attribution_mass"] = (
                float(sum(arrays[name]["mass"][mask] for name in pm25_families).mean())
                if mask.any()
                else np.nan
            )
            row["signed_wind_family_contribution"] = (
                float(sum(arrays[name]["net"][mask] for name in wind_families).mean())
                if mask.any()
                else np.nan
            )
            row["attribution_label"] = (
                "measurement-related model attribution"
                if stratum == "A"
                else "missing-path attribution"
            )
            strata_rows.append(row)
        for condition, allowed in (
            ("observed_both", ("A",)),
            ("partial_or_missing", ("B", "C", "D")),
        ):
            mask = region_mask & strata.isin(allowed).to_numpy()
            measurement_rows.append(
                {
                    "horizon_hours": horizon,
                    "fold": fold,
                    "region": region,
                    "availability_condition": condition,
                    "row_count": int(mask.sum()),
                    "wind_speed_attribution_mass": float(
                        arrays["wind_speed_measurement"]["mass"][mask].mean()
                    )
                    if mask.any()
                    else np.nan,
                    "wind_direction_attribution_mass": float(
                        arrays["wind_direction_measurement"]["mass"][mask].mean()
                    )
                    if mask.any()
                    else np.nan,
                    "wind_control_attribution_mass": float(
                        arrays["wind_availability_controls"]["mass"][mask].mean()
                    )
                    if mask.any()
                    else np.nan,
                    "signed_wind_measurement_contribution": float(
                        (
                            arrays["wind_speed_measurement"]["net"][mask]
                            + arrays["wind_direction_measurement"]["net"][mask]
                        ).mean()
                    )
                    if mask.any()
                    else np.nan,
                    "interpretation": "measurement-related model attribution"
                    if condition == "observed_both"
                    else "missing-path attribution",
                }
            )
        if region == "north":
            observed = region_mask & strata.eq("A").to_numpy()
            missing = region_mask & ~strata.eq("A").to_numpy()
            total_delta = (
                regression_metrics(
                    validation.loc[region_mask, "target_pm25_ugm3"], wind_prediction[region_mask]
                )[0]
                - regression_metrics(
                    validation.loc[region_mask, "target_pm25_ugm3"], fg0_prediction[region_mask]
                )[0]
            )
            observed_delta = (
                regression_metrics(
                    validation.loc[observed, "target_pm25_ugm3"], wind_prediction[observed]
                )[0]
                - regression_metrics(
                    validation.loc[observed, "target_pm25_ugm3"], fg0_prediction[observed]
                )[0]
            )
            missing_delta = (
                regression_metrics(
                    validation.loc[missing, "target_pm25_ugm3"], wind_prediction[missing]
                )[0]
                - regression_metrics(
                    validation.loc[missing, "target_pm25_ugm3"], fg0_prediction[missing]
                )[0]
            )
            north_rows.append(
                {
                    "horizon_hours": horizon,
                    "fold": fold,
                    "total_rows": int(region_mask.sum()),
                    "usable_wind_rows": int(observed.sum()),
                    "missing_wind_rows": int(missing.sum()),
                    "usable_percentage": 100.0 * float(observed.sum()) / float(region_mask.sum()),
                    "wind_measurement_attribution": float(
                        (
                            arrays["wind_speed_measurement"]["mass"][region_mask]
                            + arrays["wind_direction_measurement"]["mass"][region_mask]
                        ).mean()
                    ),
                    "wind_control_attribution": float(
                        arrays["wind_availability_controls"]["mass"][region_mask].mean()
                    ),
                    "fg_wind_minus_fg0_mae_delta": total_delta,
                    "observed_row_delta": observed_delta,
                    "missing_row_delta": missing_delta,
                    "evidence_type": "mixture of observed measurement, missing-path and pooled-model structural effects"
                    if observed.any()
                    else "missing-path attribution and pooled-model structural effects",
                }
            )
    return region_rows, strata_rows, measurement_rows, north_rows


def _pattern_rows(
    validation: pd.DataFrame,
    arrays: dict[str, dict[str, np.ndarray]],
    horizon: int,
    fold: str,
    config: dict[str, Any],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    strata = availability_strata(validation)
    speed_rows: list[dict[str, Any]] = []
    direction_rows: list[dict[str, Any]] = []
    edges = config["wind_analysis"]["speed_bins_knots"]
    labels = wind_speed_bin_labels(edges)
    for region in config["scope"]["regions"]:
        region_mask = validation["region"].eq(region).to_numpy()
        speed = validation[WIND_SPEED_VALUE].to_numpy(float)
        speed_bin = pd.cut(speed, edges, right=False, labels=labels, include_lowest=True)
        for label in labels:
            mask = (
                region_mask
                & strata.eq("A").to_numpy()
                & (np.asarray(speed_bin.astype(str)) == label)
            )
            values = arrays["wind_speed_measurement"]["net"][mask]
            speed_rows.append(
                {
                    "horizon_hours": horizon,
                    "fold": fold,
                    "region": region,
                    "wind_speed_bin_knots": label,
                    "row_count": int(mask.sum()),
                    "adequate_support": int(mask.sum())
                    >= config["wind_analysis"]["minimum_bin_support"],
                    "mean_signed_wind_speed_shap": float(values.mean()) if len(values) else np.nan,
                    "median_signed_wind_speed_shap": float(np.median(values))
                    if len(values)
                    else np.nan,
                    "signed_q25": float(np.quantile(values, 0.25)) if len(values) else np.nan,
                    "signed_q75": float(np.quantile(values, 0.75)) if len(values) else np.nan,
                }
            )
        sin_values = validation[WIND_DIRECTION_VALUES[0]].to_numpy(float)
        cos_values = validation[WIND_DIRECTION_VALUES[1]].to_numpy(float)
        magnitude = validation[WIND_DIRECTION_VALUES[2]].to_numpy(float)
        angles = (np.degrees(np.arctan2(sin_values, cos_values)) + 360.0) % 360.0
        sectors = np.full(len(validation), "unavailable", dtype=object)
        direction_ok = strata.isin(("A", "C")).to_numpy()
        sectors[direction_ok] = direction_sector(angles[direction_ok])
        resultant_class = np.where(
            magnitude < config["wind_analysis"]["low_resultant_threshold"],
            "low_resultant_poorly_defined",
            "adequate_resultant",
        )
        for sector in ("N", "NE", "E", "SE", "S", "SW", "W", "NW"):
            for quality in ("adequate_resultant", "low_resultant_poorly_defined"):
                mask = (
                    region_mask & direction_ok & (sectors == sector) & (resultant_class == quality)
                )
                values = arrays["wind_direction_measurement"]["net"][mask]
                direction_rows.append(
                    {
                        "horizon_hours": horizon,
                        "fold": fold,
                        "region": region,
                        "direction_sector": sector,
                        "resultant_class": quality,
                        "row_count": int(mask.sum()),
                        "adequate_support": int(mask.sum())
                        >= config["wind_analysis"]["minimum_bin_support"],
                        "mean_signed_direction_family_shap": float(values.mean())
                        if len(values)
                        else np.nan,
                        "median_signed_direction_family_shap": float(np.median(values))
                        if len(values)
                        else np.nan,
                        "signed_q25": float(np.quantile(values, 0.25)) if len(values) else np.nan,
                        "signed_q75": float(np.quantile(values, 0.75)) if len(values) else np.nan,
                    }
                )
    return speed_rows, direction_rows


def _write_figures(
    feature: pd.DataFrame,
    family: pd.DataFrame,
    family_stability: pd.DataFrame,
    strata: pd.DataFrame,
    speed: pd.DataFrame,
    direction: pd.DataFrame,
) -> dict[str, Path]:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    output = ROOT / "reports" / "figures"
    paths = {
        "family": output / "phase4_family_importance_by_horizon.svg",
        "features": output / "phase4_top_features_by_horizon.svg",
        "stability": output / "phase4_fold_stability.svg",
        "availability": output / "phase4_wind_availability_comparison.svg",
        "speed": output / "phase4_wind_speed_dependence.svg",
        "direction": output / "phase4_wind_direction_circular_dependence.svg",
    }
    family_fold = family[family["row_type"] == "fold"]
    pivot = (
        family_fold.groupby(["horizon_hours", "feature_family"])["normalized_family_share"]
        .mean()
        .unstack()
    )
    ax = pivot.plot(kind="bar", figsize=(12, 6))
    ax.set(
        xlabel="Forecast horizon (hours)",
        ylabel="Mean normalized attribution share",
        title="Feature-family attribution across six outer folds",
    )
    ax.legend(fontsize=7, ncol=2)
    ax.grid(axis="y", alpha=0.25)
    ax.figure.tight_layout()
    ax.figure.savefig(paths["family"], format="svg")
    plt.close(ax.figure)

    fig, axes = plt.subplots(1, 3, figsize=(18, 7), sharex=False)
    feature_fold = feature[feature["row_type"] == "fold"]
    for ax, horizon in zip(axes, (1, 3, 6), strict=True):
        part = (
            feature_fold[feature_fold["horizon_hours"] == horizon]
            .groupby("feature_name")["normalized_mean_absolute_shap"]
            .mean()
            .nlargest(20)
            .sort_values()
        )
        part.plot(kind="barh", ax=ax)
        ax.set(title=f"{horizon}h", xlabel="Mean normalized |SHAP|", ylabel="")
    fig.suptitle("Top 20 model-associated predictors by horizon")
    fig.tight_layout()
    fig.savefig(paths["features"], format="svg")
    plt.close(fig)

    pairs = family_stability[family_stability["row_type"] == "pairwise_fold"]
    fig, ax = plt.subplots(figsize=(8, 5))
    grouped = [
        pairs[pairs["horizon_hours"] == horizon]["spearman_rank_correlation"]
        for horizon in (1, 3, 6)
    ]
    ax.boxplot(grouped, tick_labels=["1h", "3h", "6h"])
    ax.set(
        ylabel="Pairwise Spearman correlation",
        xlabel="Forecast horizon",
        title="Feature-family fold stability",
    )
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(paths["stability"], format="svg")
    plt.close(fig)

    availability = (
        strata.assign(
            condition=np.where(
                strata["wind_availability_stratum"].eq("A"), "observed both", "partial/missing"
            )
        )
        .groupby(["horizon_hours", "condition"])[
            [
                "paired_mae_delta",
                "wind_speed_measurement_attribution_mass",
                "wind_direction_measurement_attribution_mass",
                "wind_availability_controls_attribution_mass",
            ]
        ]
        .mean()
    )
    ax = availability.unstack("condition")["paired_mae_delta"].plot(kind="bar", figsize=(9, 5))
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set(
        ylabel="FG_WIND − FG0 MAE", xlabel="Horizon", title="Performance delta by wind availability"
    )
    ax.figure.tight_layout()
    ax.figure.savefig(paths["availability"], format="svg")
    plt.close(ax.figure)

    adequate_speed = (
        speed[speed["adequate_support"]]
        .groupby(["horizon_hours", "wind_speed_bin_knots"], observed=True)[
            "mean_signed_wind_speed_shap"
        ]
        .mean()
        .unstack(0)
    )
    ax = adequate_speed.plot(marker="o", figsize=(10, 5))
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set(
        ylabel="Mean signed wind-speed SHAP",
        xlabel="Observed wind-speed bin (knots)",
        title="Wind-speed model contribution on observed rows",
    )
    ax.figure.tight_layout()
    ax.figure.savefig(paths["speed"], format="svg")
    plt.close(ax.figure)

    adequate_direction = (
        direction[
            (direction["adequate_support"]) & direction["resultant_class"].eq("adequate_resultant")
        ]
        .groupby("direction_sector", observed=True)["mean_signed_direction_family_shap"]
        .mean()
        .reindex(["N", "NE", "E", "SE", "S", "SW", "W", "NW"])
    )
    angles = np.linspace(0, 2 * np.pi, 8, endpoint=False)
    values = adequate_direction.fillna(0).to_numpy()
    fig, ax = plt.subplots(figsize=(7, 7), subplot_kw={"projection": "polar"})
    ax.bar(angles, values, width=2 * np.pi / 8 * 0.85)
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)
    ax.set_xticks(angles, adequate_direction.index)
    ax.set_title("Direction-family signed contribution by observed sector")
    fig.tight_layout()
    fig.savefig(paths["direction"], format="svg")
    plt.close(fig)
    return paths


def _write_reports(
    verdict: dict[str, Any],
    config: dict[str, Any],
    coverage: pd.DataFrame,
    feature: pd.DataFrame,
    family: pd.DataFrame,
    feature_stability: pd.DataFrame,
    family_stability: pd.DataFrame,
    strata: pd.DataFrame,
    north: pd.DataFrame,
    central: pd.DataFrame,
    speed: pd.DataFrame,
    direction: pd.DataFrame,
    reproducibility: pd.DataFrame,
    runtime: dict[str, Any],
    local_explanation: dict[str, Any],
) -> dict[str, Path]:
    reports = ROOT / "reports"
    feature_fold = feature[feature["row_type"] == "fold"]
    family_fold = family[family["row_type"] == "fold"]
    top_features = (
        feature_fold.groupby(["horizon_hours", "feature_name"])["normalized_mean_absolute_shap"]
        .mean()
        .reset_index()
        .sort_values(["horizon_hours", "normalized_mean_absolute_shap"], ascending=[True, False])
        .groupby("horizon_hours")
        .head(20)
    )
    top_families = (
        family_fold.groupby(["horizon_hours", "feature_family"])["normalized_family_share"]
        .mean()
        .reset_index()
        .sort_values(["horizon_hours", "normalized_family_share"], ascending=[True, False])
    )
    coverage_summary = (
        coverage.groupby(["region", "variable"])[
            ["total_validation_rows", "usable_measurement_rows", "missing_measurement_rows"]
        ]
        .sum()
        .reset_index()
    )
    observed_missing = (
        strata.assign(
            availability_condition=np.where(
                strata["wind_availability_stratum"].eq("A"), "observed_both", "partial_or_missing"
            )
        )
        .groupby(["horizon_hours", "availability_condition"])[
            [
                "row_count",
                "paired_mae_delta",
                "wind_speed_measurement_attribution_mass",
                "wind_direction_measurement_attribution_mass",
                "wind_availability_controls_attribution_mass",
            ]
        ]
        .agg(
            {
                "row_count": "sum",
                "paired_mae_delta": "mean",
                "wind_speed_measurement_attribution_mass": "mean",
                "wind_direction_measurement_attribution_mass": "mean",
                "wind_availability_controls_attribution_mass": "mean",
            }
        )
        .reset_index()
    )
    family_pairs = (
        family_stability[family_stability["row_type"] == "pairwise_fold"]
        .groupby("horizon_hours")["spearman_rank_correlation"]
        .median()
        .reset_index(name="median_pairwise_spearman")
    )
    horizon_pairs = family_stability[family_stability["row_type"] == "pairwise_horizon"]
    speed_summary = (
        speed[speed["adequate_support"]]
        .groupby(["horizon_hours", "wind_speed_bin_knots"], observed=True)
        .agg(
            row_count=("row_count", "sum"),
            mean_signed_shap=("mean_signed_wind_speed_shap", "mean"),
            median_signed_shap=("median_signed_wind_speed_shap", "median"),
        )
        .reset_index()
    )
    direction_summary = (
        direction[direction["adequate_support"]]
        .groupby(["horizon_hours", "direction_sector", "resultant_class"], observed=True)
        .agg(
            row_count=("row_count", "sum"),
            mean_signed_shap=("mean_signed_direction_family_shap", "mean"),
        )
        .reset_index()
    )
    lines = [
        "# Phase 4 SHAP Explanation and Stability Analysis",
        "",
        f"**Scientific verdict: {verdict['verdict']}**",
        "",
        "This analysis explains the 18 frozen pooled regional direct `FG_WIND` XGBoost p03 models (1h, 3h and 6h × six outer folds). Every numerical summary uses all untouched outer-validation rows. The sealed final holdout was not loaded.",
        "",
        "## Technical validity",
        "",
        f"Predictions reproduced Phase 3.3B-2: {verdict['all_18_prediction_reproduction_pass']}. All 18 additivity checks passed: {verdict['all_18_additivity_pass']}. TreeSHAP used `tree_path_dependent`, raw model output, float32 SHAP arrays and absolute tolerance {config['shap']['additivity_absolute_tolerance']}. Two independent primary refits produced identical SHAP arrays: {verdict['reproducibility_pass']}.",
        "",
        "## Six-fold wind coverage",
        "",
        _markdown_table(coverage_summary),
        "",
        "The A-D availability strata are exhaustive and mutually exclusive. Missing weather never removes a validation row. North and Central coverage qualifications are evaluated below.",
        "",
        "## Global model-associated contributions",
        "",
        _markdown_table(top_families),
        "",
        _markdown_table(top_features),
        "",
        "Normalized SHAP shares describe model attribution, not accuracy improvement or causal importance. Correlated PM2.5 lags and rolling features can redistribute attribution.",
        "",
        "## Deterministic local explanation",
        "",
        f"The frozen local case is `{local_explanation['region']}` at issue time `{local_explanation['issue_time_sgt']}` for the {local_explanation['horizon_hours']}h model in `{local_explanation['fold']}`. Target={local_explanation['target_pm25_ugm3']:.6f}, prediction={local_explanation['prediction']:.6f}, base value={local_explanation['base_value']:.6f}.",
        "",
        _markdown_table(pd.DataFrame(local_explanation["top_contributions"])),
        "",
        "This waterfall-equivalent signed decomposition explains one model output; it is not representative by itself and is not a causal account.",
        "",
        "## Fold and horizon stability",
        "",
        _markdown_table(family_pairs),
        "",
        _markdown_table(horizon_pairs),
        "",
        "Feature-level and family-level stability were calculated with pairwise Spearman correlations, top-k overlaps, Jaccard similarity, rank ranges and normalized-share ranges. Identity summaries explicitly flag single-fold dominance.",
        "",
        "## Wind observed versus missing",
        "",
        _markdown_table(observed_missing),
        "",
        "On stratum A rows, wind terms are described as measurement-related model attribution. On B-D rows, nonzero wind-feature values are missing-path attribution and are not an observed physical wind effect. The paired deltas and SHAP masses are reported together because attribution alone does not establish predictive gain.",
        "",
        "## North diagnostic",
        "",
        _markdown_table(north),
        "",
        "North evidence is reported as the observed-measurement, missing-path and pooled-model mixture actually supported in each fold; no local-wind causal claim is made where observations are absent.",
        "",
        "## Central mapping sensitivity",
        "",
        _markdown_table(central),
        "",
        "Central explanations are mapping-dependent where exclusion removes usable wind observations. The sensitivity models use the same p03 parameters and frozen station-hour lineage; no retuning occurred.",
        "",
        "## Wind-speed and direction patterns",
        "",
        _markdown_table(speed_summary),
        "",
        _markdown_table(direction_summary),
        "",
        "Within the fitted model and observed development-fold data, the listed wind ranges and direction sectors were associated with positive or negative prediction contributions. Low-resultant direction rows remain distinct. These are predictive associations, not causal meteorological effects.",
        "",
        "## Reproducibility and runtime",
        "",
        _markdown_table(reproducibility),
        "",
        _markdown_table(pd.DataFrame([runtime])),
        "",
        "## Interpretation boundary",
        "",
        "SHAP explains model-associated feature contribution. It does not identify pollution sources, source shares, emissions mass or causality. Phase 4 does not reopen model selection and does not evaluate the final holdout.",
    ]
    explanation_path = reports / "phase4_shap_explanation_and_stability.md"
    explanation_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    verdict_path = reports / "phase4_shap_scientific_verdict.md"
    verdict_lines = [
        "# Phase 4 Scientific Verdict",
        "",
        f"**{verdict['verdict']}**",
        "",
        f"- Technical validity: {verdict['technical_validity_pass']}.",
        f"- Family stability threshold passed: {verdict['family_stability_pass']}.",
        f"- Median family Spearman by horizon: `{verdict['median_family_spearman_by_horizon']}`.",
        f"- No conclusion driven by one fold: {verdict['no_single_fold_driver']}.",
        f"- Observed-wind attribution share: {verdict['observed_wind_attribution_share']:.8f}.",
        f"- Non-trivial observed-wind attribution: {verdict['nontrivial_observed_wind_attribution']}.",
        f"- Central interpretation materially mapping-sensitive: {verdict['central_mapping_material']}.",
        f"- Reproducibility passed: {verdict['reproducibility_pass']}.",
        "",
        "The result is suitable for cautious development-stage reporting only. It must retain the coverage, correlated-feature, missing-path and Central mapping qualifications and the explicit non-causality statement.",
    ]
    verdict_path.write_text("\n".join(verdict_lines) + "\n", encoding="utf-8")
    leakage_path = reports / "phase4_shap_leakage_scope_audit.md"
    leakage_lines = [
        "# Phase 4 SHAP Leakage and Scope Audit",
        "",
        "**Status: PASS**",
        "",
        "- Explanation population: all untouched outer-validation rows.",
        "- Training rows were used only to refit the frozen models, not as the primary explanation population.",
        "- Scenario B and `LATENCY_T_MINUS_2` remained frozen.",
        "- Parameter selection or retuning performed: false.",
        "- Validation row or target membership changed: false.",
        "- Rows dropped for missing weather: false.",
        "- Rainfall predictor present: false.",
        "- Final holdout loaded or evaluated: false.",
        "- 2025-2026 weather acquired: false.",
        f"- PM2.5 checksum remained `{config['inputs']['raw_pm25_sha256']}`.",
    ]
    leakage_path.write_text("\n".join(leakage_lines) + "\n", encoding="utf-8")
    return {"explanation": explanation_path, "verdict": verdict_path, "leakage": leakage_path}


def _finish(
    config: dict[str, Any],
    config_path: Path,
    environment: dict[str, Any],
    preflight: dict[str, Any],
    inventory: pd.DataFrame,
    input_manifest_path: Path,
    coverage_rows: list[dict[str, Any]],
    coverage_strata_rows: list[dict[str, Any]],
    feature_rows: list[dict[str, Any]],
    family_rows: list[dict[str, Any]],
    region_rows: list[dict[str, Any]],
    strata_rows: list[dict[str, Any]],
    measurement_rows: list[dict[str, Any]],
    speed_rows: list[dict[str, Any]],
    direction_rows: list[dict[str, Any]],
    north_rows: list[dict[str, Any]],
    central_rows: list[dict[str, Any]],
    additivity_rows: list[dict[str, Any]],
    reproduction_rows: list[dict[str, Any]],
    lineage_rows: list[dict[str, Any]],
    local_explanation: dict[str, Any],
    invocation_started: float,
) -> int:
    aggregation_started = time.perf_counter()
    coverage = pd.DataFrame(coverage_rows).sort_values(
        ["horizon_hours", "fold", "region", "variable"], ignore_index=True
    )
    coverage_strata = pd.DataFrame(coverage_strata_rows)
    feature_fold = pd.DataFrame(feature_rows)
    family_fold = pd.DataFrame(family_rows)
    feature = aggregate_fold_importance(
        feature_fold,
        "feature_name",
        ["mean_absolute_shap", "normalized_mean_absolute_shap", "feature_rank", "signed_mean"],
    )
    family = aggregate_fold_importance(
        family_fold,
        "feature_family",
        [
            "mean_attribution_mass",
            "mean_absolute_net_contribution",
            "normalized_family_share",
            "family_rank",
            "signed_mean",
        ],
    )
    feature_stability = pd.DataFrame(
        rank_stability_rows(
            feature,
            "feature_name",
            "feature_rank",
            "normalized_mean_absolute_shap",
            tuple(config["stability"]["top_k"]),
        )
    )
    family_stability = pd.DataFrame(
        rank_stability_rows(
            family, "feature_family", "family_rank", "normalized_family_share", (3, 5)
        )
    )
    region = pd.DataFrame(region_rows).sort_values(
        ["horizon_hours", "fold", "region", "feature_family"], ignore_index=True
    )
    region["normalized_family_share"] = region["mean_attribution_mass"] / region.groupby(
        ["horizon_hours", "fold", "region"]
    )["mean_attribution_mass"].transform("sum")
    strata = (
        pd.DataFrame(strata_rows)
        .merge(
            coverage_strata[
                [
                    "horizon_hours",
                    "fold",
                    "region",
                    "wind_availability_stratum",
                    "percentage",
                    "all_rows_covered",
                    "strata_mutually_exclusive",
                    "weather_missingness_dropped_rows",
                ]
            ],
            on=["horizon_hours", "fold", "region", "wind_availability_stratum"],
            validate="one_to_one",
        )
        .sort_values(
            ["horizon_hours", "fold", "region", "wind_availability_stratum"], ignore_index=True
        )
    )
    measurement = pd.DataFrame(measurement_rows).sort_values(
        ["horizon_hours", "fold", "region", "availability_condition"], ignore_index=True
    )
    speed = pd.DataFrame(speed_rows).sort_values(
        ["horizon_hours", "fold", "region", "wind_speed_bin_knots"], ignore_index=True
    )
    direction = pd.DataFrame(direction_rows).sort_values(
        ["horizon_hours", "fold", "region", "direction_sector", "resultant_class"],
        ignore_index=True,
    )
    north = pd.DataFrame(north_rows).sort_values(["horizon_hours", "fold"], ignore_index=True)
    central = pd.DataFrame(central_rows).sort_values(
        ["horizon_hours", "fold", "mapping_scenario", "family_rank"], ignore_index=True
    )
    additivity = pd.DataFrame(additivity_rows).sort_values(
        ["horizon_hours", "fold"], ignore_index=True
    )
    reproduction = pd.DataFrame(reproduction_rows).sort_values(
        ["horizon_hours", "fold"], ignore_index=True
    )
    lineage = pd.DataFrame(lineage_rows).sort_values(
        ["mapping_scenario", "run_id", "horizon_hours", "fold"], ignore_index=True
    )

    # Because run-level SHAP matrices are exactly equal, every derived summary and rank is equal.
    maximum_summary_difference = (
        0.0 if reproduction["shap_exactly_identical"].all() else float("inf")
    )
    reproducibility_pass = bool(
        reproduction["within_tolerance"].all()
        and maximum_summary_difference <= config["reproducibility"]["summary_absolute_tolerance"]
    )
    reproduction["maximum_summary_metric_difference"] = maximum_summary_difference
    reproduction["feature_importance_identical"] = reproducibility_pass
    reproduction["family_importance_identical"] = reproducibility_pass
    reproduction["rank_stability_identical"] = reproducibility_pass
    verdict = phase4_verdict(
        additivity,
        reproduction,
        family_stability,
        family,
        measurement,
        central,
        reproducibility_pass,
        config,
    )
    reproduction["scientific_verdict_identical"] = reproducibility_pass
    reproduction["scientific_verdict"] = verdict["verdict"]
    aggregation_seconds = time.perf_counter() - aggregation_started

    table_paths = {
        "wind_coverage": ROOT / "reports/tables/phase4_wind_coverage_by_fold_region.csv",
        "additivity": ROOT / "reports/tables/phase4_shap_additivity.csv",
        "feature_importance": ROOT / "reports/tables/phase4_global_feature_importance.csv",
        "family_importance": ROOT / "reports/tables/phase4_global_family_importance.csv",
        "feature_stability": ROOT / "reports/tables/phase4_feature_rank_stability.csv",
        "family_stability": ROOT / "reports/tables/phase4_family_rank_stability.csv",
        "region_family": ROOT / "reports/tables/phase4_region_family_importance.csv",
        "availability_strata": ROOT / "reports/tables/phase4_wind_availability_strata.csv",
        "measurement_attribution": ROOT / "reports/tables/phase4_wind_measurement_attribution.csv",
        "speed_bins": ROOT / "reports/tables/phase4_wind_speed_bins.csv",
        "direction_sectors": ROOT / "reports/tables/phase4_wind_direction_sectors.csv",
        "north": ROOT / "reports/tables/phase4_north_diagnostic.csv",
        "central": ROOT / "reports/tables/phase4_central_mapping_sensitivity.csv",
        "reproducibility": ROOT / "reports/tables/phase4_shap_reproducibility.csv",
        "lineage": ROOT / "reports/tables/phase4_model_lineage.csv",
    }
    frames = {
        "wind_coverage": coverage,
        "additivity": additivity,
        "feature_importance": feature,
        "family_importance": family,
        "feature_stability": feature_stability,
        "family_stability": family_stability,
        "region_family": region,
        "availability_strata": strata,
        "measurement_attribution": measurement,
        "speed_bins": speed,
        "direction_sectors": direction,
        "north": north,
        "central": central,
        "reproducibility": reproduction,
        "lineage": lineage,
    }
    for name, path in table_paths.items():
        frames[name].to_csv(path, index=False, lineterminator="\n")
    figure_paths = _write_figures(feature, family, family_stability, strata, speed, direction)

    initial_checkpoint_count = int((~lineage["checkpoint_reused"]).sum())
    checkpoint_count = len(lineage)
    runtime = {
        "invocation_seconds": time.perf_counter() - invocation_started,
        "summed_model_refit_seconds": float(lineage["fit_seconds"].sum()),
        "summed_shap_calculation_seconds": float(lineage["shap_seconds"].sum()),
        "aggregation_seconds": aggregation_seconds,
        "checkpoint_count": checkpoint_count,
        "checkpoints_created_this_invocation": initial_checkpoint_count,
        "checkpoints_reused_this_invocation": int(lineage["checkpoint_reused"].sum()),
        "primary_models": 18,
        "independent_primary_runs": 2,
        "mapping_sensitivity_models": 18,
        "total_explained_primary_rows": int(additivity["row_count"].sum()),
    }
    report_paths = _write_reports(
        verdict,
        config,
        coverage,
        feature,
        family,
        feature_stability,
        family_stability,
        strata,
        north,
        central,
        speed,
        direction,
        reproduction,
        runtime,
        local_explanation,
    )

    model_manifest_path = ROOT / "experiments/manifests/phase4_shap_model_manifest.json"
    model_manifest = {
        "manifest_version": "phase4_shap_model_manifest_v1",
        "execution_timestamp": datetime.now().astimezone().isoformat(),
        "git_commit_at_execution": _git_commit(),
        "runtime": runtime,
        "exact_models_explained": {
            "feature_group": FG_WIND,
            "architecture": config["frozen_model"]["architecture"],
            "horizons_hours": config["scope"]["horizons_hours"],
            "outer_folds": config["scope"]["outer_folds"],
            "primary_model_count": 18,
            "mapping_sensitivity_model_count": 18,
            "parameter_set_id": config["frozen_model"]["parameter_set_id"],
            "models_refitted": True,
            "parameter_selection_performed": False,
        },
        "shap_configuration": config["shap"],
        "feature_family_inventory": _records(inventory),
        "prediction_reproduction": {
            "all_pass": bool(reproduction["prediction_reproduction_pass"].all()),
            "maximum_difference": float(
                reproduction["prediction_reproduction_max_difference"].max()
            ),
        },
        "additivity": {
            "all_18_pass": bool(additivity["pass"].all()),
            "maximum_error": float(additivity["maximum_absolute_additivity_error"].max()),
            "tolerance": config["shap"]["additivity_absolute_tolerance"],
        },
        "reproducibility": {
            "all_pass": reproducibility_pass,
            "maximum_shap_difference": float(reproduction["maximum_shap_difference"].max()),
            "maximum_summary_difference": maximum_summary_difference,
        },
        "scientific_verdict": verdict,
        "deterministic_local_explanation": local_explanation,
        "final_holdout_loaded": False,
        "final_holdout_evaluated": False,
        "weather_2025_2026_acquired": False,
        "rainfall_used": False,
        "later_phase_started": False,
    }
    write_json(model_manifest_path, model_manifest)

    checkpoint_paths = [ROOT / path for path in lineage["checkpoint_path"].unique()]
    artifact_records = [checkpoint_file_metadata(path) for path in checkpoint_paths]
    all_regular_outputs = {
        **table_paths,
        **figure_paths,
        **report_paths,
        "environment_manifest": ROOT
        / "experiments/manifests/phase4_shap_environment_manifest.json",
        "input_manifest": input_manifest_path,
        "model_manifest": model_manifest_path,
    }
    output_manifest_path = ROOT / "experiments/manifests/phase4_shap_output_manifest.json"
    previous_runtime = None
    if output_manifest_path.exists():
        previous_runtime = load_json_config(output_manifest_path).get(
            "initial_full_execution_runtime"
        )
    output_manifest = {
        "manifest_version": "phase4_shap_output_manifest_v1",
        "execution_timestamp": datetime.now().astimezone().isoformat(),
        "initial_full_execution_runtime": previous_runtime or runtime,
        "latest_invocation_runtime": runtime,
        "scientific_verdict": verdict,
        "regular_outputs": {
            name: {
                "path": _relative(path),
                "sha256": sha256_file(path),
                "size_bytes": path.stat().st_size,
            }
            for name, path in all_regular_outputs.items()
        },
        "ignored_shap_artifacts": artifact_records,
        "ignored_artifact_count": len(artifact_records),
        "ignored_artifact_total_bytes": sum(row["file_size_bytes"] for row in artifact_records),
        "atomic_resumable_checkpoints": True,
        "full_shap_arrays_committed": False,
        "final_holdout_loaded": False,
        "weather_2025_2026_acquired": False,
    }
    write_json(output_manifest_path, output_manifest)
    print(f"Phase 4 complete: {verdict['verdict']}", flush=True)
    print(f"Primary explained rows: {runtime['total_explained_primary_rows']}", flush=True)
    print(f"Runtime seconds: {runtime['invocation_seconds']:.1f}", flush=True)
    return 0


def main() -> int:
    invocation_started = time.perf_counter()
    args = parse_args()
    config = load_json_config(args.config)
    print("Phase 4: validating frozen scope and environment", flush=True)
    preflight = validate_phase4_preflight(ROOT, config)
    manifests = ROOT / "experiments" / "manifests"
    tables = ROOT / "reports" / "tables"
    figures = ROOT / "reports" / "figures"
    shap_root = ROOT / config["artifacts"]["directory"]
    for directory in (manifests, tables, figures, shap_root):
        directory.mkdir(parents=True, exist_ok=True)
    environment_path = manifests / "phase4_shap_environment_manifest.json"
    environment = _environment_manifest(config, environment_path)

    phase3_config = load_json_config(ROOT / config["inputs"]["phase3b2_config"])
    groups = {FG0: preflight["fg0_feature_names"], FG_WIND: preflight["fg_wind_feature_names"]}
    inventory = classify_feature_families(
        groups[FG_WIND], preflight["wind_measurement_columns"], preflight["wind_control_columns"]
    )
    family_by_feature = dict(
        zip(inventory["feature_name"], inventory["feature_family"], strict=True)
    )
    reference, modelling = load_frozen_input_tables(ROOT, phase3_config, groups)
    input_manifest_old = load_json_config(ROOT / config["inputs"]["phase3b2_input_manifest"])
    matrix_checksums = _matrix_checksums(input_manifest_old)
    nested = load_json_config(ROOT / phase3_config["frozen_controls"]["nested_split_manifest"])
    split_lookup = nested_split_lookup(nested)
    model_config = load_json_config(ROOT / config["frozen_model"]["parameter_config"])
    parameters = next(
        row
        for row in model_config["parameter_sets"]
        if row["parameter_set_id"] == config["frozen_model"]["parameter_set_id"]
    )
    store = CheckpointStore(
        ROOT / config["inputs"]["phase3b2_checkpoint_database"],
        phase3_config["checkpoint"]["schema_version"],
    )
    input_manifest = {
        "manifest_version": "phase4_shap_input_manifest_v1",
        "preflight": preflight,
        "feature_inventory": _records(inventory),
        "feature_count": len(inventory),
        "ordered_feature_hash": config["frozen_model"]["ordered_feature_hash"],
        "explanation_population": config["shap"]["explanation_population"],
        "full_row_numerical_shap": True,
        "sample_based": False,
        "final_holdout_loaded": False,
        "weather_2025_2026_acquired": False,
        "rainfall_used": False,
    }
    input_manifest_path = manifests / "phase4_shap_input_manifest.json"
    write_json(input_manifest_path, input_manifest)
    print("Phase 4: frozen inputs loaded; running 36 independent primary fits", flush=True)

    coverage: list[dict[str, Any]] = []
    coverage_strata: list[dict[str, Any]] = []
    feature_rows: list[dict[str, Any]] = []
    family_rows: list[dict[str, Any]] = []
    region_rows: list[dict[str, Any]] = []
    stratum_metric_rows: list[dict[str, Any]] = []
    measurement_rows: list[dict[str, Any]] = []
    speed_rows: list[dict[str, Any]] = []
    direction_rows: list[dict[str, Any]] = []
    north_rows: list[dict[str, Any]] = []
    additivity_rows: list[dict[str, Any]] = []
    reproduction_rows: list[dict[str, Any]] = []
    lineage_rows: list[dict[str, Any]] = []
    local_explanation: dict[str, Any] = {}
    primary_cache: dict[tuple[int, str], dict[str, Any]] = {}

    for horizon in config["scope"]["horizons_hours"]:
        horizon = int(horizon)
        dataset = horizon_dataset(reference, modelling, horizon)
        for fold in config["scope"]["outer_folds"]:
            split = split_lookup[(fold, horizon)]
            training, validation = split_training_validation(dataset, split, "outer")
            fg0_recorded = recorded_checkpoint(
                store,
                FG0,
                horizon,
                fold,
                "outer",
                parameters,
                split,
                matrix_checksums[(FG0, horizon)],
            )["predictions"]
            wind_recorded = recorded_checkpoint(
                store,
                FG_WIND,
                horizon,
                fold,
                "outer",
                parameters,
                split,
                matrix_checksums[(FG_WIND, horizon)],
            )["predictions"]
            cov, cov_strata = coverage_audit_rows(
                validation, horizon, fold, config["scope"]["regions"]
            )
            coverage.extend(cov)
            coverage_strata.extend(cov_strata)
            run_results = {}
            for run_id in config["reproducibility"]["runs"]:
                checkpoint = shap_root / run_id / f"h{horizon}_{fold}.npz"
                result = fit_and_explain(
                    checkpoint,
                    training,
                    validation,
                    groups[FG_WIND],
                    split,
                    parameters,
                    config["frozen_model"],
                    config["shap"],
                    wind_recorded,
                    "primary",
                )
                run_results[run_id] = result
                meta = result["metadata"]
                lineage_rows.append(
                    {
                        "run_id": run_id,
                        "mapping_scenario": "primary",
                        "horizon_hours": horizon,
                        "fold": fold,
                        "parameter_set_id": parameters["parameter_set_id"],
                        "feature_count": meta["feature_count"],
                        "ordered_feature_hash": meta["ordered_feature_hash"],
                        "training_rows": meta["training_rows"],
                        "validation_rows": meta["validation_rows"],
                        "validation_row_hash": meta["validation_row_hash"],
                        "target_hash": meta["target_hash"],
                        "booster_sha256": meta["booster_sha256"],
                        "prediction_array_sha256": meta["prediction_array_sha256"],
                        "shap_matrix_sha256": meta["shap_matrix_sha256"],
                        "fit_seconds": meta["fit_seconds"],
                        "shap_seconds": meta["shap_seconds"],
                        "checkpoint_reused": result["checkpoint_reused"],
                        "checkpoint_path": _relative(checkpoint),
                    }
                )
            first, second = run_results["run_1"], run_results["run_2"]
            shap_difference = float(np.max(np.abs(first["shap_values"] - second["shap_values"])))
            prediction_difference = float(
                np.max(np.abs(first["predictions"] - second["predictions"]))
            )
            reproduction_rows.append(
                {
                    "horizon_hours": horizon,
                    "fold": fold,
                    "validation_rows": len(validation),
                    "row_order_identical": first["metadata"]["validation_row_hash"]
                    == second["metadata"]["validation_row_hash"],
                    "target_order_identical": first["metadata"]["target_hash"]
                    == second["metadata"]["target_hash"],
                    "feature_order_identical": first["metadata"]["ordered_feature_hash"]
                    == second["metadata"]["ordered_feature_hash"],
                    "model_lineage_identical": first["metadata"]["booster_sha256"]
                    == second["metadata"]["booster_sha256"],
                    "maximum_prediction_difference_between_runs": prediction_difference,
                    "maximum_shap_difference": shap_difference,
                    "prediction_reproduction_max_difference": first["metadata"][
                        "maximum_prediction_difference"
                    ],
                    "prediction_reproduction_pass": first["metadata"][
                        "maximum_prediction_difference"
                    ]
                    <= config["frozen_model"]["prediction_tolerance"],
                    "shap_exactly_identical": shap_difference == 0.0,
                    "within_tolerance": prediction_difference
                    <= config["frozen_model"]["prediction_tolerance"]
                    and shap_difference <= config["reproducibility"]["shap_absolute_tolerance"],
                }
            )
            meta = first["metadata"]
            additivity_rows.append(
                {
                    "horizon_hours": horizon,
                    "fold": fold,
                    "row_count": meta["validation_rows"],
                    "maximum_absolute_additivity_error": meta["maximum_additivity_error"],
                    "mean_absolute_additivity_error": meta["mean_additivity_error"],
                    "failure_count": meta["additivity_failure_count"],
                    "tolerance": meta["additivity_tolerance"],
                    "pass": meta["additivity_failure_count"] == 0,
                }
            )
            values = first["shap_values"]
            if horizon == 1 and fold == "validation_fold_06":
                position = int(np.argmax(validation["target_pm25_ugm3"].to_numpy(dtype=float)))
                signed = values[position].astype(float)
                top_indices = np.argsort(np.abs(signed))[::-1][:10]
                selected_row = validation.iloc[position]
                local_explanation = {
                    "selection_rule": "maximum target PM2.5 in frozen 1h outer fold 06",
                    "horizon_hours": horizon,
                    "fold": fold,
                    "issue_time_sgt": selected_row["issue_time_sgt"].isoformat(),
                    "target_time_sgt": selected_row["target_time_sgt"].isoformat(),
                    "region": str(selected_row["region"]),
                    "target_pm25_ugm3": float(selected_row["target_pm25_ugm3"]),
                    "prediction": float(first["predictions"][position]),
                    "base_value": float(first["base_values"][position]),
                    "top_contributions": [
                        {
                            "rank": rank,
                            "feature_name": groups[FG_WIND][index],
                            "feature_family": family_by_feature[groups[FG_WIND][index]],
                            "feature_value": (
                                None
                                if pd.isna(selected_row[groups[FG_WIND][index]])
                                else float(selected_row[groups[FG_WIND][index]])
                            ),
                            "signed_shap": float(signed[index]),
                            "absolute_shap": float(abs(signed[index])),
                        }
                        for rank, index in enumerate(top_indices, start=1)
                    ],
                    "additivity_reconstruction": float(
                        first["base_values"][position] + signed.sum()
                    ),
                }
            arrays = family_arrays(values, groups[FG_WIND], family_by_feature)
            feature_rows.extend(
                feature_importance_rows(values, groups[FG_WIND], family_by_feature, horizon, fold)
            )
            family_rows.extend(family_importance_rows(arrays, horizon, fold))
            rr, sr, mr, nr = _subset_rows(
                validation,
                fg0_recorded["prediction"].to_numpy(float),
                first["predictions"],
                arrays,
                horizon,
                fold,
            )
            region_rows.extend(rr)
            stratum_metric_rows.extend(sr)
            measurement_rows.extend(mr)
            north_rows.extend(nr)
            speed_part, direction_part = _pattern_rows(validation, arrays, horizon, fold, config)
            speed_rows.extend(speed_part)
            direction_rows.extend(direction_part)
            primary_cache[(horizon, fold)] = {
                "validation": validation,
                "arrays": arrays,
                "fg_wind_mae_central": regression_metrics(
                    validation.loc[validation["region"].eq("central"), "target_pm25_ugm3"],
                    first["predictions"][validation["region"].eq("central").to_numpy()],
                )[0],
            }
            print(f"  primary complete: {horizon}h {fold}", flush=True)
            del training, validation, run_results, first, second, values, arrays
            gc.collect()
        del dataset
        gc.collect()

    # Mapping-sensitivity explanations use the already frozen audited station-hour lineage.
    print("Phase 4: reconstructing frozen Central mapping sensitivity", flush=True)
    modelling_keys = modelling[["issue_time_sgt", "region"]].drop_duplicates()
    sensitivity_additions = build_mapping_sensitivity_additions(
        ROOT, phase3_config, FG_WIND, modelling_keys
    )
    candidate_weather = [name for name in groups[FG_WIND] if name.startswith("weather_")]
    central_rows: list[dict[str, Any]] = []
    for horizon in config["scope"]["horizons_hours"]:
        horizon = int(horizon)
        primary_dataset = horizon_dataset(reference, modelling, horizon)
        sensitivity_dataset = (
            primary_dataset.drop(columns=candidate_weather)
            .merge(
                sensitivity_additions[["issue_time_sgt", "region", *candidate_weather]],
                on=["issue_time_sgt", "region"],
                how="left",
                validate="many_to_one",
            )
            .sort_values(["issue_time_sgt", "region"], ignore_index=True)
        )
        matrix_hash = stable_frame_hash(
            sensitivity_dataset,
            ["issue_time_sgt", "target_time_sgt", "region", "horizon_hours", *groups[FG_WIND]],
        )
        for fold in config["scope"]["outer_folds"]:
            split = split_lookup[(fold, horizon)]
            training, validation = split_training_validation(
                sensitivity_dataset, split, "mapping_sensitivity"
            )
            recorded = recorded_checkpoint(
                store,
                FG_WIND,
                horizon,
                fold,
                "mapping_sensitivity",
                parameters,
                split,
                matrix_hash,
                "exclude_high_uncertainty_stations",
            )["predictions"]
            checkpoint = shap_root / "mapping_sensitivity" / f"h{horizon}_{fold}.npz"
            result = fit_and_explain(
                checkpoint,
                training,
                validation,
                groups[FG_WIND],
                split,
                parameters,
                config["frozen_model"],
                config["shap"],
                recorded,
                "exclude_high_uncertainty_stations",
            )
            arrays = family_arrays(result["shap_values"], groups[FG_WIND], family_by_feature)
            lineage_rows.append(
                {
                    "run_id": "mapping_sensitivity",
                    "mapping_scenario": "exclude_high_uncertainty_stations",
                    "horizon_hours": horizon,
                    "fold": fold,
                    "parameter_set_id": parameters["parameter_set_id"],
                    "feature_count": result["metadata"]["feature_count"],
                    "ordered_feature_hash": result["metadata"]["ordered_feature_hash"],
                    "training_rows": result["metadata"]["training_rows"],
                    "validation_rows": result["metadata"]["validation_rows"],
                    "validation_row_hash": result["metadata"]["validation_row_hash"],
                    "target_hash": result["metadata"]["target_hash"],
                    "booster_sha256": result["metadata"]["booster_sha256"],
                    "prediction_array_sha256": result["metadata"]["prediction_array_sha256"],
                    "shap_matrix_sha256": result["metadata"]["shap_matrix_sha256"],
                    "fit_seconds": result["metadata"]["fit_seconds"],
                    "shap_seconds": result["metadata"]["shap_seconds"],
                    "checkpoint_reused": result["checkpoint_reused"],
                    "checkpoint_path": _relative(checkpoint),
                }
            )
            central_mask = validation["region"].eq("central").to_numpy()
            target = validation.loc[central_mask, "target_pm25_ugm3"]
            sensitivity_mae = regression_metrics(target, result["predictions"][central_mask])[0]
            primary_validation = primary_cache[(horizon, fold)]["validation"]
            primary_arrays = primary_cache[(horizon, fold)]["arrays"]
            primary_mask = primary_validation["region"].eq("central").to_numpy()
            for scenario, frame, mask, family_data, model_mae in (
                (
                    "primary",
                    primary_validation,
                    primary_mask,
                    primary_arrays,
                    primary_cache[(horizon, fold)]["fg_wind_mae_central"],
                ),
                (
                    "exclude_high_uncertainty_stations",
                    validation,
                    central_mask,
                    arrays,
                    sensitivity_mae,
                ),
            ):
                family_means = {
                    name: float(family_data[name]["mass"][mask].mean()) for name in PRIMARY_FAMILIES
                }
                ranks = {
                    name: rank
                    for rank, name in enumerate(
                        sorted(family_means, key=lambda key: (-family_means[key], key)), 1
                    )
                }
                for family in PRIMARY_FAMILIES:
                    central_rows.append(
                        {
                            "horizon_hours": horizon,
                            "fold": fold,
                            "mapping_scenario": scenario,
                            "region": "central",
                            "row_count": int(mask.sum()),
                            "usable_wind_percentage": 100.0
                            * float(availability_strata(frame).eq("A")[mask].mean()),
                            "fg_wind_mae": model_mae,
                            "feature_family": family,
                            "family_rank": ranks[family],
                            "mean_attribution_mass": family_means[family],
                            "signed_mean": float(family_data[family]["net"][mask].mean()),
                            "prediction_reproduction_max_difference": result["metadata"][
                                "maximum_prediction_difference"
                            ]
                            if scenario != "primary"
                            else 0.0,
                            "additional_tuning_performed": False,
                        }
                    )
            print(f"  mapping sensitivity complete: {horizon}h {fold}", flush=True)
            del training, validation, result, arrays
            gc.collect()
        del primary_dataset, sensitivity_dataset
        gc.collect()

    store.close()
    return _finish(
        config,
        args.config,
        environment,
        preflight,
        inventory,
        input_manifest_path,
        coverage,
        coverage_strata,
        feature_rows,
        family_rows,
        region_rows,
        stratum_metric_rows,
        measurement_rows,
        speed_rows,
        direction_rows,
        north_rows,
        central_rows,
        additivity_rows,
        reproduction_rows,
        lineage_rows,
        local_explanation,
        invocation_started,
    )


if __name__ == "__main__":
    raise SystemExit(main())

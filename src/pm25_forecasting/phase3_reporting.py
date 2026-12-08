"""Tables, figures and narrative reporting for Phase 3 validation."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def _markdown_table(frame: pd.DataFrame) -> str:
    """Render a compact Markdown table without an extra tabulate dependency."""
    if frame.empty:
        return "_No rows._"
    display = frame.copy()
    for column in display.select_dtypes(include="number").columns:
        display[column] = display[column].map(
            lambda value: "" if pd.isna(value) else f"{float(value):.6g}"
        )
    columns = [str(column) for column in display.columns]
    lines = [
        "| " + " | ".join(columns) + " |",
        "|" + "|".join("---" for _ in columns) + "|",
    ]
    for values in display.astype("string").itertuples(index=False, name=None):
        lines.append("| " + " | ".join(str(value) for value in values) + " |")
    return "\n".join(lines)


def _save_svg(fig: plt.Figure, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, format="svg", metadata={"Date": None})
    plt.close(fig)


def write_phase3_figures(
    comparison: pd.DataFrame,
    selected_d_metrics: pd.DataFrame,
    figures_root: Path,
) -> dict[str, Path]:
    """Write validation-only Phase 3 figures; no holdout observations are plotted."""
    figures_root.mkdir(parents=True, exist_ok=True)
    paths = {
        "validation_mae_by_horizon": figures_root / "validation_mae_by_horizon.svg",
        "validation_rmse_by_horizon": figures_root / "validation_rmse_by_horizon.svg",
        "xgboost_vs_persistence_skill": figures_root / "xgboost_vs_persistence_skill.svg",
        "fold_variability": figures_root / "fold_variability.svg",
        "regional_performance": figures_root / "regional_performance.svg",
    }

    comparison_macro = (
        comparison.groupby(["model", "horizon_hours", "fold"], as_index=False)[["mae", "rmse"]]
        .mean()
        .groupby(["model", "horizon_hours"], as_index=False)[["mae", "rmse"]]
        .mean()
    )
    for metric, key, ylabel in [
        ("mae", "validation_mae_by_horizon", "Validation MAE (ug/m3)"),
        ("rmse", "validation_rmse_by_horizon", "Validation RMSE (ug/m3)"),
    ]:
        pivot = comparison_macro.pivot(index="horizon_hours", columns="model", values=metric)
        fig, ax = plt.subplots(figsize=(9, 5))
        pivot.plot(kind="bar", ax=ax)
        ax.set_title(f"Corrected rolling-validation {metric.upper()} by horizon")
        ax.set_xlabel("Forecast horizon (hours)")
        ax.set_ylabel(ylabel)
        ax.legend(title="Model", fontsize=8)
        _save_svg(fig, paths[key])

    regional = selected_d_metrics[selected_d_metrics["region"] != "macro"].copy()
    skill = regional.groupby(["horizon_hours", "region"], as_index=False)[
        "mae_skill_vs_persistence"
    ].mean()
    pivot = skill.pivot(index="region", columns="horizon_hours", values="mae_skill_vs_persistence")
    fig, ax = plt.subplots(figsize=(9, 5))
    pivot.plot(kind="bar", ax=ax)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_title("Selected XGBoost MAE skill relative to persistence")
    ax.set_xlabel("Region")
    ax.set_ylabel("MAE skill (positive is better)")
    ax.legend(title="Horizon (h)")
    _save_svg(fig, paths["xgboost_vs_persistence_skill"])

    fold_macro = selected_d_metrics[selected_d_metrics["region"] == "macro"].copy()
    pivot = fold_macro.pivot(index="fold", columns="horizon_hours", values="mae")
    fig, ax = plt.subplots(figsize=(10, 5))
    pivot.plot(marker="o", ax=ax)
    ax.set_title("Selected XGBoost macro MAE across rolling folds")
    ax.set_xlabel("Validation fold")
    ax.set_ylabel("Macro MAE (ug/m3)")
    ax.tick_params(axis="x", rotation=45)
    ax.legend(title="Horizon (h)")
    _save_svg(fig, paths["fold_variability"])

    region_mae = regional.groupby(["region", "horizon_hours"], as_index=False)["mae"].mean()
    pivot = region_mae.pivot(index="region", columns="horizon_hours", values="mae")
    fig, ax = plt.subplots(figsize=(9, 5))
    pivot.plot(kind="bar", ax=ax)
    ax.set_title("Selected XGBoost validation MAE by region")
    ax.set_xlabel("Region")
    ax.set_ylabel("MAE (ug/m3)")
    ax.legend(title="Horizon (h)")
    _save_svg(fig, paths["regional_performance"])
    return paths


def write_validation_report(
    path: Path,
    preflight: dict[str, Any],
    feature_counts: pd.DataFrame,
    selected_parameters: pd.DataFrame,
    summary: pd.DataFrame,
    comparison: pd.DataFrame,
    ablation: pd.DataFrame,
    missingness: pd.DataFrame,
    reproducibility: list[dict[str, Any]],
) -> None:
    """Write an evidence-linked Phase 3 validation report."""
    selected = summary[
        (summary["model"] == "xgboost")
        & (summary["feature_group"] == "D")
        & (summary["region"] == "macro")
    ].sort_values("horizon_hours")
    region_selected = summary[
        (summary["model"] == "xgboost")
        & (summary["feature_group"] == "D")
        & (summary["region"] != "macro")
    ].sort_values(["horizon_hours", "region"])
    worse = region_selected["mae_skill_vs_persistence_mean"] <= 0
    unstable = region_selected.sort_values("mae_std", ascending=False).head(5)
    failure_count = int(worse.sum())

    lines = [
        "# Phase 3 PM2.5-Only XGBoost Validation Report",
        "",
        "This report uses only the corrected `phase2_chronological_v2_horizon_purged` rolling folds. The sealed final holdout was not loaded, scored, plotted, tuned against or inspected for modelling decisions.",
        "",
        "## Preflight Integrity Gate",
        "",
        f"- Raw SHA-256: `{preflight['raw_sha256']}` (expected checksum matched: {preflight['raw_checksum_matches']})",
        f"- Active split version: `{preflight['split_version']}`",
        f"- Existing Phase 2 tests before modification: {preflight['existing_tests_passed']}/12 passed",
        f"- Strict fold/horizon embargo checks: {preflight['embargo_checks_passed']}/24 passed",
        f"- Holdout start/end: {preflight['holdout_start']} to {preflight['holdout_end']}",
        "- Phase 2 v1 remains superseded historical audit evidence and was not an analytical input.",
        "",
        "## Architecture and Leakage Controls",
        "",
        "One pooled regional XGBoost regressor was developed per direct horizon (1h, 3h and 6h). Fixed one-hot region columns expose regional identity while retaining the sample-size and maintenance advantages of three models rather than fifteen. Every fold uses the certified six-hour shared purge and the strict rule `max(training target_time) < min(validation issue_time)`.",
        "",
        "The pre-holdout loader derives an exact `nrows` boundary from the manifest and never requests holdout rows from pandas. Targets are direct shifts; no prediction is recursively fed to another horizon. Missing targets are excluded. Missing features remain NaN for XGBoost's documented native missing branch. Rolling features require a complete past-only window and are calculated by shifting one hour before rolling.",
        "The approved feature-source rule starts own/cross lags at issue time minus one hour, and shifted rolling windows also end one hour before issue time. Persistence alone uses the issue-time observation. This strict asymmetry is an important limitation for the 1h comparison; adding a current-observation feature would be a separate pre-registered experiment.",
        "",
        "## Feature Groups and Counts",
        "",
        _markdown_table(feature_counts),
        "",
        "Calendar raw and cyclical encodings were compared on validation folds only. Cross-region columns are source-region named; the row's own source-region cross columns are deliberately masked, leaving only the other four regions active.",
        "",
        "## Hyperparameter Selection",
        "",
        "Three prespecified parameter configurations were evaluated for group D on all eight corrected folds for each horizon. Selection used lowest mean macro validation MAE; macro RMSE, regional consistency and fold variability were secondary checks. Search scope was not expanded in response to results.",
        "",
        _markdown_table(selected_parameters),
        "",
        "## Selected Validation Results",
        "",
        _markdown_table(selected[[
            "horizon_hours",
            "mae_mean",
            "mae_std",
            "mae_min",
            "mae_max",
            "rmse_mean",
            "rmse_std",
            "mae_skill_vs_persistence_mean",
        ]]),
        "",
        "### Region-level selected group D results",
        "",
        _markdown_table(region_selected[[
            "horizon_hours",
            "region",
            "mae_mean",
            "rmse_mean",
            "mae_skill_vs_persistence_mean",
            "mae_std",
            "mae_min",
            "mae_max",
        ]]),
        "",
        "## Corrected Baseline Comparison",
        "",
        "All Phase 2 baseline rows in the comparison are copied from the active corrected-v2 fold table without recomputation or rounding changes. XGBoost uses the same fold issue windows and is compared with persistence, previous-day same-hour and shifted rolling median.",
        "",
        _markdown_table(comparison.groupby(["model", "horizon_hours"], as_index=False)[["mae", "rmse", "mae_skill_vs_persistence"]].mean()),
        "",
        "## Feature-Group Ablation",
        "",
        "Ablation measures predictive association only. It is not causal source attribution.",
        "",
        _markdown_table(ablation),
        "",
        "## Missing Data and Source Anomalies",
        "",
        "The three conflicting duplicates, three inserted missing timestamps, one inferred malformed timestamp and their quality flags remain in the processed audit trail. Missing PM2.5 is never converted to zero. Complete-window rolling calculations become NaN when a gap lies inside the required history; XGBoost retains those NaNs rather than silently imputing across the gap.",
        "",
        _markdown_table(missingness),
        "",
        "## Stability and Failure Analysis",
        "",
        f"- Selected XGBoost failed to produce positive mean persistence-relative MAE skill in {failure_count} of 15 horizon-region combinations.",
        "- Positive averages do not imply improvement in every fold; fold-level results are retained in `phase3_fold_metrics.csv`.",
        "- The five largest region/horizon MAE standard deviations were:",
        "",
        _markdown_table(unstable[["horizon_hours", "region", "mae_std", "mae_min", "mae_max"]]),
        "",
        "Large-residual validation cases are retained separately with issue/target timestamps and anomaly flags. These are diagnostics on validation folds only.",
        "",
        "## Reproducibility",
        "",
        _markdown_table(pd.DataFrame(reproducibility)),
        "",
        "## Scope Boundary",
        "",
        "No weather, traffic, ERA5, Sentinel-5P, OpenAQ, SHAP, Streamlit, causal attribution or final-holdout evaluation was performed. Saved artifacts are labelled validation-selected and are not final production models.",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")

"""Fixed retrospective development analysis; no project model code is imported."""
from __future__ import annotations
import argparse
import ctypes
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
REPORT = ROOT / "reports/supervisor_feedback_20261014/phase2_minimal"
EXPERIMENT = ROOT / "experiments/supervisor_feedback_20261014/phase2_minimal"
KEY = ["horizon_hours", "fold", "issue_time_sgt", "target_time_sgt", "region"]
REGIONS = {"north", "south", "east", "west", "central"}
FOLDS = {f"validation_fold_{i:02d}" for i in range(1, 7)}
START = time.monotonic()
READS: set[str] = set()
DENIED: list[str] = []
ALLOWED_READS: set[Path] = set()

def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def demand(value: bool, message: str) -> None:
    if not value:
        raise ValueError(message)

def inside(path: Path, parent: Path) -> bool:
    return path == parent or path.is_relative_to(parent)

def validate_project_read(path: Path) -> None:
    path = path.resolve()
    if inside(path, ROOT / "reports/final") or "protected_final_predictions" in path.name.lower():
        raise PermissionError("Protected final path is prohibited")
    if inside(path, ROOT):
        if not (path in ALLOWED_READS or inside(path, REPORT) or inside(path, EXPERIMENT)
                or inside(path, ROOT / ".venv")):
            raise PermissionError(f"Project read not allowlisted: {path}")

def validate_write(path: Path) -> None:
    path = path.resolve()
    if not (inside(path, REPORT) or inside(path, EXPERIMENT)):
        raise PermissionError(f"Write outside authorised outputs: {path}")

def audit(event: str, args: tuple) -> None:
    if event == "open" and args and isinstance(args[0], (str, bytes, os.PathLike)):
        p = Path(os.fsdecode(args[0])).resolve()
        mode = args[1] or ""
        flags = args[2] if len(args) > 2 and isinstance(args[2], int) else 0
        writing = any(c in str(mode) for c in "wax+") or bool(flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND))
        try:
            if writing:
                validate_write(p)
            else:
                validate_project_read(p)
                if inside(p, ROOT) and not inside(p, ROOT / ".venv"):
                    READS.add(p.relative_to(ROOT).as_posix())
        except PermissionError:
            DENIED.append(str(p))
            raise
    if event in {"os.remove", "os.rmdir", "os.mkdir", "os.rename", "os.replace"}:
        for arg in args[:2 if event in {"os.rename", "os.replace"} else 1]:
            if isinstance(arg, (str, bytes, os.PathLike)):
                validate_write(Path(os.fsdecode(arg)))

def save_json(path: Path, value) -> None:
    validate_write(path)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")

def budget() -> dict:
    elapsed = time.monotonic() - START
    peak = None
    if os.name == "nt":
        from ctypes import wintypes
        class Counters(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD),
                        ("peak", ctypes.c_size_t), ("working", ctypes.c_size_t),
                        ("paged_peak", ctypes.c_size_t), ("paged", ctypes.c_size_t),
                        ("nonpaged_peak", ctypes.c_size_t), ("nonpaged", ctypes.c_size_t),
                        ("pagefile", ctypes.c_size_t), ("peak_pagefile", ctypes.c_size_t)]
        c = Counters(); c.cb = ctypes.sizeof(c)
        kernel = ctypes.WinDLL("kernel32"); kernel.GetCurrentProcess.restype = wintypes.HANDLE
        process = kernel.GetCurrentProcess()
        get_memory = ctypes.WinDLL("psapi").GetProcessMemoryInfo
        get_memory.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
        get_memory.restype = wintypes.BOOL
        if get_memory(process, ctypes.byref(c), c.cb):
            peak = int(c.peak)
    demand(elapsed <= 1800, "30-minute wall cap exceeded")
    if peak is not None:
        demand(peak <= 4 * 1024**3, "4 GiB process-memory cap exceeded")
    output_bytes = sum(p.stat().st_size for base in (REPORT, EXPERIMENT) for p in base.rglob("*") if p.is_file())
    demand(output_bytes <= 1024**3, "1 GiB output cap exceeded")
    return {"elapsed_seconds": elapsed, "peak_working_set_bytes": peak, "output_bytes": output_bytes}

def libraries() -> None:
    global np, pd
    import numpy as np
    import pandas as pd

def normalise(frame):
    frame = frame.copy()
    for name in ("issue_time_sgt", "target_time_sgt"):
        frame[name] = pd.to_datetime(frame[name], utc=True).dt.tz_convert("Asia/Singapore")
    frame["horizon_hours"] = frame["horizon_hours"].astype(int)
    return frame

def validate_times(frame) -> None:
    demand((frame.target_time_sgt == frame.issue_time_sgt + pd.to_timedelta(frame.horizon_hours, unit="h")).all(), "Future target alignment mismatch")
    demand((frame.target_time_sgt < pd.Timestamp("2025-05-31T19:00:00+08:00")).all(), "Protected temporal boundary reached")

def validate_population(frame) -> None:
    demand(len(frame) == 194400, "Expected 194,400 classical rows")
    demand(not frame.duplicated(KEY).any(), "Duplicate classical keys")
    demand(not frame[KEY].isna().any().any(), "Missing key")
    demand(set(frame.region) == REGIONS and set(frame.fold) == FOLDS, "Region/fold set mismatch")
    demand(set(frame.horizon_hours) == {1, 3, 6}, "Horizon set mismatch")
    demand(frame.groupby(["horizon_hours", "fold", "region"]).size().eq(2160).all(), "Per-cell count mismatch")
    demand(frame.groupby("horizon_hours").size().eq(64800).all(), "Per-horizon count mismatch")
    validate_times(frame)
    demand(str(frame.issue_time_sgt.min()) == "2023-06-11 13:00:00+08:00", "Issue start mismatch")
    demand(str(frame.issue_time_sgt.max()) == "2024-12-02 12:00:00+08:00", "Issue end mismatch")
    demand(str(frame.target_time_sgt.max()) == "2024-12-02 18:00:00+08:00", "Target end mismatch")
    for _, g in frame.groupby(["horizon_hours", "fold", "region"]):
        times = g.issue_time_sgt.sort_values()
        demand(times.diff().dropna().eq(pd.Timedelta(hours=1)).all(), "Noncontiguous cell")
    values = frame[["target_pm25_ugm3", "fg0_prediction", "persistence_prediction",
                    "latest_available_pm25", "own_pm25_lag_1h"]].to_numpy()
    demand(np.isfinite(values).all(), "Nonfinite classical target/reference")
    demand((frame.persistence_prediction == frame.latest_available_pm25).all()
           and (frame.persistence_prediction == frame.own_pm25_lag_1h).all(), "Persistence is not t-minus-1")

def aligned_member(base, raw, family: str, plan):
    demand(len(raw) == 583200, family + " source row count mismatch")
    demand(set(raw.seed) == {20260713, 20260714, 20260715}, family + " seed set mismatch")
    demand(raw.groupby("seed").size().eq(194400).all(), family + " seed count mismatch")
    raw = normalise(raw.rename(columns={"outer_fold": "fold"}))
    demand(not raw.duplicated(KEY + ["seed"]).any(), family + " duplicate seed keys")
    reference = base[KEY + ["target_pm25_ugm3", "fg0_prediction", "persistence_prediction"]]
    joined = raw.merge(reference, on=KEY, how="left", validate="many_to_one", suffixes=("", "_base"), indicator=True)
    demand(joined["_merge"].eq("both").all(), family + " unmatched target keys")
    for name in ("target_pm25_ugm3", "fg0_prediction", "persistence_prediction"):
        left, right = joined[name].to_numpy(), joined[name + "_base"].to_numpy()
        demand(np.isfinite(left).all(), family + " nonfinite reference")
        demand(np.array_equal(left, right) if name == "target_pm25_ugm3"
               else np.allclose(left, right, rtol=0, atol=1e-12), family + " target/reference mismatch")
    chosen = joined[joined.seed.eq(20260713)].copy()
    demand(len(chosen) == len(base), family + " chosen population mismatch")
    expected = {f["fit_id"]: f for f in plan["fits"] if f["stage"] == "outer_refit" and f["seed"] == 20260713}
    demand(len(expected) == 18 and set(chosen.fit_id) == set(expected), family + " selected fit lineage mismatch")
    for fit_id, g in chosen.groupby("fit_id"):
        spec = expected[fit_id]
        demand(g.fold.eq(spec["outer_fold"]).all() and g.horizon_hours.eq(spec["horizon_hours"]).all(), family + " fit key mismatch")
        a, b = map(pd.Timestamp, spec["validation_interval"])
        demand(g.issue_time_sgt.min() == a and g.issue_time_sgt.max() == b, family + " interval mismatch")
        train_end = pd.Timestamp(spec["training_interval"][1])
        demand(train_end + pd.Timedelta(hours=6) < a, family + " six-hour training purge mismatch")
        demand(spec["selection_allowed"] is False and spec["family"] == family.upper()
               and spec["configuration_id"] == family + "_01", family + " model identity mismatch")
    prediction = family + "_prediction"
    demand(np.isfinite(chosen[prediction].to_numpy()).all(), family + " nonfinite member")
    return chosen[KEY + [prediction]].sort_values(KEY).reset_index(drop=True)

def fixed_ensemble(members):
    demand(members.ndim == 2 and members.shape[1] == 3 and np.isfinite(members).all(), "Exactly three finite members required")
    return members.mean(axis=1), members.std(axis=1, ddof=1)

def regional_metrics(frame):
    rows = []
    for (h, f, r), g in frame.groupby(["horizon_hours", "fold", "region"], sort=True):
        target = g.target_pm25_ugm3.to_numpy()
        persistence_mae = np.abs(target - g.persistence_prediction.to_numpy()).mean()
        for model in ("persistence", "fg0", "ensemble"):
            e = target - g[model + "_prediction"].to_numpy()
            a = float(np.abs(e).mean())
            rows.append({"horizon_hours": int(h), "fold": f, "region": r, "model": model, "n": len(g),
                         "mae": a, "rmse": float(np.sqrt(np.mean(e**2))),
                         "mae_skill_vs_persistence": None if persistence_mae == 0 else float(1 - a / persistence_mae),
                         "negative_prediction_count": int((g[model + "_prediction"] < 0).sum())})
    return pd.DataFrame(rows)

def aggregate_metrics(regional):
    fold = regional.groupby(["horizon_hours", "fold", "model"], as_index=False).agg(
        n=("n", "sum"), mae=("mae", "mean"), rmse=("rmse", "mean"),
        negative_prediction_count=("negative_prediction_count", "sum"))
    denominator = fold[fold.model.eq("persistence")].set_index(["horizon_hours", "fold"]).mae
    fold["mae_skill_vs_persistence"] = [
        None if denominator.loc[(r.horizon_hours, r.fold)] == 0 else 1 - r.mae / denominator.loc[(r.horizon_hours, r.fold)]
        for r in fold.itertuples()]
    horizon = fold.groupby(["horizon_hours", "model"], as_index=False).agg(
        n=("n", "sum"), folds=("fold", "nunique"), mae=("mae", "mean"), rmse=("rmse", "mean"),
        mae_skill_vs_persistence=("mae_skill_vs_persistence", "mean"),
        negative_prediction_count=("negative_prediction_count", "sum"))
    region = regional.groupby(["horizon_hours", "region", "model"], as_index=False).agg(
        n=("n", "sum"), folds=("fold", "nunique"), mae=("mae", "mean"), rmse=("rmse", "mean"),
        mae_skill_vs_persistence=("mae_skill_vs_persistence", "mean"),
        negative_prediction_count=("negative_prediction_count", "sum"))
    return fold, horizon, region

def paired_table(table, keys):
    a = table[table.model.eq("fg0")][keys + ["n", "mae", "rmse"]]
    b = table[table.model.eq("ensemble")][keys + ["n", "mae", "rmse"]]
    out = a.merge(b, on=keys, validate="one_to_one", suffixes=("_fg0", "_ensemble"))
    demand(out.n_fg0.eq(out.n_ensemble).all(), "Paired metric count mismatch")
    out["delta_mae_ensemble_minus_fg0"] = out.mae_ensemble - out.mae_fg0
    out["delta_rmse_ensemble_minus_fg0"] = out.rmse_ensemble - out.rmse_fg0
    out["relative_mae_gain_fraction"] = 1 - out.mae_ensemble / out.mae_fg0
    out["mae_direction"] = np.where(out.delta_mae_ensemble_minus_fg0 < 0, "ensemble_better",
                                  np.where(out.delta_mae_ensemble_minus_fg0 > 0, "ensemble_worse", "tie"))
    return out

def spread_summary(frame):
    rows = []
    levels = [("horizon", ["horizon_hours"]), ("fold", ["horizon_hours", "fold"]),
              ("region", ["horizon_hours", "region"])]
    for level, keys in levels:
        for group, g in frame.groupby(keys, sort=True):
            group = group if isinstance(group, tuple) else (group,)
            s, e = g.member_spread_sample_sd, g.ensemble_absolute_error
            rho = s.rank(method="average").corr(e.rank(method="average")) if s.nunique() > 1 and e.nunique() > 1 else None
            rows.append({"level": level, **dict(zip(keys, group)), "n": len(g),
                         "mean_spread": float(s.mean()), "median_spread": float(s.median()),
                         "p90_spread": float(s.quantile(.9)), "min_spread": float(s.min()), "max_spread": float(s.max()),
                         "spearman_spread_vs_absolute_error": rho, "inference": "descriptive_only_no_p_or_CI"})
    return pd.DataFrame(rows)

def load_and_check(manifest):
    for name, expected in manifest["allowed_inputs"].items():
        demand(digest(ROOT / name) == expected, "Input SHA-256 mismatch: " + name)
    historical = json.loads((ROOT / manifest["classical_output_manifest"]).read_text())
    population_record = next(x for x in historical["ignored_artifacts"] if x["path"] == manifest["predictions"]["classical"])
    demand(population_record["sha256"] == manifest["allowed_inputs"][manifest["predictions"]["classical"]]
           and population_record["row_count"] == 194400, "Classical published population binding mismatch")
    base = normalise(pd.read_csv(ROOT / manifest["predictions"]["classical"], usecols=KEY + [
        "target_pm25_ugm3", "fg0_prediction", "persistence_prediction", "latest_available_pm25", "own_pm25_lag_1h"]))
    validate_population(base)
    base = base.sort_values(KEY).reset_index(drop=True)
    lineage = pd.read_csv(ROOT / manifest["classical_lineage"])
    lineage = lineage[lineage.feature_group.eq("FG0_PM25")]
    demand(len(lineage) == 18 and lineage.lineage_type.eq("frozen_outer_prediction").all(), "Classical lineage population mismatch")
    demand(lineage.feature_count.eq(96).all() and lineage.random_seed.eq(20260713).all(), "Classical seed/features mismatch")
    demand(lineage.ordered_feature_hash.eq(manifest["feature_hash"]).all() and lineage.completion_status.eq("complete").all(), "Classical identity/status mismatch")
    selected = pd.read_csv(ROOT / manifest["classical_parameters"])
    selected = selected[selected.feature_group.eq("FG0_PM25")]
    demand(len(selected) == 18 and selected.selected_parameter_set_id.eq("xgb_p03_deeper_regularized").all(), "Classical parameter mismatch")
    demand(set(zip(selected.horizon_hours, selected.outer_fold)) == set(zip(lineage.horizon_hours, lineage.fold)), "Classical parameter cells mismatch")
    for row in lineage.itertuples():
        g = base[(base.horizon_hours == row.horizon_hours) & (base.fold == row.fold)]
        demand(len(g) == 10800, "Classical fold size mismatch")
        demand(pd.Timestamp(row.maximum_training_target_time) < g.issue_time_sgt.min(), "Classical training target boundary failure")
        demand(pd.Timestamp(row.maximum_training_issue_time) + pd.Timedelta(hours=6) < g.issue_time_sgt.min(), "Classical purge failure")
        demand(pd.Timestamp(row.minimum_validation_issue_time) == g.issue_time_sgt.min()
               and pd.Timestamp(row.maximum_validation_issue_time) == g.issue_time_sgt.max(), "Classical validation interval mismatch")
    for family in ("tcn", "gru"):
        meta = manifest["families"][family]
        plan = json.loads((ROOT / meta["plan"]).read_text())
        lock = json.loads((ROOT / meta["family_lock"]).read_text())
        release = json.loads((ROOT / meta["release"]).read_text())
        run = json.loads((ROOT / meta["run_manifest"]).read_text())
        demand(plan["family"] == family.upper() and plan["configuration_id"] == family + "_01", family + " plan model mismatch")
        demand(plan["plan_id"] == lock["plan_id"] == release["plan_id"] == run["plan_id"] == meta["plan_id"], family + " plan binding mismatch")
        demand(plan["final_holdout_access_allowed"] is False and run["final_holdout_access_allowed"] is False
               and release["final_holdout_accessed"] is False, family + " protected access flag failure")
        demand(lock["lock_hash"] == release["family_lock_hash"] and lock["fit_count"] == 91
               and len(lock["checkpoint_hashes"]) == 91 and release["outer_fit_count"] == 54, family + " lock binding mismatch")
        demand(release["plan_mutated"] is False and release["continuation_changed_by_outer_scores"] is False, family + " post-score mutation")
        demand(release["outer_predictions_sha256"] == manifest["allowed_inputs"][manifest["predictions"][family]], family + " released prediction hash mismatch")
        columns = ["horizon_hours", "outer_fold", "issue_time_sgt", "target_time_sgt", "region", "seed", "fit_id",
                   "target_pm25_ugm3", "fg0_prediction", "persistence_prediction", family + "_prediction"]
        raw = pd.read_csv(ROOT / manifest["predictions"][family], usecols=columns)
        member = aligned_member(base, raw, family, plan)
        demand(base[KEY].equals(member[KEY]), family + " canonical order mismatch")
        base[family + "_prediction"] = member[family + "_prediction"].to_numpy()
        budget()
    return base

def figures(frame, horizon):
    os.environ["MPLCONFIGDIR"] = str(REPORT / "mplconfig")
    os.environ["TEMP"] = str(EXPERIMENT / "scratch")
    os.environ["TMP"] = str(EXPERIMENT / "scratch")
    (EXPERIMENT / "scratch").mkdir(exist_ok=True)
    import tempfile
    tempfile.tempdir = str(EXPERIMENT / "scratch")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    folder = REPORT / "figures"; folder.mkdir(exist_ok=True)
    fig, axes = plt.subplots(1, 3, figsize=(12, 4.8), sharey=True)
    for ax, h in zip(axes, [1, 3, 6]):
        g = horizon[horizon.horizon_hours.eq(h)].set_index("model")
        models = ["persistence", "fg0", "ensemble"]
        vals = [g.loc[m, "mae"] for m in models]
        bars = ax.bar(["Persistence", "FG0", "Fixed ensemble"], vals, color=["#b1b8bf", "#28708d", "#b76836"])
        ax.set_title(f"{h} h horizon")
        ax.bar_label(bars, fmt="%.4f", padding=3)
        ax.set_ylim(0, max(horizon.mae) * 1.17)
        ax.tick_params(axis="x", rotation=12)
    axes[0].set_ylabel("Mean regional MAE, then mean over six folds (µg/m³)")
    fig.suptitle("Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore\nRetrospective exploratory development comparison", fontsize=12)
    fig.text(.5, .015, "One fixed equal-weight ensemble; seed 20260713; no final-period scoring or model replacement", ha="center", fontsize=9)
    fig.tight_layout(rect=(0, .05, 1, .87)); fig.savefig(folder / "development_mae.png", dpi=160); plt.close(fig)
    fig, axes = plt.subplots(1, 3, figsize=(12, 4.8))
    for ax, h in zip(axes, [1, 3, 6]):
        g = frame[frame.horizon_hours.eq(h)]
        hb = ax.hexbin(g.member_spread_sample_sd, g.ensemble_absolute_error, gridsize=38, mincnt=1, bins="log", cmap="viridis")
        ax.set_title(f"{h} h; n={len(g):,}"); ax.set_xlabel("Three-member sample SD (µg/m³)")
        fig.colorbar(hb, ax=ax, label="Row count (log scale)")
    axes[0].set_ylabel("Ensemble absolute error (µg/m³)")
    fig.suptitle("Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore\nMember disagreement and observed error", fontsize=12)
    fig.text(.5, .015, "All development rows shown; descriptive association only; spread is not a calibrated interval", ha="center", fontsize=9)
    fig.tight_layout(rect=(0, .05, 1, .87)); fig.savefig(folder / "member_spread_error.png", dpi=160); plt.close(fig)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["preflight", "run"])
    args = parser.parse_args()
    manifest_path = REPORT / "INPUT_ALLOWLIST.json"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        seal = json.loads((REPORT / "LOCK_SEAL.json").read_text(encoding="utf-8"))
        for rel, expected in seal["files"].items():
            demand(digest(ROOT / rel) == expected, "Protocol/script/stage-2A seal mismatch: " + rel)
    except Exception as exc:
        save_json(REPORT / "ISSUE_LOG.json", {"status": "FAIL_CLOSED", "reason": str(exc), "stage": "protocol_seal"})
        raise
    ALLOWED_READS.update((ROOT / p).resolve() for p in manifest["allowed_inputs"])
    sys.addaudithook(audit)
    try:
        if args.mode == "run":
            demand(not (REPORT / "ANALYSIS_STARTED.json").exists(), "One-shot result already started; no repeat/overwrite")
        libraries()
        data = load_and_check(manifest)
        gates = {"status": "PASS", "rows": len(data), "per_horizon": 64800, "cells": 90,
                 "seed": 20260713, "members": ["FG0_PM25", "tcn_01", "gru_01"],
                 "checks": ["input_hashes", "lineage", "family_locks", "released_prediction_hashes",
                            "unique_complete_keys", "target_reference_identity", "time_bounds",
                            "target_aware_purge", "finite_members", "t_minus_1_persistence"],
                 "prohibited_read_attempts": DENIED, "resources": budget()}
        save_json(REPORT / ("PREFLIGHT_CHECKS.json" if args.mode == "preflight" else "EXECUTION_GATE_CHECKS.json"), gates)
        if args.mode == "preflight":
            print(json.dumps({"mode": "preflight", "status": "PASS", "rows": len(data)})); return
        save_json(REPORT / "ANALYSIS_STARTED.json", {"protocol_sha256": digest(REPORT / "PROTOCOL_LOCK.md"), "status": "started_after_gate_pass"})
        members = data[["fg0_prediction", "tcn_prediction", "gru_prediction"]].to_numpy()
        data["ensemble_prediction"], data["member_spread_sample_sd"] = fixed_ensemble(members)
        data["ensemble_absolute_error"] = np.abs(data.target_pm25_ugm3 - data.ensemble_prediction)
        data["fg0_absolute_error"] = np.abs(data.target_pm25_ugm3 - data.fg0_prediction)
        data["paired_absolute_error_delta"] = data.ensemble_absolute_error - data.fg0_absolute_error
        regional = regional_metrics(data)
        fold, horizon, region = aggregate_metrics(regional)
        tables = {"fold_regional_metrics.csv": regional, "fold_macro_metrics.csv": fold,
                  "horizon_macro_metrics.csv": horizon, "region_macro_metrics.csv": region,
                  "paired_regional_fold_deltas.csv": paired_table(regional, ["horizon_hours", "fold", "region"]),
                  "paired_fold_macro_deltas.csv": paired_table(fold, ["horizon_hours", "fold"]),
                  "paired_horizon_macro_deltas.csv": paired_table(horizon, ["horizon_hours"]),
                  "paired_region_macro_deltas.csv": paired_table(region, ["horizon_hours", "region"]),
                  "member_spread_descriptive_summary.csv": spread_summary(data)}
        table_dir = REPORT / "tables"; table_dir.mkdir(exist_ok=True)
        for name, table in tables.items():
            table.to_csv(table_dir / name, index=False, float_format="%.17g")
        output = data[KEY + ["target_pm25_ugm3", "persistence_prediction", "fg0_prediction",
            "tcn_prediction", "gru_prediction", "ensemble_prediction", "member_spread_sample_sd",
            "ensemble_absolute_error", "fg0_absolute_error", "paired_absolute_error_delta"]].copy()
        for name in ("issue_time_sgt", "target_time_sgt"):
            output[name] = output[name].map(lambda t: t.isoformat())
        output.to_csv(EXPERIMENT / "development_ensemble_predictions.csv", index=False, float_format="%.17g")
        figures(data, horizon)
        save_json(REPORT / "ISSUE_LOG.json", {"failures": [], "notices": ["Known F1 editorial aggregation conflict remains open",
            "Retrospective exploratory data already observed", "No new bootstrap or predictive intervals", "Original school template not locally accessible"]})
        outputs = {}
        for p in list(table_dir.glob("*.csv")) + list((REPORT / "figures").glob("*.png")) + [EXPERIMENT / "development_ensemble_predictions.csv"]:
            outputs[p.relative_to(ROOT).as_posix()] = {"bytes": p.stat().st_size, "sha256": digest(p)}
        save_json(REPORT / "EXECUTION_MANIFEST.json", {"status": "COMPLETE", "analysis_label": "RETROSPECTIVE EXPLORATORY DEVELOPMENT ANALYSIS",
            "protocol_sha256": digest(REPORT / "PROTOCOL_LOCK.md"), "allowlist_sha256": digest(manifest_path),
            "model_fits": 0, "model_inference_calls": 0, "read_project_files": sorted(READS),
            "prohibited_read_attempts": DENIED, "output_files": outputs, "resources": budget()})
        print(horizon.to_string(index=False))
    except Exception as exc:
        save_json(REPORT / "ISSUE_LOG.json", {"status": "FAIL_CLOSED", "exception_type": type(exc).__name__, "reason": str(exc),
            "prohibited_read_attempts": DENIED, "elapsed_seconds": time.monotonic() - START})
        raise

if __name__ == "__main__":
    main()

"""B5 post-training publication recovery; never dispatch a scientific fit.

Training code and the B4 execution identity remain frozen. This separate,
versioned path reuses their checkpoint reader, predictor and metric primitive.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import time
import uuid
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from pm25_forecasting.deep import continuation as c
from pm25_forecasting.deep import orchestration as o
from pm25_forecasting.deep import scientific as s

VERSION = "phase5b_p1_6b5_aggregation_only_v1"
INFERENCE_PROFILE = "frozen_training_seed_everything_float32_deterministic_tf32_disabled"
REPORT = "reports/tables/phase5b_p1_6b5_aggregation_recovery.json"
RETRIES = (0.1, 0.2, 0.4, 0.8, 1.6)
SOURCE_FILES = [
    "src/pm25_forecasting/deep/aggregation.py",
    "scripts/recover_phase5b_p1_6b5_metrics.py",
]


def no_training(*_args, **_kwargs):
    raise PermissionError("B5 aggregation-only mode forbids scientific training")


@contextlib.contextmanager
def forbid_training():
    from pm25_forecasting.deep import training

    with (
        patch.object(training, "fit_stage", no_training),
        patch.object(s.ScientificTCNExecutor, "__call__", no_training),
        patch.object(o.LongRunOrchestrator, "run", no_training),
    ):
        yield


def verify_complete(ctx: c.Context) -> tuple[dict, list[dict], dict]:
    """No runner constructor, recovery, checkpoint writes, or fit dispatch."""
    meta, rows = c.read_ledger(ctx.run_root / "ledger/fit_ledger.sqlite", immutable=False)
    c.require(
        c.counts(rows)
        == {"COMPLETE": 91, "INTERRUPTED": 0, "FAILED": 0, "PENDING": 0, "RUNNING": 0},
        "Aggregation requires all 91 scientific fits COMPLETE",
    )
    c.require(meta["active_session"] is None, "Active scientific session blocks aggregation")
    c.validate_predecessor(ctx)
    state, _ = c.successor_state(ctx, meta["runtime_provenance_hash"], ignore_process_lock=True)
    c.require(
        state["valid_for_continuation"] and not state["inheritance_pending"],
        "Incomplete inheritance",
    )
    lock = o.read_json(ctx.run_root / "locks/tcn_family.lock.json")
    c.require(
        lock["lock_hash"] == o.canonical_hash({k: v for k, v in lock.items() if k != "lock_hash"})
        and lock["plan_id"] == ctx.plan["plan_id"]
        and lock["fit_count"] == 91
        and lock["config_hash"] == o.canonical_hash(ctx.protocol)
        and lock["runtime_provenance_hash"] == meta["runtime_provenance_hash"]
        and lock["checkpoint_hashes"] == [r["checkpoint_hash"] for r in rows]
        and lock["outer_scores_released"] is False,
        "Invalid complete-family lock",
    )
    return meta, rows, lock


def validate_cell(directory: Path, fit: dict, plan_id: str, lock_hash: str) -> dict:
    c.require(directory.is_dir() and not directory.is_symlink(), "Metric cell missing or unsafe")
    c.require(
        {p.name for p in directory.iterdir()}
        == {"evaluation_manifest.json", "predictions.csv", "metrics.csv"},
        "Metric cell member inventory differs",
    )
    c.require(
        all(p.is_file() and not p.is_symlink() for p in directory.iterdir()), "Unsafe metric member"
    )
    m = o.read_json(directory / "evaluation_manifest.json")
    expected = {
        "schema_version": "phase5b_tcn_outer_evaluation_cell_v1",
        "fit_id": fit["fit_id"],
        "plan_id": plan_id,
        "family_lock_hash": lock_hash,
        "plan_mutated": False,
        "outer_scores_used_for_selection": False,
        "final_holdout_accessed": False,
    }
    c.require(all(m.get(k) == v for k, v in expected.items()), "Metric cell identity differs")
    c.require(
        m["prediction_sha256"] == o.sha256_file(directory / "predictions.csv")
        and m["metrics_sha256"] == o.sha256_file(directory / "metrics.csv"),
        "Metric cell checksum differs",
    )
    return m


def rename_no_replace(source: Path, destination: Path) -> list[dict]:
    """Windows rename never replaces a destination. Retry only lock-class errors."""
    attempts = []
    for attempt in range(len(RETRIES) + 1):
        c.require(not destination.exists(), "Publication destination appeared; refusing overwrite")
        try:
            os.rename(source, destination)
            return attempts
        except OSError as exc:
            code = getattr(exc, "winerror", None)
            if code not in {5, 32, 33} or attempt == len(RETRIES):
                raise
            attempts.append(
                {"attempt": attempt + 1, "winerror": code, "backoff_seconds": RETRIES[attempt]}
            )
            time.sleep(RETRIES[attempt])
    raise AssertionError("Unreachable publication state")


def publish_cell(source: Path, destination: Path, fit: dict, plan_id: str, lock_hash: str) -> dict:
    """Validate closed files before publication; never overwrite a valid result."""
    incoming = validate_cell(source, fit, plan_id, lock_hash)
    if destination.exists():
        existing = validate_cell(destination, fit, plan_id, lock_hash)
        c.require(existing == incoming, "Different valid destination blocks publication")
        return {"status": "ALREADY_PUBLISHED_IDENTICAL", "retries": []}
    destination.parent.mkdir(parents=True, exist_ok=True)
    retries = rename_no_replace(source, destination)
    c.require(
        validate_cell(destination, fit, plan_id, lock_hash) == incoming, "Published cell differs"
    )
    return {"status": "PUBLISHED", "retries": retries}


def write_once(path: Path, writer) -> str:
    """Writers return with handles closed; completed aggregate files are immutable."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.b5-{uuid.uuid4().hex[:8]}")
    writer(temporary)
    digest = o.sha256_file(temporary)
    if path.exists():
        c.require(o.sha256_file(path) == digest, f"Existing aggregate differs: {path.name}")
        temporary.unlink()
    else:
        rename_no_replace(temporary, path)
    return digest


def csv_once(frame, path: Path) -> str:
    def writer(temporary):
        with temporary.open("x", encoding="utf-8", newline="") as stream:
            frame.to_csv(stream, index=False, lineterminator="\n")
            stream.flush()
            os.fsync(stream.fileno())

    return write_once(path, writer)


def json_once(value: dict, path: Path) -> str:
    return write_once(path, lambda temp: o.atomic_write_json(temp, value))


def metric_records(frame, fit: dict):
    """Use the frozen scientific metric primitive and unchanged paired formulas."""
    import numpy as np

    ids = frame.region.map(
        {r: i for i, r in enumerate(("north", "south", "east", "west", "central"))}
    ).to_numpy()
    dataset = SimpleNamespace(rows=frame, region_ids=ids)
    records = []
    for label, column in (
        ("TCN", "tcn_prediction"),
        ("XGBoost_FG0_PM25", "fg0_prediction"),
        ("Persistence", "persistence_prediction"),
    ):
        # The original predictor emits float32; its CSV decimal roundtrip must
        # recover that original value before the metric primitive casts to float64.
        values = frame[column].to_numpy(dtype=np.float32 if label == "TCN" else np.float64)
        for row in s.ScientificTCNExecutor._metric_rows(dataset, values, label):
            records.append(
                {
                    "fit_id": fit["fit_id"],
                    "outer_fold": fit["outer_fold"],
                    "horizon_hours": fit["horizon_hours"],
                    "seed": fit["seed"],
                    **row,
                }
            )
    indexed = {(r["model"], r["region"]): r for r in records}
    for region in ("north", "south", "east", "west", "central", "macro_equal_regions"):
        tcn, fg0, persistence = (
            indexed[(model, region)] for model in ("TCN", "XGBoost_FG0_PM25", "Persistence")
        )
        tcn["paired_fg0_mae_delta"] = tcn["mae"] - fg0["mae"]
        tcn["persistence_mae_skill"] = (
            1.0 - tcn["mae"] / persistence["mae"] if persistence["mae"] > 0 else None
        )
    return records


def expected_rows(inputs, fit: dict):
    from pm25_forecasting.deep import data

    _, rows = data.partition_rows(
        inputs.data[fit["horizon_hours"]],
        inputs.splits[(fit["outer_fold"], fit["horizon_hours"])],
        "outer",
    )
    return (
        rows.assign(_region=rows.region.map({r: i for i, r in enumerate(data.REGIONS)}))
        .sort_values(["issue_time_sgt", "_region"])
        .drop(columns="_region")
        .reset_index(drop=True)
    )


def references(inputs, fit: dict, rows):
    import numpy as np

    keys = ["issue_time_sgt", "target_time_sgt", "region", "target_pm25_ugm3"]
    ref = inputs.references[(fit["outer_fold"], fit["horizon_hours"])]
    aligned = rows[keys].merge(
        ref[keys + ["prediction"]], on=keys, how="left", sort=False, validate="one_to_one"
    )
    fg0 = aligned.prediction.to_numpy(dtype=np.float64)
    ids = rows.region.map(
        {r: i for i, r in enumerate(("north", "south", "east", "west", "central"))}
    ).to_numpy()
    positions = inputs.builder.times.get_indexer(rows.issue_time_sgt)
    c.require(bool((positions > 0).all()), "Invalid persistence context position")
    persistence = inputs.builder.values[positions - 1, ids]
    c.require(
        len(aligned) == len(rows)
        and bool(np.isfinite(fg0).all())
        and bool(np.isfinite(persistence).all()),
        "Reference alignment differs",
    )
    return fg0, persistence


def read_validated_frames(directory: Path, fit: dict, inputs):
    import numpy as np
    import pandas as pd

    with (directory / "predictions.csv").open("r", encoding="utf-8", newline="") as stream:
        frame = pd.read_csv(
            stream, float_precision="round_trip", dtype={"tcn_prediction": "float32"}
        )
    with (directory / "metrics.csv").open("r", encoding="utf-8", newline="") as stream:
        metrics = pd.read_csv(stream, float_precision="round_trip")
    for key in ("issue_time_sgt", "target_time_sgt"):
        frame[key] = pd.to_datetime(frame[key], utc=True).dt.tz_convert("Asia/Singapore")
    for key in ("fit_id", "outer_fold", "seed", "horizon_hours"):
        c.require(bool(frame[key].eq(fit[key]).all()), f"Saved prediction {key} differs")
    expected = expected_rows(inputs, fit)
    pd.testing.assert_frame_equal(frame[list(expected.columns)], expected, check_exact=True)
    fg0, persistence = references(inputs, fit, expected)
    c.require(
        np.array_equal(frame.fg0_prediction, fg0)
        and np.array_equal(frame.persistence_prediction, persistence),
        "Saved reference predictions differ",
    )
    recomputed = pd.DataFrame(metric_records(frame, fit))
    pd.testing.assert_frame_equal(metrics, recomputed, check_exact=True, check_dtype=False)
    return frame, metrics


def infer_frame(ctx: c.Context, inputs, fit: dict):
    from pm25_forecasting.deep import data, training

    # Original post-training evaluation inherited these process-global settings
    # from the final fit. A fresh inference-only process must restore them too.
    training.seed_everything(fit["seed"])
    model, metadata = training.load_checkpoint(
        ctx.run_root / "checkpoints" / fit["fit_id"], ctx.protocol, "cuda"
    )
    dataset = data.SequenceDataset(
        inputs.builder, expected_rows(inputs, fit), data.TrainingScaler(metadata["scaler"])
    )
    prediction = training.predict(model, dataset, "cuda").reshape(-1)
    frame = dataset.rows.copy()
    frame["outer_fold"], frame["seed"], frame["fit_id"] = (
        fit["outer_fold"],
        fit["seed"],
        fit["fit_id"],
    )
    frame["tcn_prediction"] = prediction
    frame["fg0_prediction"], frame["persistence_prediction"] = references(inputs, fit, dataset.rows)
    return frame


class ResourceSession:
    """Charge recovery separately; never rewrite the completed training ledger."""

    def __init__(self, ctx, meta, rows):
        self.ctx, self.meta, self.rows = ctx, meta, rows
        self.path = ctx.run_root / "summaries/b5_aggregation_runtime.json"
        old = o.read_json(self.path) if self.path.exists() else {"elapsed_seconds": 0.0}
        self.prior = old["elapsed_seconds"]
        self.started = time.perf_counter()
        self.budget, self.disk = s.policies(ctx.legacy)

    def persist(self):
        elapsed = self.prior + time.perf_counter() - self.started
        value = {
            "schema_version": VERSION,
            "elapsed_seconds": elapsed,
            "training_ledger_elapsed_seconds": self.meta["global_elapsed_seconds"],
            "accounting": "Add this elapsed once to unchanged training ledger; B0 preparation added by frozen budget policy",
            "scientific_fits_executed": 0,
        }
        o.atomic_write_json(self.path, value)
        return elapsed

    def check(self):
        elapsed = self.persist()
        view = s._ReadOnlyLedgerView(self.rows, self.meta["global_elapsed_seconds"] + elapsed)
        budget = self.budget.assert_safe(view)
        self.disk.assert_safe(self.ctx.root, o.directory_size(self.ctx.run_root))
        rss = o.current_rss_bytes()
        c.require(rss is not None and rss <= 12 * 2**30, "12 GiB aggregation RSS guard failed")
        return budget


def aggregate_cells(ctx, inputs, lock, guard):
    import numpy as np
    import pandas as pd

    metrics_root = ctx.run_root / "metrics"
    history_path = ctx.run_root / "summaries/b5_publication_recovery.json"
    history = o.read_json(history_path) if history_path.exists() else {"events": []}
    frames, metrics_frames, recovered, reused, inferred = [], [], list(history["events"]), [], []
    fits = [f for f in ctx.plan["fits"] if f["stage"] == "outer_refit"]
    c.require(len(fits) == 54, "Expected 54 frozen outer fits")
    # Reject ambiguous/unknown partials before performing any new inference.
    partials = {}
    by_id = {f["fit_id"]: f for f in fits}
    for path in sorted((metrics_root / ".partial").iterdir()):
        manifest = o.read_json(path / "evaluation_manifest.json")
        fit = by_id.get(manifest.get("fit_id"))
        c.require(
            fit is not None and fit["fit_id"] not in partials,
            "Unknown/duplicate partial metric cell",
        )
        validate_cell(path, fit, ctx.plan["plan_id"], lock["lock_hash"])
        read_validated_frames(path, fit, inputs)
        partials[fit["fit_id"]] = path
    for fit in fits:
        guard.check()
        target = metrics_root / "outer" / fit["fit_id"]
        source = partials.get(fit["fit_id"])
        if source is not None:
            origin = source.relative_to(ctx.run_root).as_posix()
            result = publish_cell(source, target, fit, ctx.plan["plan_id"], lock["lock_hash"])
            recovered.append(
                {
                    "fit_id": fit["fit_id"],
                    "source": origin,
                    "recovered_after_windows_publication_failure": True,
                    **result,
                }
            )
            o.atomic_write_json(history_path, {"schema_version": VERSION, "events": recovered})
        if target.exists():
            validate_cell(target, fit, ctx.plan["plan_id"], lock["lock_hash"])
            frame, metrics = read_validated_frames(target, fit, inputs)
            reused.append(fit["fit_id"])
        else:
            frame = infer_frame(ctx, inputs, fit)
            metrics = pd.DataFrame(metric_records(frame, fit))
            source = metrics_root / ".partial" / f"b5_{fit['sequence']}_{uuid.uuid4().hex[:8]}"
            source.mkdir()
            prediction_sha = csv_once(frame, source / "predictions.csv")
            metrics_sha = csv_once(metrics, source / "metrics.csv")
            o.atomic_write_json(
                source / "evaluation_manifest.json",
                {
                    "schema_version": "phase5b_tcn_outer_evaluation_cell_v1",
                    "fit_id": fit["fit_id"],
                    "plan_id": ctx.plan["plan_id"],
                    "family_lock_hash": lock["lock_hash"],
                    "prediction_sha256": prediction_sha,
                    "metrics_sha256": metrics_sha,
                    "plan_mutated": False,
                    "outer_scores_used_for_selection": False,
                    "final_holdout_accessed": False,
                    "inference_profile": INFERENCE_PROFILE,
                },
            )
            # This also proves persisted decimal values reproduce the metric rows.
            read_validated_frames(source, fit, inputs)
            publish_cell(source, target, fit, ctx.plan["plan_id"], lock["lock_hash"])
            inferred.append(fit["fit_id"])
        frames.append(frame)
        metrics_frames.append(metrics)
    repeat_fit = next(f for f in ctx.plan["fits"] if f["stage"] == "repeat")
    repeat_path = metrics_root / "repeat_check.json"
    repeat_binding = metrics_root / "b5_repeat_identity.json"
    if repeat_path.exists():
        binding = o.read_json(repeat_binding)
        c.require(
            binding["family_lock_hash"] == lock["lock_hash"]
            and binding["repeat_sha256"] == o.sha256_file(repeat_path),
            "Existing repeat identity differs",
        )
        repeat = o.read_json(repeat_path)
    else:
        guard.check()
        repeated = infer_frame(ctx, inputs, repeat_fit)
        primary = frames[[f["fit_id"] for f in fits].index(repeat_fit["repeat_of_fit_id"])]
        difference = np.abs(
            repeated.tcn_prediction.to_numpy(dtype=np.float32)
            - primary.tcn_prediction.to_numpy(dtype=np.float32)
        )
        repeat = {
            "schema_version": "phase5b_tcn_repeat_check_v1",
            "fit_id": repeat_fit["fit_id"],
            "repeat_of_fit_id": repeat_fit["repeat_of_fit_id"],
            "row_count": len(repeated),
            "maximum_absolute_difference": float(difference.max(initial=0.0)),
            "tolerance": ctx.protocol["training"]["same_host_prediction_atol_ugm3"],
            "pass": bool(
                np.all(difference <= ctx.protocol["training"]["same_host_prediction_atol_ugm3"])
            ),
            "outer_scores_used_for_selection": False,
        }
        json_once(repeat, repeat_path)
        json_once(
            {"family_lock_hash": lock["lock_hash"], "repeat_sha256": o.sha256_file(repeat_path)},
            repeat_binding,
        )
    c.require(repeat["pass"] and repeat["fit_id"] == repeat_fit["fit_id"], "Fixed repeat failed")
    metrics = pd.concat(metrics_frames, ignore_index=True)
    predictions = pd.concat(frames, ignore_index=True)
    aggregate = (
        metrics.groupby(["horizon_hours", "model", "region"], sort=True)[
            ["n", "mae", "rmse", "bias"]
        ]
        .mean()
        .reset_index()
    )
    hashes = {
        "outer_metrics_sha256": csv_once(metrics, metrics_root / "outer_metrics.csv"),
        "outer_predictions_sha256": csv_once(predictions, metrics_root / "outer_predictions.csv"),
        "outer_metric_summary_sha256": csv_once(
            aggregate, metrics_root / "outer_metric_summary.csv"
        ),
    }
    release = {
        "schema_version": "phase5b_tcn_outer_score_release_v1",
        "plan_id": ctx.plan["plan_id"],
        "family_lock_hash": lock["lock_hash"],
        "outer_fit_count": 54,
        "plan_mutated": False,
        "continuation_changed_by_outer_scores": False,
        "final_holdout_accessed": False,
        **hashes,
    }
    json_once(release, ctx.run_root / "locks/tcn_outer_score_release.json")
    summary = {
        "schema_version": "phase5b_p1_6b_tcn_scientific_summary_v1",
        "plan_id": ctx.plan["plan_id"],
        "family": "TCN",
        "configuration_id": "tcn_01",
        "fit_count": 91,
        "maximum_fit_epochs": 2730,
        "ledger_counts": c.counts(guard.rows),
        "family_lock_hash": lock["lock_hash"],
        "outer_scores_released_after_family_lock": True,
        "outer_fit_count_evaluated": 54,
        "plan_mutated": False,
        "final_holdout_accessed": False,
        "release_manifest": "locks/tcn_outer_score_release.json",
        "outer_metrics": "metrics/outer_metrics.csv",
        "outer_predictions": "metrics/outer_predictions.csv",
        "outer_metric_summary": "metrics/outer_metric_summary.csv",
    }
    json_once(summary, ctx.run_root / "summaries/tcn_scientific_run_summary.json")
    return {
        "recovered_partial_cells": recovered,
        "reused_outer_cells": reused,
        "new_inference_cells": inferred,
        "outer_fit_count": len(fits),
        "prediction_rows": len(predictions),
        "metric_rows": len(metrics),
        "summary_rows": len(aggregate),
        "repeat": repeat,
        "output_sha256": hashes,
    }


def recover(root: Path) -> dict:
    ctx = c.load_context(root)
    # The no-training context imports the predictor module, which imports data.
    # Install the production boundary before either import can occur.
    s.install_scientific_holdout_guard(root, ctx.legacy)
    # The shared process lease excludes the training/continuation CLI as well.
    with s.RunLease(s.process_lock_path(ctx.run_root)), forbid_training():
        meta, rows, lock = verify_complete(ctx)
        environment = s.validate_environment(root, ctx.legacy, s.probe_environment(root))
        c.require(
            o.canonical_hash(ctx.runtime(environment)) == meta["runtime_provenance_hash"],
            "Runtime differs from completed run",
        )
        protected = {
            p.relative_to(ctx.run_root).as_posix(): o.sha256_file(p)
            for area in ("checkpoints", "manifest", "ledger", "failures")
            for p in (ctx.run_root / area).rglob("*")
            if p.is_file() and not p.name.endswith(("-wal", "-shm"))
        }
        guard = ResourceSession(ctx, meta, rows)
        try:
            guard.check()
            inputs = s.certify_population(root, ctx.legacy, ctx.protocol, ctx.plan)
            result = aggregate_cells(ctx, inputs, lock, guard)
            budget = guard.check()
        finally:
            guard.persist()
        c.require(
            all(o.sha256_file(ctx.run_root / n) == h for n, h in protected.items()),
            "Training evidence changed during aggregation",
        )
        report = {
            "schema_version": VERSION,
            "project_title": ctx.legacy["project_title"],
            "generated_at_utc": o.utc_now(),
            "run_id": ctx.identity["run_id"],
            "training_counts": c.counts(rows),
            "scientific_fits_executed": 0,
            "training_executor_entered": False,
            "checkpoint_integrity_passed": 91,
            "protected_training_files_unchanged": len(protected),
            "final_holdout_accessed": False,
            "holdout_status": "sealed for scientific evaluation with a recorded byte-level access incident",
            "population_certification": inputs.audit,
            "environment": environment,
            "budget": budget,
            "source_sha256": {name: o.sha256_file(root / name) for name in SOURCE_FILES},
            "scientific_source_identity_unchanged": True,
            "inference_profile": INFERENCE_PROFILE,
            "aggregation": result,
            "verdict": "P1.6B5 TCN AGGREGATION COMPLETE",
        }
        # Preserve each recovery session, including its partial-recovery provenance.
        o.atomic_write_json(
            ctx.run_root / "summaries" / f"b5_recovery_{time.time_ns()}.json", report
        )
        o.atomic_write_json(root / REPORT, report)
        return report


def main(argv: list[str] | None = None, *, root: Path | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["aggregate-only"], default="aggregate-only")
    parser.parse_args(argv)
    report = recover(s.assert_repository_root(root or Path(__file__).resolve().parents[3]))
    print(
        json.dumps(
            {
                k: report[k]
                for k in ("run_id", "training_counts", "scientific_fits_executed", "verdict")
            },
            indent=2,
        )
    )
    return 0

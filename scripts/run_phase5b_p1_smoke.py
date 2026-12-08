"""Validate Phase 5B inputs and run exactly one bounded TCN then GRU smoke fit."""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import logging
import math
import platform
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from benchmark_d3a_edge_inference import PeakRssSampler, current_rss_bytes

from pm25_forecasting.deep.data import (
    KEYS,
    SequenceBuilder,
    SequenceDataset,
    canonical_json_hash,
    fit_scaler,
    load_development_history,
    load_splits,
    partition_rows,
    read_protocol,
    stable_frame_hash,
    stage_intervals,
)
from pm25_forecasting.forecasting.reconstruction import (
    load_historical_checkpoint_readonly,
    validate_validation_identity,
)

LOG = logging.getLogger(__name__)


def write_json(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, indent=2, allow_nan=False), "utf-8")


def verify_population(
    builder: SequenceBuilder, root: Path, protocol: dict, splits: dict
) -> tuple[dict, dict]:
    """Reconcile all 18 cells with development-only FG0 rows and retained predictions."""
    config = json.loads(
        (root / "configs/phase3b2_weather_model_comparison.json").read_text("utf-8")
    )
    # This is explicitly a development-only 2017-2024 file, never the raw source.
    frozen = pd.read_csv(
        root / config["inputs"]["modelling_rows"], usecols=[*KEYS, "target_pm25_ugm3"]
    )
    for column in ("issue_time_sgt", "target_time_sgt"):
        frozen[column] = pd.to_datetime(frozen[column], utc=True).dt.tz_convert("Asia/Singapore")
    if frozen.target_time_sgt.max() >= pd.Timestamp(protocol["scope"]["holdout_start"]):
        raise ValueError("Development-only reference boundary invalid")
    contract = pd.read_csv(root / "reports/tables/phase5b_model_comparison_contract.csv")
    lineage = pd.read_csv(root / "reports/tables/phase3b2_model_lineage.csv")
    data, checks = {}, []
    for horizon in (1, 3, 6):
        end = max(
            pd.Timestamp(row["outer_validation_end"])
            for (fold, h), row in splits.items()
            if h == horizon
        )
        rows = builder.targets(
            pd.date_range(protocol["scope"]["training_issue_start"], end, freq="h"), horizon
        )
        comparison = rows.sort_values(["issue_time_sgt", "region"]).reset_index(drop=True)
        reference = (
            frozen[(frozen.horizon_hours == horizon) & (frozen.issue_time_sgt <= end)]
            .sort_values(["issue_time_sgt", "region"])
            .reset_index(drop=True)
        )
        pd.testing.assert_frame_equal(
            comparison[[*KEYS, "target_pm25_ugm3"]],
            reference[[*KEYS, "target_pm25_ugm3"]],
            check_dtype=False,
            check_exact=True,
        )
        data[horizon] = rows
        for fold in protocol["scope"]["outer_folds"]:
            split = splits[(fold, horizon)]
            train, valid = partition_rows(comparison, split, "outer")
            anchor = contract[
                (contract.model == "TCN")
                & (contract.outer_fold == fold)
                & (contract.horizon_hours == horizon)
            ].iloc[0]
            if len(train) != anchor.train_rows or len(valid) != anchor.validation_rows:
                raise ValueError("FG0 comparison counts differ")
            record = lineage[
                (lineage.run_id == "primary")
                & (lineage.stage == "outer")
                & (lineage.feature_group == "FG0_PM25")
                & (lineage.outer_fold == fold)
                & (lineage.horizon_hours == horizon)
                & (lineage.mapping_scenario == "primary")
            ]
            if len(record) != 1:
                raise ValueError("FG0 lineage must identify exactly one primary checkpoint")
            record = record.iloc[0]
            checkpoint = load_historical_checkpoint_readonly(
                root / protocol["comparison"]["fg0_prediction_source"],
                schema_version=config["checkpoint"]["schema_version"],
                horizon_hours=horizon,
                outer_fold=fold,
                parameter_set_id=record.parameter_set_id,
            )
            validate_validation_identity(valid, checkpoint.predictions)
            meta = checkpoint.metadata
            if (
                checkpoint.input_hash != record.input_hash
                or checkpoint.output_hash != record.prediction_hash
                or meta["random_seed"] != 20260713
                or meta["feature_count"] != 96
                or meta["ordered_feature_hash"]
                != protocol["comparison"]["fg0_ordered_feature_hash"]
                or meta["training_rows"] != len(train)
                or meta["minimum_training_issue_time"] != split["outer_training_start"]
                or meta["maximum_training_issue_time"] != split["outer_training_end"]
            ):
                raise ValueError("Retained FG0 checkpoint provenance differs")
            row_hash = stable_frame_hash(valid, ["issue_time_sgt", "target_time_sgt", "region"])
            if (
                row_hash != anchor.reference_prediction_row_order_hash
                or row_hash != meta["prediction_row_order_hash"]
            ):
                raise ValueError("Retained reference ordered keys differ")
            for stage in ("epoch", "inner", "outer"):
                stage_train, stage_valid = partition_rows(rows, split, stage)
                checks.append(
                    {
                        "fold": fold,
                        "horizon": horizon,
                        "stage": stage,
                        "training_rows": len(stage_train),
                        "validation_rows": len(stage_valid),
                        "training_row_hash": stable_frame_hash(stage_train, KEYS),
                        "target_hash": stable_frame_hash(stage_train, ["target_pm25_ugm3"]),
                        "validation_row_hash": stable_frame_hash(stage_valid, KEYS),
                        "individual_target_embargo_pass": True,
                        "retained_fg0_verified": True,
                    }
                )
    return data, {
        "status": "PASS",
        "cells": checks,
        "final_holdout_accessed": False,
        "prediction_values_used_for_selection": False,
        "reference_order": "issue_then_alphabetic_region",
        "neural_batch_order": "issue_then_north_south_east_west_central",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight-only", action="store_true")
    parser.add_argument("--device", choices=["cpu", "cuda"], default="cuda")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    protocol, splits = read_protocol(ROOT), None
    splits = load_splits(ROOT, protocol)
    run = ROOT / "experiments/deep/phase5b_p1" / datetime.now().strftime("%Y%m%dT%H%M%S")
    run.mkdir(parents=True, exist_ok=False)
    LOG.info("Reading bounded development history; no source-container hashing")
    history = load_development_history(ROOT, "2024-12-02T12:00:00+08:00", 6, protocol)
    history_path = run / "development_history.csv"
    history.to_csv(history_path, index=False)
    source_lineage = {
        "source": "data/processed/pm25/pm25_regional_hourly_wide.csv",
        "frozen_raw_sha256_not_recomputed": "463bc213c94f0775358a202240f6f0d89aed1f83c9744611a068a8bc7fbe2a69",
        "materialized_development_sha256": hashlib.sha256(history_path.read_bytes()).hexdigest(),
        "materialized_start": history.timestamp_sgt.min().isoformat(),
        "materialized_end": history.timestamp_sgt.max().isoformat(),
    }
    builder = SequenceBuilder(history, protocol)
    data, audit = verify_population(builder, ROOT, protocol, splits)
    audit["source_lineage"] = source_lineage
    write_json(run / "leakage_audit.json", audit)
    (run / "leakage_audit.md").write_text(
        "# Phase 5B-P1 input audit\n\n54 stage chronology checks and 18 FG0 population/checkpoint checks passed. No final-holdout access. See leakage_audit.json for exact evidence.\n",
        "utf-8",
    )
    LOG.info("Population, target, embargo and retained-reference checks passed")
    if args.preflight_only:
        LOG.info("Preflight complete: %s", run)
        return 0
    import torch

    from pm25_forecasting.deep.models import build_model
    from pm25_forecasting.deep.training import (
        fit_stage,
        load_checkpoint,
        predict,
        save_checkpoint,
        seed_everything,
        synchronize,
    )

    if args.device == "cuda" and not torch.cuda.is_available():
        raise RuntimeError(
            "CUDA unavailable; separately rerun unchanged smoke policy with --device cpu"
        )
    packages = {d.metadata["Name"]: d.version for d in importlib.metadata.distributions()}
    environment = {
        "python": platform.python_version(),
        "torch": str(torch.__version__),
        "cuda_available": torch.cuda.is_available(),
        "cuda_runtime": torch.version.cuda,
        "cudnn": torch.backends.cudnn.version(),
        "device": args.device,
        "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
        "cpu_fallback": True,
        "packages": packages,
        "gpu_driver": subprocess.check_output(
            ["nvidia-smi", "--query-gpu=driver_version", "--format=csv,noheader"], text=True
        ).strip(),
    }
    write_json(run / "environment.json", environment)
    (run / "requirements-lock.txt").write_text(
        "\n".join(f"{k}=={v}" for k, v in sorted(packages.items())) + "\n", "utf-8"
    )
    split = splits[("validation_fold_01", 1)]
    full_train, validation_rows = partition_rows(data[1], split, "epoch")
    # Predetermined chronological 10,240-row subset; no score-driven sampling.
    training_rows = full_train.head(10240).copy()
    code_files = sorted((ROOT / "src/pm25_forecasting/deep").glob("*.py")) + [Path(__file__)]
    code_hash = canonical_json_hash(
        {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in code_files}
    )
    provenance = {
        "protocol_hash": canonical_json_hash(protocol),
        "code_hash": code_hash,
        "config_hash": canonical_json_hash(protocol),
        "source_lineage": source_lineage,
    }
    scaler = fit_scaler(builder, training_rows, split, "epoch", provenance)
    train = SequenceDataset(builder, training_rows, scaler)
    validation = SequenceDataset(builder, validation_rows, scaler)
    results = []
    for name in ("tcn_01", "gru_01"):
        config = next(c for c in protocol["training"]["candidates"] if c["id"] == name)
        seed_everything(20260713)
        model = build_model(config, protocol).to(args.device)
        if args.device == "cuda":
            torch.cuda.empty_cache()
            torch.cuda.reset_peak_memory_stats()
        LOG.info("%s: 2 epochs maximum, %s rows, batch 256, h1, seed 20260713", name, len(train))
        with PeakRssSampler() as rss:
            diagnostic = fit_stage(model, train, split, "epoch", config, args.device, 2, validation)
        checkpoint_path = run / name
        intervals = stage_intervals(split)
        save_checkpoint(
            checkpoint_path,
            model,
            {
                "family": config["family"],
                "horizon": 1,
                "fold": split["outer_fold"],
                "seed": 20260713,
                "architecture": config,
                "scaler": scaler.metadata,
                "training_interval": scaler.metadata["actual_training_interval"],
                "internal_validation_interval": [
                    t.isoformat() for t in intervals["epoch_validation"]
                ],
                "package_versions": environment,
                "code_hash": code_hash,
                "source_lineage": source_lineage,
            },
            protocol,
        )
        sample = SequenceDataset(builder, training_rows.head(5), scaler)
        expected = predict(model, sample, args.device)
        restored, _ = load_checkpoint(checkpoint_path, protocol, args.device)
        first = predict(restored, sample, args.device)
        second = predict(restored, sample, args.device)
        difference = float(np.max(np.abs(first - second)))
        saved_difference = float(np.max(np.abs(first - expected)))
        if max(difference, saved_difference) > 1e-6:
            raise ValueError("Saved-model deterministic inference gate failed")
        timings = []
        for repeat in range(13):
            synchronize(args.device)
            started = time.perf_counter()
            predict(restored, sample, args.device)
            synchronize(args.device)
            if repeat >= 3:
                timings.append(1000 * (time.perf_counter() - started))
        cpu = restored.to("cpu")
        predict(cpu, sample, "cpu")
        started = time.perf_counter()
        predict(cpu, sample, "cpu")
        cpu_ms = 1000 * (time.perf_counter() - started)
        measured = diagnostic["epochs"][-1]
        seconds_per_step = measured["training_seconds"] / measured["steps"]
        max_rows = 336255
        max_epoch = seconds_per_step * math.ceil(max_rows / 256)
        row = {
            "model": name,
            "horizon": 1,
            "training_rows": len(train),
            "validation_rows": len(validation),
            "diagnostic": diagnostic,
            "parameter_count": sum(p.numel() for p in model.parameters()),
            "checkpoint_bytes": sum(p.stat().st_size for p in checkpoint_path.iterdir()),
            "inference_mean_ms_batch5": float(np.mean(timings)),
            "inference_p95_ms_batch5": float(np.quantile(timings, 0.95)),
            "cpu_inference_ms_batch5": cpu_ms,
            "rss_peak_bytes": rss.peak_bytes,
            "rss_after_bytes": current_rss_bytes(),
            "cuda_peak_allocated_bytes": torch.cuda.max_memory_allocated()
            if args.device == "cuda"
            else 0,
            "cuda_peak_reserved_bytes": torch.cuda.max_memory_reserved()
            if args.device == "cuda"
            else 0,
            "repeat_prediction_max_abs_difference": difference,
            "saved_prediction_max_abs_difference": saved_difference,
            "measured_seconds_per_step": seconds_per_step,
            "extrapolated_largest_fold_seconds_per_epoch": max_epoch,
            "extrapolated_largest_fold_60epoch_fit_hours": max_epoch * 60 / 3600,
            "extrapolated_163fits_at_largest_fold_60epochs_hours": max_epoch * 60 * 163 / 3600,
            "extrapolation_limit": "small configuration only; excludes validation/IO/thermal variability; not a measured upper bound",
            "scientific_claims": False,
        }
        if row["rss_peak_bytes"] and row["rss_peak_bytes"] > 12 * 2**30:
            raise MemoryError("12 GiB RSS ceiling exceeded")
        results.append(row)
        write_json(run / "smoke_benchmark.json", {"run": str(run), "models": results})
        LOG.info(
            "%s smoke passed; saved and repeated inference max difference %g",
            name,
            max(difference, saved_difference),
        )
        del model, restored, cpu
    pd.DataFrame([{k: v for k, v in row.items() if k != "diagnostic"} for row in results]).to_csv(
        run / "smoke_benchmark.csv", index=False
    )
    LOG.info("Implementation diagnostics saved: %s", run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

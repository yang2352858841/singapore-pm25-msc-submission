"""Bounded fit primitives and non-pickle neural checkpoints; no search runner."""

from __future__ import annotations

import hashlib
import json
import os
import random
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import torch
from torch import nn

from pm25_forecasting.deep.data import (
    KEYS,
    SequenceDataset,
    input_schema_hash,
    stage_intervals,
)
from pm25_forecasting.deep.models import build_model
from pm25_forecasting.evaluation.phase3b2_weather_comparison import (
    canonical_json_hash,
    stable_frame_hash,
)


def seed_everything(seed: int) -> None:
    """Single-thread float32 determinism; fail on unsupported deterministic kernels."""
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False


def synchronize(device: str) -> None:
    if device.startswith("cuda"):
        torch.cuda.synchronize()


@dataclass
class EarlyStopping:
    """Earliest minimum-delta improvement on the internal tail only."""

    best: float = float("inf")
    best_epoch: int = 0
    bad_epochs: int = 0
    patience: int = 8
    min_delta: float = 0.001

    def update(self, epoch: int, macro_mae: float) -> tuple[bool, bool]:
        if not np.isfinite(macro_mae):
            raise ValueError("Nonfinite internal-validation MAE")
        improved = self.best - macro_mae > self.min_delta
        if improved:
            self.best, self.best_epoch, self.bad_epochs = macro_mae, epoch, 0
        else:
            self.bad_epochs += 1
        return improved, self.bad_epochs >= self.patience


def validate_fit_scope(
    training: SequenceDataset, validation: SequenceDataset | None, split: dict, stage: str
) -> None:
    """Outer evaluation cannot enter callbacks, scalers, or epoch selection."""
    intervals = stage_intervals(split)
    if stage not in {"epoch", "inner", "outer"}:
        raise ValueError("Unknown fit stage")
    rows = training.rows
    if not rows.issue_time_sgt.between(*intervals[f"{stage}_training"]).all():
        raise ValueError("Fit rows exceed the authorized training interval")
    if not (rows.target_time_sgt < intervals[f"{stage}_validation"][0]).all():
        raise ValueError("Training target violates the six-hour embargo")
    metadata = training.scaler.metadata
    if (
        metadata["stage"] != stage
        or metadata["fold"] != split["outer_fold"]
        or metadata["horizon"] != split["horizon_hours"]
        or metadata["training_row_hash"] != stable_frame_hash(rows, KEYS)
    ):
        raise ValueError("Scaler provenance does not match this fitting stage and cohort")
    if validation is not None:
        if stage != "epoch":
            raise ValueError("Only the internal 30-day epoch tail may control early stopping")
        if not validation.rows.issue_time_sgt.between(*intervals["epoch_validation"]).all():
            raise ValueError("Outer/inner selection validation cannot control early stopping")
        if canonical_json_hash(validation.scaler.metadata) != canonical_json_hash(metadata):
            raise ValueError("Validation must reuse training scaler without refitting")


def predict(model: nn.Module, dataset: SequenceDataset, device: str) -> np.ndarray:
    """Stateless, ordered inference with unchanged fitted statistics."""
    model.eval()
    outputs = []
    with torch.inference_mode():
        for start in range(0, len(dataset), 256):
            x, static, _ = dataset.batch(start, min(start + 256, len(dataset)))
            y = model(torch.from_numpy(x).to(device), torch.from_numpy(static).to(device))
            outputs.append(y.cpu().numpy())
    result = np.concatenate(outputs)
    if not np.isfinite(result).all():
        raise ValueError("Nonfinite prediction")
    return result


def fit_stage(
    model: nn.Module,
    training: SequenceDataset,
    split: dict,
    stage: str,
    config: dict,
    device: str,
    epochs: int,
    validation: SequenceDataset | None = None,
    *,
    protocol: dict | None = None,
    progress_callback: Callable[[dict[str, Any]], None] | None = None,
    scientific_run: bool = False,
) -> dict:
    """Fit one declared stage. The caller supplies no outer scores or scheduler.

    There is intentionally no loop over folds/configurations/seeds here. The P1
    CLI imposes a separate two-epoch/10,240-row smoke ceiling.
    """
    validate_fit_scope(training, validation, split, stage)
    epoch_cap = 60 if protocol is None else int(protocol["nested_selection"]["max_epochs"])
    if not 1 <= epochs <= epoch_cap:
        raise ValueError("Epoch count exceeds the frozen limit")
    if stage == "epoch" and validation is None:
        raise ValueError("Epoch selection requires the internal 30-day tail")
    optimizer = torch.optim.Adam(
        model.parameters(), lr=config["learning_rate"], betas=(0.9, 0.999), eps=1e-8, weight_decay=0
    )
    stopper, best_state, diagnostics = EarlyStopping(), None, []
    fit_start = time.perf_counter()
    for epoch in range(1, epochs + 1):
        model.train()
        synchronize(device)
        started = time.perf_counter()
        steps = 0
        for start in range(0, len(training), 256):
            x, static, target = training.batch(start, min(start + 256, len(training)))
            optimizer.zero_grad(set_to_none=True)
            prediction = model(torch.from_numpy(x).to(device), torch.from_numpy(static).to(device))
            loss = nn.functional.mse_loss(prediction, torch.from_numpy(target).to(device))
            if not torch.isfinite(loss):
                raise ValueError("Nonfinite training loss")
            loss.backward()
            norm = nn.utils.clip_grad_norm_(model.parameters(), 1.0, error_if_nonfinite=True)
            optimizer.step()
            steps += 1
            if progress_callback is not None:
                progress_callback(
                    {
                        "event": "batch_complete",
                        "epoch": epoch,
                        "step": steps,
                        "fit_elapsed_seconds": time.perf_counter() - fit_start,
                    }
                )
            if time.perf_counter() - fit_start > 7200:
                raise TimeoutError("Two-hour per-fit limit reached")
        synchronize(device)
        seconds = time.perf_counter() - started
        record = {
            "epoch": epoch,
            "training_seconds": seconds,
            "steps": steps,
            "last_gradient_norm": float(norm.detach().cpu()),
            "finite_loss": True,
        }
        if validation is not None:
            pred = predict(model, validation, device).reshape(-1)
            errors = np.abs(pred.astype(np.float64) - validation.rows.target_pm25_ugm3.to_numpy())
            regional = [errors[validation.region_ids == i].mean() for i in range(5)]
            improved, stop = stopper.update(epoch, float(np.mean(regional)))
            if improved:
                best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
            # No smoke accuracy values are published or used for architecture selection.
            record["internal_validation_seconds"] = time.perf_counter() - started - seconds
        else:
            stop = False
        diagnostics.append(record)
        if progress_callback is not None:
            progress_callback(
                {
                    "event": "epoch_complete",
                    "epoch": epoch,
                    "steps": steps,
                    "fit_elapsed_seconds": time.perf_counter() - fit_start,
                }
            )
        if stop:
            break
    if best_state is not None:
        model.load_state_dict(best_state)
    return {
        "epochs": diagnostics,
        "selected_epoch": stopper.best_epoch if validation else epochs,
        "internal_validation_best_macro_mae": stopper.best if validation else None,
        "elapsed_seconds": time.perf_counter() - fit_start,
        "outer_validation_used": False,
        "scientific_result": bool(scientific_run),
    }


def save_checkpoint(
    directory: Path,
    model: nn.Module,
    metadata: dict,
    protocol: dict,
    purpose: str = "DEVELOPMENT_IMPLEMENTATION_SMOKE_ONLY",
) -> dict:
    """New directory only; tensor NPZ plus JSON, never executable pickle objects."""
    required = {
        "family",
        "horizon",
        "fold",
        "seed",
        "architecture",
        "scaler",
        "training_interval",
        "internal_validation_interval",
        "package_versions",
        "code_hash",
        "source_lineage",
    }
    if not required.issubset(metadata):
        raise ValueError(f"Checkpoint metadata missing {sorted(required - metadata.keys())}")
    directory.mkdir(parents=True, exist_ok=False)
    weights = directory / "weights.npz"
    np.savez(weights, **{k: v.detach().cpu().numpy() for k, v in model.state_dict().items()})
    record = {
        **metadata,
        "format": "phase5b_tensor_npz_json_v1",
        "lookback": 168,
        "protocol_hash": canonical_json_hash(protocol),
        "input_schema_hash": input_schema_hash(protocol),
        "weights_sha256": hashlib.sha256(weights.read_bytes()).hexdigest(),
        "purpose": purpose,
    }
    (directory / "metadata.json").write_text(json.dumps(record, indent=2, allow_nan=False), "utf-8")
    return record


def load_checkpoint(directory: Path, protocol: dict, device: str = "cpu") -> tuple[nn.Module, dict]:
    """Validate schema/hash and exact tensor keys/shapes; disallow pickle loading."""
    metadata = json.loads((directory / "metadata.json").read_text("utf-8"))
    if (
        metadata["format"] != "phase5b_tensor_npz_json_v1"
        or metadata["protocol_hash"] != canonical_json_hash(protocol)
        or metadata["input_schema_hash"] != input_schema_hash(protocol)
        or metadata["lookback"] != 168
    ):
        raise ValueError("Checkpoint schema/protocol mismatch")
    weights = directory / "weights.npz"
    if hashlib.sha256(weights.read_bytes()).hexdigest() != metadata["weights_sha256"]:
        raise ValueError("Checkpoint tensor checksum mismatch")
    model = build_model(metadata["architecture"], protocol)
    expected = model.state_dict()
    with np.load(weights, allow_pickle=False) as arrays:
        if set(arrays.files) != set(expected):
            raise ValueError("Checkpoint tensor keys mismatch")
        state = {}
        for key, tensor in expected.items():
            value = arrays[key]
            if (
                value.shape != tuple(tensor.shape)
                or value.dtype != np.float32
                or not np.isfinite(value).all()
            ):
                raise ValueError("Checkpoint tensor shape/dtype/value mismatch")
            state[key] = torch.from_numpy(value.copy())
    model.load_state_dict(state, strict=True)
    return model.to(device).eval(), metadata

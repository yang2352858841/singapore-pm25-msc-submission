"""Chronological split manifest generation."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from pm25_forecasting.config import write_json


def create_chronological_splits(
    timestamps: pd.Series,
    split_config: dict[str, Any],
    max_horizon_hours: int,
) -> dict[str, Any]:
    """Create expanding-window validation folds and an untouched final holdout."""
    ordered = pd.Series(timestamps).sort_values().drop_duplicates().reset_index(drop=True)
    if ordered.empty:
        raise ValueError("Cannot create split manifest from an empty timestamp series")

    data_start = ordered.iloc[0]
    data_end = ordered.iloc[-1]
    latest_issue_time = data_end - pd.Timedelta(hours=max_horizon_hours)
    if latest_issue_time <= data_start:
        raise ValueError("Not enough history to create target-aligned splits")

    final_holdout_days = int(split_config["final_holdout_days"])
    validation_window_days = int(split_config["validation_window_days"])
    validation_step_days = int(split_config["validation_step_days"])
    requested_folds = int(split_config["validation_folds"])
    minimum_training_days = int(split_config["minimum_training_days"])

    holdout_start = latest_issue_time - pd.Timedelta(days=final_holdout_days) + pd.Timedelta(hours=1)
    holdout_end = latest_issue_time
    # Keep every validation target strictly before the first sealed holdout
    # issue time.  This creates `max_horizon_hours` embargoed issue rows
    # between validation and holdout.
    validation_end = holdout_start - pd.Timedelta(hours=max_horizon_hours + 1)
    folds_reversed: list[dict[str, str]] = []
    test_end = validation_end

    for _ in range(requested_folds):
        test_start = test_end - pd.Timedelta(days=validation_window_days) + pd.Timedelta(hours=1)
        # Use a conservative max-horizon purge for the shared manifest.  For
        # every configured h <= max_horizon_hours, the last training target is
        # strictly earlier than the first validation issue time.
        train_end = test_start - pd.Timedelta(hours=max_horizon_hours + 1)
        if train_end - data_start < pd.Timedelta(days=minimum_training_days):
            break
        folds_reversed.append(
            {
                "train_start": data_start.isoformat(),
                "train_end": train_end.isoformat(),
                "test_start": test_start.isoformat(),
                "test_end": test_end.isoformat(),
            }
        )
        test_end = test_end - pd.Timedelta(days=validation_step_days)

    folds = list(reversed(folds_reversed))
    for idx, fold in enumerate(folds, start=1):
        fold["split_id"] = f"validation_fold_{idx:02d}"
        fold["split_role"] = "validation"

    if not folds:
        raise ValueError("No validation folds could be created with the configured split policy")

    manifest = {
        "split_version": "phase2_chronological_v2_horizon_purged",
        "policy": split_config,
        "purge_policy": {
            "strict_inequality": "max(training target_time) < min(validation issue_time)",
            "training_to_validation_embargo_issue_rows": max_horizon_hours,
            "validation_to_holdout_embargo_issue_rows": max_horizon_hours,
            "note": "A shared max-horizon purge is conservative for shorter horizons.",
        },
        "data_start": data_start.isoformat(),
        "data_end": data_end.isoformat(),
        "latest_issue_time_with_all_configured_horizons": latest_issue_time.isoformat(),
        "max_horizon_hours": max_horizon_hours,
        "validation_folds": folds,
        "final_holdout": {
            "split_id": "final_holdout",
            "split_role": "final_holdout",
            "start": holdout_start.isoformat(),
            "end": holdout_end.isoformat(),
            "evaluated_in_phase2": bool(split_config.get("evaluate_final_holdout", False)),
            "note": "Reserved for later final evaluation; not used for Phase 2 baseline result claims.",
        },
    }
    return manifest


def write_split_manifest(manifest: dict[str, Any], output_path: Path) -> None:
    """Write the chronological split manifest."""
    write_json(output_path, manifest)


def assert_split_integrity(manifest: dict[str, Any]) -> None:
    """Raise if split chronology is invalid."""
    previous_test_end = None
    for fold in manifest["validation_folds"]:
        train_start = pd.Timestamp(fold["train_start"])
        train_end = pd.Timestamp(fold["train_end"])
        test_start = pd.Timestamp(fold["test_start"])
        test_end = pd.Timestamp(fold["test_end"])
        max_horizon = int(manifest["max_horizon_hours"])
        if not train_start < train_end < test_start <= test_end:
            raise ValueError(f"Invalid chronological order in {fold['split_id']}")
        if not train_end + pd.Timedelta(hours=max_horizon) < test_start:
            raise ValueError(
                f"Training targets can reach validation issue times in {fold['split_id']}"
            )
        if previous_test_end is not None and not previous_test_end < test_start:
            raise ValueError("Validation folds overlap or are not chronological")
        previous_test_end = test_end

    holdout = manifest["final_holdout"]
    holdout_start = pd.Timestamp(holdout["start"])
    if previous_test_end is not None and not previous_test_end < holdout_start:
        raise ValueError("Validation period overlaps final holdout")
    if previous_test_end is not None and not (
        previous_test_end + pd.Timedelta(hours=int(manifest["max_horizon_hours"]))
        < holdout_start
    ):
        raise ValueError("Validation targets can reach the sealed final holdout")

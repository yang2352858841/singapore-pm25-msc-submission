"""Fail-closed helpers for reconstructing frozen strict-replay model artefacts."""

from __future__ import annotations

import hashlib
import io
import json
import sqlite3
import zlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

CHECKPOINT_PREDICTION_COLUMNS = (
    "issue_time_sgt",
    "target_time_sgt",
    "region",
    "target_pm25_ugm3",
    "prediction",
)
IDENTITY_COLUMNS = (
    "issue_time_sgt",
    "target_time_sgt",
    "region",
    "target_pm25_ugm3",
)


@dataclass(frozen=True)
class HistoricalCheckpoint:
    """One hash-validated, read-only Phase 3.3B-2 checkpoint record."""

    identifier: str
    input_hash: str
    output_hash: str
    metrics: list[dict[str, Any]]
    metadata: dict[str, Any]
    predictions: pd.DataFrame


def sha256_bytes(payload: bytes) -> str:
    """Return the SHA-256 digest of a byte payload."""
    return hashlib.sha256(payload).hexdigest()


def load_historical_checkpoint_readonly(
    database_path: Path,
    *,
    schema_version: str,
    horizon_hours: int,
    outer_fold: str,
    parameter_set_id: str,
) -> HistoricalCheckpoint:
    """Load one completed FG0 outer checkpoint without permitting database writes."""
    if not database_path.is_file():
        raise FileNotFoundError(f"Historical checkpoint database is missing: {database_path}")
    identifier = (
        "primary|outer|FG0_PM25|"
        f"h{horizon_hours}|{outer_fold}|{parameter_set_id}|primary"
    )
    uri = f"file:{database_path.resolve().as_posix()}?mode=ro&immutable=1"
    connection = sqlite3.connect(uri, uri=True)
    try:
        rows = connection.execute(
            """
            SELECT schema_version, input_hash, output_hash, metrics_json,
                   metadata_json, predictions_zlib, completion_status
            FROM completed_fits
            WHERE run_id='primary' AND stage='outer'
              AND feature_group='FG0_PM25' AND horizon_hours=?
              AND outer_fold=? AND parameter_set_id=? AND mapping_scenario='primary'
            """,
            (horizon_hours, outer_fold, parameter_set_id),
        ).fetchall()
    finally:
        connection.close()
    if len(rows) != 1:
        raise ValueError(f"Expected exactly one historical checkpoint for {identifier}")
    stored_schema, input_hash, output_hash, metrics_json, metadata_json, blob, status = rows[0]
    if stored_schema != schema_version or status != "complete":
        raise ValueError(f"Historical checkpoint state is invalid for {identifier}")
    payload = zlib.decompress(blob)
    if sha256_bytes(payload) != output_hash:
        raise ValueError(f"Historical checkpoint prediction hash failed for {identifier}")
    predictions = pd.read_csv(io.BytesIO(payload))
    if tuple(predictions.columns) != CHECKPOINT_PREDICTION_COLUMNS:
        raise ValueError(f"Historical checkpoint schema changed for {identifier}")
    for column in ("issue_time_sgt", "target_time_sgt"):
        predictions[column] = pd.to_datetime(predictions[column], utc=True).dt.tz_convert(
            "Asia/Singapore"
        )
    metadata = json.loads(metadata_json)
    if metadata.get("input_hash") != input_hash:
        raise ValueError(f"Historical checkpoint metadata input hash failed for {identifier}")
    return HistoricalCheckpoint(
        identifier=identifier,
        input_hash=str(input_hash),
        output_hash=str(output_hash),
        metrics=json.loads(metrics_json),
        metadata=metadata,
        predictions=predictions,
    )


def validate_validation_identity(
    validation: pd.DataFrame, historical: pd.DataFrame
) -> dict[str, Any]:
    """Require exact original validation keys, targets, ordering, and row count."""
    expected = validation[list(IDENTITY_COLUMNS)].reset_index(drop=True)
    recorded = historical[list(IDENTITY_COLUMNS)].reset_index(drop=True)
    identical = expected.equals(recorded)
    result = {
        "row_count": int(len(expected)),
        "historical_row_count": int(len(recorded)),
        "keys_targets_and_order_identical": bool(identical),
    }
    if not identical:
        raise ValueError("Reconstructed validation population differs from historical checkpoint")
    return result


def compare_predictions(
    recreated: np.ndarray, historical: np.ndarray, tolerance: float
) -> dict[str, Any]:
    """Compare predictions using exact equality and a predeclared strict tolerance."""
    recreated_values = np.asarray(recreated, dtype=np.float64)
    historical_values = np.asarray(historical, dtype=np.float64)
    if recreated_values.shape != historical_values.shape:
        raise ValueError("Prediction shapes differ")
    if not np.isfinite(recreated_values).all() or not np.isfinite(historical_values).all():
        raise ValueError("Prediction comparison contains non-finite values")
    difference = np.abs(recreated_values - historical_values)
    differing = difference != 0.0
    outside = difference > tolerance
    return {
        "row_count": int(len(difference)),
        "exactly_equal": bool(np.array_equal(recreated_values, historical_values)),
        "differing_row_count": int(np.count_nonzero(differing)),
        "maximum_absolute_difference": float(difference.max(initial=0.0)),
        "mean_absolute_difference": float(difference.mean() if len(difference) else 0.0),
        "tolerance": float(tolerance),
        "rows_exceeding_tolerance": int(np.count_nonzero(outside)),
        "all_rows_pass": bool(not np.any(outside)),
    }


def compare_metric_rows(
    recreated: list[dict[str, Any]],
    historical: list[dict[str, Any]],
    tolerance: float,
) -> dict[str, Any]:
    """Compare the frozen regional and macro MAE/RMSE definitions."""
    recreated_by_region = {str(row["region"]): row for row in recreated}
    historical_by_region = {str(row["region"]): row for row in historical}
    if recreated_by_region.keys() != historical_by_region.keys():
        raise ValueError("Metric regions differ")
    comparisons = []
    for region in recreated_by_region:
        current = recreated_by_region[region]
        frozen = historical_by_region[region]
        if int(current["n"]) != int(frozen["n"]):
            raise ValueError(f"Metric support differs for {region}")
        comparisons.append(
            {
                "region": region,
                "n": int(current["n"]),
                "recreated_mae": float(current["mae"]),
                "historical_mae": float(frozen["mae"]),
                "mae_absolute_difference": abs(float(current["mae"]) - float(frozen["mae"])),
                "recreated_rmse": float(current["rmse"]),
                "historical_rmse": float(frozen["rmse"]),
                "rmse_absolute_difference": abs(
                    float(current["rmse"]) - float(frozen["rmse"])
                ),
            }
        )
    maximum = max(
        max(row["mae_absolute_difference"], row["rmse_absolute_difference"])
        for row in comparisons
    )
    differing = sum(
        row["mae_absolute_difference"] != 0.0 or row["rmse_absolute_difference"] != 0.0
        for row in comparisons
    )
    return {
        "tolerance": float(tolerance),
        "maximum_absolute_difference": float(maximum),
        "differing_metric_row_count": int(differing),
        "all_metrics_pass": bool(maximum <= tolerance),
        "rows": comparisons,
    }


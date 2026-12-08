"""Nested rolling weather-feature comparison for Phase 3.3B-2.

The module consumes only the frozen Phase 3.3B-1 development artefacts.  It
keeps target rows common across feature groups, performs parameter selection
inside each outer training window, and stores every completed fit in a
transactional SQLite checkpoint database.
"""

from __future__ import annotations

import hashlib
import io
import json
import sqlite3
import time
import zlib
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from pm25_forecasting.evaluation.metrics import forecast_skill, mae, rmse
from pm25_forecasting.features.weather_features import (
    _region_table_from_variable,
    aggregate_numeric_region_hours,
    aggregate_wind_region_hours,
    canonical_feature_list_hash,
)
from pm25_forecasting.models.xgboost_validation import build_xgboost_model

EXECUTABLE_GROUPS = (
    "FG0_PM25",
    "FG_FLAGS_ONLY",
    "FG_TEMP_HUMIDITY",
    "FG_WIND",
    "FG_ALL_APPROVED_WEATHER",
)
WEATHER_CANDIDATES = (
    "FG_TEMP_HUMIDITY",
    "FG_WIND",
    "FG_ALL_APPROVED_WEATHER",
)
REGIONS = ("north", "south", "east", "west", "central")
TIMESTAMP_COLUMNS = ("issue_time_sgt", "target_time_sgt")
PREDICTION_COLUMNS = (
    "issue_time_sgt",
    "target_time_sgt",
    "region",
    "target_pm25_ugm3",
    "prediction",
)


def sha256_file(path: Path) -> str:
    """Return a streaming SHA-256 digest."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical_json_hash(payload: Any) -> str:
    """Hash JSON-compatible data with deterministic compact encoding."""
    text = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def stable_frame_hash(frame: pd.DataFrame, columns: list[str]) -> str:
    """Hash ordered columns and pandas' deterministic row hashes."""
    digest = hashlib.sha256()
    digest.update(json.dumps(columns, separators=(",", ":")).encode("utf-8"))
    row_hashes = pd.util.hash_pandas_object(frame[columns], index=False).to_numpy(
        dtype="uint64", copy=False
    )
    digest.update(row_hashes.tobytes())
    return digest.hexdigest()


def _as_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() == "true"


def _split_feature_names(value: Any) -> list[str]:
    if pd.isna(value) or not str(value).strip():
        return []
    return [item for item in str(value).split(";") if item]


def validate_frozen_controls(root: Path, config: dict[str, Any]) -> dict[str, Any]:
    """Fail closed if any frozen Phase 3.3B-1 invariant has changed."""
    controls = config["frozen_controls"]
    scope = config["scope"]
    checks: dict[str, Any] = {}

    raw_hash = sha256_file(root / controls["raw_pm25_path"])
    checks["raw_pm25_sha256"] = raw_hash
    checks["raw_pm25_sha256_pass"] = raw_hash == controls["raw_pm25_sha256"]

    source_manifest_path = root / controls["phase3_feature_manifest"]
    source_hash = sha256_file(source_manifest_path)
    checks["phase3_feature_manifest_sha256"] = source_hash
    checks["phase3_feature_manifest_sha256_pass"] = (
        source_hash == controls["phase3_feature_manifest_sha256"]
    )
    source_manifest = json.loads(source_manifest_path.read_text(encoding="utf-8"))
    fg0_names = list(source_manifest["feature_groups"]["D"]["cyclical"])
    checks["fg0_feature_count"] = len(fg0_names)
    checks["fg0_feature_count_pass"] = len(fg0_names) == controls["fg0_feature_count"]
    checks["fg0_ordered_feature_hash"] = canonical_feature_list_hash(fg0_names)
    checks["fg0_ordered_feature_hash_pass"] = (
        checks["fg0_ordered_feature_hash"] == controls["fg0_ordered_feature_hash"]
    )

    phase3b1 = json.loads((root / controls["phase3b1_manifest"]).read_text(encoding="utf-8"))
    checks["common_period_pass"] = phase3b1["common_period"] == {
        "start": scope["common_period_start"],
        "end": scope["common_period_end"],
    }
    checks["outer_folds_pass"] = phase3b1["approved_outer_folds"] == scope[
        "approved_outer_folds"
    ]
    checks["scenario_b_pass"] = phase3b1["pm25_reference"]["scenario_b_definition"] == (
        "issue_time=t; newest PM2.5 observation=y(t-1); target_time=t+h"
    )
    checks["weather_timing_pass"] = (
        phase3b1["weather_timing"]["rule_id"] == controls["weather_timing_rule"]
    )
    checks["holdout_sealed_pass"] = not phase3b1["final_holdout_evaluated"] and not phase3b1[
        "final_holdout_values_requested"
    ]
    checks["weather_holdout_ineligible_pass"] = not phase3b1[
        "final_weather_holdout_evaluation_eligible"
    ]
    checks["rainfall_excluded_pass"] = not config["scope"][
        "rainfall_prediction_feature_allowed"
    ]

    nested = json.loads((root / controls["nested_split_manifest"]).read_text(encoding="utf-8"))
    checks["split_version_pass"] = (
        nested["source_split_version"] == controls["split_version"]
    )
    checks["nested_outer_folds_pass"] = nested["approved_outer_folds"] == scope[
        "approved_outer_folds"
    ]
    checks["six_outer_folds_pass"] = len(nested["approved_outer_folds"]) == 6
    checks["nested_90_day_pass"] = nested["inner_validation_days"] == 90
    checks["nested_730_day_pass"] = nested["minimum_inner_training_days"] == 730
    checks["nested_embargo_pass"] = nested["shared_embargo_hours"] == 6 and all(
        row["inner_embargo_pass"] and row["outer_embargo_pass"]
        for row in nested["splits"]
    )
    checks["outer_selection_excluded_pass"] = not nested[
        "outer_validation_used_for_selection"
    ] and all(not row["outer_validation_used_for_parameter_selection"] for row in nested["splits"])
    checks["parameter_sets_pass"] = nested["parameter_set_ids"] == config["model"][
        "parameter_set_ids"
    ]

    spec = pd.read_csv(root / controls["feature_group_spec"])
    found_groups = set(spec["feature_group_id"])
    checks["feature_groups_pass"] = found_groups == set(config["feature_groups"])
    rain = spec.loc[spec["feature_group_id"] == "FG_RAIN_DOC_ONLY"].iloc[0]
    checks["rain_non_executable_pass"] = not _as_bool(rain["executable"])
    inventory = pd.read_csv(root / controls["feature_inventory"])
    rain_inventory = inventory[inventory["variable"].astype(str).str.contains("rain", case=False)]
    checks["rain_absent_from_executable_inventory_pass"] = rain_inventory.empty or bool(
        (~rain_inventory["executable"].map(_as_bool)).all()
        and (~rain_inventory["model_value_feature"].map(_as_bool)).all()
    )

    flags = _split_feature_names(
        spec.loc[spec["feature_group_id"] == "FG_FLAGS_ONLY", "weather_features"].iloc[0]
    )
    forbidden_tokens = ("latest_completed_hour", "_deg_c", "_pct", "_knots", "_sin", "_cos", "resultant")
    checks["flags_only_contains_no_measurements_pass"] = bool(flags) and not any(
        token in name for name in flags for token in forbidden_tokens
    )
    checks["flags_only_feature_count"] = len(flags)

    failed = sorted(
        name for name, value in checks.items() if name.endswith("_pass") and not bool(value)
    )
    checks["status"] = "PASS" if not failed else "FAIL"
    checks["failed_checks"] = failed
    checks["fg0_feature_names"] = fg0_names
    if failed:
        raise ValueError(f"Frozen Phase 3.3B-2 preflight failed: {failed}")
    return checks


def feature_groups_from_frozen_spec(
    root: Path, config: dict[str, Any], fg0_names: list[str]
) -> dict[str, list[str]]:
    """Return exact executable matrices without changing Phase 3.3B-1 definitions."""
    spec = pd.read_csv(root / config["frozen_controls"]["feature_group_spec"])
    additions = {
        str(row.feature_group_id): _split_feature_names(row.weather_features)
        for row in spec.itertuples(index=False)
    }
    groups: dict[str, list[str]] = {}
    for group in EXECUTABLE_GROUPS:
        include_reference = config["feature_groups"][group]["include_pm25_reference"]
        groups[group] = ([*fg0_names] if include_reference else []) + additions[group]
    if len(groups["FG0_PM25"]) != 96:
        raise ValueError("FG0_PM25 is not the frozen 96-predictor reference")
    if any("rain" in name.lower() for names in groups.values() for name in names):
        raise ValueError("Rainfall entered an executable feature matrix")
    return groups


def load_frozen_input_tables(
    root: Path, config: dict[str, Any], groups: dict[str, list[str]]
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load only audited Phase 3.3B-1 columns, never raw weather or holdout rows."""
    reference_path = root / config["inputs"]["pm25_reference_features"]
    modelling_path = root / config["inputs"]["modelling_rows"]
    reference_columns = ["issue_time_sgt", "region", *groups["FG0_PM25"]]
    weather_columns = sorted(
        {name for group in groups.values() for name in group if name.startswith("weather_")}
    )
    lineage_columns = []
    for variable in ("air_temperature", "relative_humidity", "wind_speed", "wind_direction"):
        prefix = f"weather_{variable}"
        lineage_columns.extend(
            [
                f"{prefix}_hour_end",
                f"{prefix}_latest_native_observation_time",
                f"{prefix}_latest_usable_update_time",
            ]
        )
    modelling_columns = [
        "issue_time_sgt",
        "target_time_sgt",
        "region",
        "horizon_hours",
        "target_pm25_ugm3",
        "issue_quality_flag",
        "target_quality_flag",
        "weather_timing_rule",
        "weather_mapping_version",
        "feature_version",
        "split_version",
        *weather_columns,
        *lineage_columns,
    ]
    reference = pd.read_csv(reference_path, usecols=reference_columns, low_memory=False)
    modelling = pd.read_csv(modelling_path, usecols=modelling_columns, low_memory=False)
    reference["issue_time_sgt"] = pd.to_datetime(reference["issue_time_sgt"], utc=True).dt.tz_convert(
        "Asia/Singapore"
    )
    for column in ("issue_time_sgt", "target_time_sgt", *lineage_columns):
        modelling[column] = pd.to_datetime(modelling[column], utc=True, errors="coerce").dt.tz_convert(
            "Asia/Singapore"
        )
    reference = reference.sort_values(["issue_time_sgt", "region"], ignore_index=True)
    modelling = modelling.sort_values(
        ["horizon_hours", "issue_time_sgt", "region"], ignore_index=True
    )
    if reference.duplicated(["issue_time_sgt", "region"]).any():
        raise ValueError("PM2.5 reference contains duplicate issue-time/region keys")
    if modelling.duplicated(
        ["issue_time_sgt", "target_time_sgt", "region", "horizon_hours"]
    ).any():
        raise ValueError("Modelling rows contain duplicate target keys")
    if set(modelling["horizon_hours"].unique()) != set(config["scope"]["horizons_hours"]):
        raise ValueError("Modelling rows do not contain exactly the frozen horizons")
    if set(modelling["region"].unique()) != set(config["scope"]["regions"]):
        raise ValueError("Modelling rows do not contain exactly the frozen regions")
    if set(modelling["weather_timing_rule"].dropna().unique()) != {
        config["frozen_controls"]["weather_timing_rule"]
    }:
        raise ValueError("Weather timing rule changed in the modelling rows")
    return reference, modelling


def horizon_dataset(
    reference: pd.DataFrame, modelling: pd.DataFrame, horizon: int
) -> pd.DataFrame:
    """Join one horizon's fixed target rows to the frozen PM2.5 reference."""
    target_rows = modelling[modelling["horizon_hours"] == horizon].copy()
    dataset = target_rows.merge(
        reference,
        on=["issue_time_sgt", "region"],
        how="left",
        validate="many_to_one",
    )
    dataset = dataset.sort_values(["issue_time_sgt", "region"], ignore_index=True)
    if dataset["target_pm25_ugm3"].isna().any():
        raise ValueError("Frozen modelling table unexpectedly contains missing targets")
    return dataset


def create_model_input_manifest(
    reference: pd.DataFrame,
    modelling: pd.DataFrame,
    groups: dict[str, list[str]],
    config: dict[str, Any],
) -> dict[str, Any]:
    """Prove identical row membership and lock every executable matrix."""
    records: list[dict[str, Any]] = []
    row_hash_by_horizon: dict[str, str] = {}
    target_hash_by_horizon: dict[str, str] = {}
    for horizon in config["scope"]["horizons_hours"]:
        dataset = horizon_dataset(reference, modelling, int(horizon))
        key_columns = ["issue_time_sgt", "target_time_sgt", "region", "horizon_hours"]
        row_hash = stable_frame_hash(dataset, key_columns)
        target_hash = stable_frame_hash(dataset, [*key_columns, "target_pm25_ugm3"])
        row_hash_by_horizon[str(horizon)] = row_hash
        target_hash_by_horizon[str(horizon)] = target_hash
        for group, features in groups.items():
            if any(name not in dataset.columns for name in features):
                missing = [name for name in features if name not in dataset.columns]
                raise ValueError(f"{group} lacks frozen features: {missing}")
            matrix_hash = stable_frame_hash(dataset, [*key_columns, *features])
            records.append(
                {
                    "feature_group": group,
                    "horizon_hours": int(horizon),
                    "ordered_feature_names": features,
                    "feature_count": len(features),
                    "matrix_row_count": int(len(dataset)),
                    "minimum_issue_time": dataset["issue_time_sgt"].min().isoformat(),
                    "maximum_issue_time": dataset["issue_time_sgt"].max().isoformat(),
                    "minimum_target_time": dataset["target_time_sgt"].min().isoformat(),
                    "maximum_target_time": dataset["target_time_sgt"].max().isoformat(),
                    "regions": sorted(dataset["region"].unique().tolist()),
                    "folds": config["scope"]["approved_outer_folds"],
                    "matrix_checksum": matrix_hash,
                    "row_checksum": row_hash,
                    "target_checksum": target_hash,
                    "checksum_algorithm": "sha256(column-json + pandas-hash-pandas-object-u64)",
                }
            )
    for horizon in row_hash_by_horizon:
        matches = [
            row for row in records if str(row["horizon_hours"]) == horizon
        ]
        if len({row["row_checksum"] for row in matches}) != 1 or len(
            {row["target_checksum"] for row in matches}
        ) != 1:
            raise ValueError("Feature groups do not share identical target rows")
    return {
        "manifest_version": "phase3b2_model_input_manifest_v1",
        "source_feature_version": "phase3b1_weather_features_v1",
        "split_version": config["frozen_controls"]["split_version"],
        "common_period": {
            "start": config["scope"]["common_period_start"],
            "end": config["scope"]["common_period_end"],
        },
        "groups_share_identical_rows": True,
        "weather_missingness_changes_target_rows": False,
        "final_holdout_loaded": False,
        "rainfall_in_any_matrix": False,
        "row_hash_by_horizon": row_hash_by_horizon,
        "target_hash_by_horizon": target_hash_by_horizon,
        "matrices": records,
    }


def nested_split_lookup(nested_manifest: dict[str, Any]) -> dict[tuple[str, int], dict[str, Any]]:
    """Index and validate the frozen fold/horizon split definitions."""
    lookup = {
        (str(row["outer_fold"]), int(row["horizon_hours"])): row
        for row in nested_manifest["splits"]
    }
    expected = {
        (fold, int(horizon))
        for fold in nested_manifest["approved_outer_folds"]
        for horizon in nested_manifest["horizons_hours"]
    }
    if set(lookup) != expected:
        raise ValueError("Nested split manifest lacks an authorised fold/horizon pair")
    return lookup


def split_training_validation(
    dataset: pd.DataFrame, split: dict[str, Any], stage: str
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Slice either the frozen inner or outer window and enforce its embargo."""
    if stage == "inner":
        train_start = pd.Timestamp(split["inner_training_start"])
        train_end = pd.Timestamp(split["inner_training_end"])
        validation_start = pd.Timestamp(split["inner_validation_start"])
        validation_end = pd.Timestamp(split["inner_validation_end"])
    elif stage in {"outer", "outer_repro", "mapping_sensitivity"}:
        train_start = pd.Timestamp(split["outer_training_start"])
        train_end = pd.Timestamp(split["outer_training_end"])
        validation_start = pd.Timestamp(split["outer_validation_start"])
        validation_end = pd.Timestamp(split["outer_validation_end"])
    else:
        raise ValueError(f"Unknown model stage: {stage}")
    training = dataset[
        (dataset["issue_time_sgt"] >= train_start)
        & (dataset["issue_time_sgt"] <= train_end)
    ].copy()
    validation = dataset[
        (dataset["issue_time_sgt"] >= validation_start)
        & (dataset["issue_time_sgt"] <= validation_end)
    ].copy()
    if training.empty or validation.empty:
        raise ValueError(f"Empty {stage} training or validation window")
    if not (training["target_time_sgt"] < validation_start).all():
        raise ValueError(f"{stage} target-time embargo failed")
    if validation["target_time_sgt"].min() <= validation["issue_time_sgt"].min():
        raise ValueError("Direct target alignment failed")
    return training, validation


def deterministic_select(
    rows: Iterable[dict[str, Any]], declared_order: list[str]
) -> dict[str, Any]:
    """Select by MAE, RMSE, then frozen declared configuration order."""
    order = {name: index for index, name in enumerate(declared_order)}
    candidates = list(rows)
    if {str(row["parameter_set_id"]) for row in candidates} != set(declared_order):
        raise ValueError("Parameter selection did not receive exactly the frozen configurations")
    return min(
        candidates,
        key=lambda row: (
            float(row["macro_mae"]),
            float(row["macro_rmse"]),
            order[str(row["parameter_set_id"])],
        ),
    )


def prediction_metrics(predictions: pd.DataFrame) -> list[dict[str, Any]]:
    """Compute five regional rows plus an equal-region macro row."""
    rows: list[dict[str, Any]] = []
    for region in REGIONS:
        frame = predictions[predictions["region"] == region]
        if frame.empty:
            raise ValueError(f"No validation predictions for {region}")
        rows.append(
            {
                "region": region,
                "n": int(len(frame)),
                "mae": mae(frame["target_pm25_ugm3"], frame["prediction"]),
                "rmse": rmse(frame["target_pm25_ugm3"], frame["prediction"]),
            }
        )
    rows.append(
        {
            "region": "macro",
            "n": int(len(predictions)),
            "mae": float(np.mean([row["mae"] for row in rows])),
            "rmse": float(np.mean([row["rmse"] for row in rows])),
        }
    )
    return rows


def _prediction_bytes(frame: pd.DataFrame) -> bytes:
    serial = frame[list(PREDICTION_COLUMNS)].copy()
    for column in TIMESTAMP_COLUMNS:
        serial[column] = serial[column].map(lambda value: value.isoformat())
    return serial.to_csv(index=False, lineterminator="\n").encode("utf-8")


def _prediction_frame(payload: bytes) -> pd.DataFrame:
    frame = pd.read_csv(io.BytesIO(payload))
    for column in TIMESTAMP_COLUMNS:
        frame[column] = pd.to_datetime(frame[column], utc=True).dt.tz_convert("Asia/Singapore")
    return frame


@dataclass(frozen=True)
class CheckpointKey:
    """Unique unit of resumable model work."""

    run_id: str
    stage: str
    feature_group: str
    horizon_hours: int
    outer_fold: str
    parameter_set_id: str
    mapping_scenario: str = "primary"


class CheckpointStore:
    """Transactional SQLite store for validated fit outputs and predictions."""

    def __init__(self, path: Path, schema_version: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self.schema_version = schema_version
        self.connection = sqlite3.connect(path)
        self.connection.execute("PRAGMA journal_mode=WAL")
        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS completed_fits (
                run_id TEXT NOT NULL,
                stage TEXT NOT NULL,
                feature_group TEXT NOT NULL,
                horizon_hours INTEGER NOT NULL,
                outer_fold TEXT NOT NULL,
                parameter_set_id TEXT NOT NULL,
                mapping_scenario TEXT NOT NULL,
                schema_version TEXT NOT NULL,
                input_hash TEXT NOT NULL,
                output_hash TEXT NOT NULL,
                metrics_json TEXT NOT NULL,
                metadata_json TEXT NOT NULL,
                predictions_zlib BLOB NOT NULL,
                completion_status TEXT NOT NULL,
                PRIMARY KEY (
                    run_id, stage, feature_group, horizon_hours, outer_fold,
                    parameter_set_id, mapping_scenario
                )
            )
            """
        )
        self.connection.commit()

    def close(self) -> None:
        self.connection.close()

    def load(self, key: CheckpointKey, input_hash: str) -> dict[str, Any] | None:
        row = self.connection.execute(
            """
            SELECT schema_version, input_hash, output_hash, metrics_json,
                   metadata_json, predictions_zlib, completion_status
            FROM completed_fits
            WHERE run_id=? AND stage=? AND feature_group=? AND horizon_hours=?
              AND outer_fold=? AND parameter_set_id=? AND mapping_scenario=?
            """,
            (
                key.run_id,
                key.stage,
                key.feature_group,
                key.horizon_hours,
                key.outer_fold,
                key.parameter_set_id,
                key.mapping_scenario,
            ),
        ).fetchone()
        if row is None:
            return None
        schema_version, stored_input, output_hash, metrics_json, metadata_json, blob, status = row
        if schema_version != self.schema_version or status != "complete":
            raise ValueError(f"Invalid existing checkpoint state for {key}")
        if stored_input != input_hash:
            raise ValueError(f"Checkpoint input changed for {key}; refusing silent overwrite")
        raw = zlib.decompress(blob)
        if hashlib.sha256(raw).hexdigest() != output_hash:
            raise ValueError(f"Checkpoint output hash failed for {key}")
        return {
            "predictions": _prediction_frame(raw),
            "metrics": json.loads(metrics_json),
            "metadata": json.loads(metadata_json),
            "output_hash": output_hash,
            "checkpoint_reused": True,
        }

    def save(
        self,
        key: CheckpointKey,
        input_hash: str,
        predictions: pd.DataFrame,
        metrics: list[dict[str, Any]],
        metadata: dict[str, Any],
    ) -> dict[str, Any]:
        raw = _prediction_bytes(predictions)
        output_hash = hashlib.sha256(raw).hexdigest()
        blob = zlib.compress(raw, level=9)
        with self.connection:
            self.connection.execute(
                """
                INSERT INTO completed_fits (
                    run_id, stage, feature_group, horizon_hours, outer_fold,
                    parameter_set_id, mapping_scenario, schema_version,
                    input_hash, output_hash, metrics_json, metadata_json,
                    predictions_zlib, completion_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'complete')
                """,
                (
                    key.run_id,
                    key.stage,
                    key.feature_group,
                    key.horizon_hours,
                    key.outer_fold,
                    key.parameter_set_id,
                    key.mapping_scenario,
                    self.schema_version,
                    input_hash,
                    output_hash,
                    json.dumps(metrics, sort_keys=True, separators=(",", ":")),
                    json.dumps(metadata, sort_keys=True, separators=(",", ":")),
                    blob,
                ),
            )
        return {
            "predictions": predictions,
            "metrics": metrics,
            "metadata": metadata,
            "output_hash": output_hash,
            "checkpoint_reused": False,
        }

    def completed_count(self) -> int:
        return int(self.connection.execute("SELECT COUNT(*) FROM completed_fits").fetchone()[0])

    def lineage_frame(self) -> pd.DataFrame:
        """Export every completed checkpoint as machine-readable model lineage."""
        rows = self.connection.execute(
            """
            SELECT run_id, stage, feature_group, horizon_hours, outer_fold,
                   parameter_set_id, mapping_scenario, input_hash, output_hash,
                   metadata_json, completion_status
            FROM completed_fits
            ORDER BY run_id, stage, feature_group, horizon_hours, outer_fold,
                     parameter_set_id, mapping_scenario
            """
        ).fetchall()
        records = []
        for row in rows:
            metadata = json.loads(row[9])
            records.append(
                {
                    "run_id": row[0],
                    "stage": row[1],
                    "feature_group": row[2],
                    "horizon_hours": row[3],
                    "outer_fold": row[4],
                    "parameter_set_id": row[5],
                    "mapping_scenario": row[6],
                    "input_hash": row[7],
                    "prediction_hash": row[8],
                    "booster_sha256": metadata.get("booster_sha256", ""),
                    "prediction_row_order_hash": metadata.get(
                        "prediction_row_order_hash", ""
                    ),
                    "training_rows": metadata.get("training_rows", 0),
                    "validation_rows": metadata.get("validation_rows", 0),
                    "training_seconds": metadata.get("training_seconds", 0.0),
                    "completion_status": row[10],
                }
            )
        return pd.DataFrame(records)


def combination_input_hash(
    matrix_checksum: str,
    split: dict[str, Any],
    stage: str,
    parameter_set: dict[str, Any],
    mapping_scenario: str,
) -> str:
    """Bind a checkpoint to its matrix, split, parameters and mapping."""
    return canonical_json_hash(
        {
            "matrix_checksum": matrix_checksum,
            "split": split,
            "stage": stage,
            "parameter_set": parameter_set,
            "mapping_scenario": mapping_scenario,
        }
    )


def fit_or_resume(
    store: CheckpointStore,
    key: CheckpointKey,
    dataset: pd.DataFrame,
    features: list[str],
    split: dict[str, Any],
    parameter_set: dict[str, Any],
    config: dict[str, Any],
    matrix_checksum: str,
) -> dict[str, Any]:
    """Fit one pooled model or restore a fully validated completed checkpoint."""
    input_hash = combination_input_hash(
        matrix_checksum, split, key.stage, parameter_set, key.mapping_scenario
    )
    cached = store.load(key, input_hash)
    if cached is not None:
        return cached
    training, validation = split_training_validation(dataset, split, key.stage)
    model = build_xgboost_model(
        parameter_set,
        int(config["model"]["random_seed"]),
        int(config["model"]["n_jobs"]),
        str(config["model"]["tree_method"]),
    )
    x_train = training[features].to_numpy(dtype=np.float32, copy=True)
    x_validation = validation[features].to_numpy(dtype=np.float32, copy=True)
    started = time.perf_counter()
    model.fit(x_train, training["target_pm25_ugm3"].to_numpy(dtype=np.float32))
    predictions = model.predict(x_validation).astype(float)
    duration = time.perf_counter() - started
    if not np.isfinite(predictions).all() or len(predictions) != len(validation):
        raise ValueError(f"Invalid predictions for {key}")
    prediction_frame = validation[
        ["issue_time_sgt", "target_time_sgt", "region", "target_pm25_ugm3"]
    ].copy()
    prediction_frame["prediction"] = predictions
    metrics = prediction_metrics(prediction_frame)
    booster_bytes = bytes(model.get_booster().save_raw(raw_format="ubj"))
    metadata = {
        "completion_status": "complete",
        "input_hash": input_hash,
        "feature_count": len(features),
        "ordered_feature_hash": canonical_feature_list_hash(features),
        "training_rows": int(len(training)),
        "validation_rows": int(len(validation)),
        "minimum_training_issue_time": training["issue_time_sgt"].min().isoformat(),
        "maximum_training_issue_time": training["issue_time_sgt"].max().isoformat(),
        "maximum_training_target_time": training["target_time_sgt"].max().isoformat(),
        "minimum_validation_issue_time": validation["issue_time_sgt"].min().isoformat(),
        "maximum_validation_issue_time": validation["issue_time_sgt"].max().isoformat(),
        "training_seconds": duration,
        "booster_sha256": hashlib.sha256(booster_bytes).hexdigest(),
        "prediction_row_order_hash": stable_frame_hash(
            prediction_frame, ["issue_time_sgt", "target_time_sgt", "region"]
        ),
        "random_seed": int(config["model"]["random_seed"]),
        "n_jobs": int(config["model"]["n_jobs"]),
        "tree_method": str(config["model"]["tree_method"]),
    }
    return store.save(key, input_hash, prediction_frame, metrics, metadata)


def add_persistence_skill(
    metric_rows: list[dict[str, Any]], baseline_lookup: dict[tuple[int, str, str], float]
) -> None:
    """Mutate outer metric records with scenario-B persistence-relative skill."""
    for row in metric_rows:
        key = (int(row["horizon_hours"]), str(row["fold"]), str(row["region"]))
        persistence_mae = baseline_lookup[key]
        row["persistence_mae"] = persistence_mae
        row["mae_skill_vs_persistence"] = forecast_skill(float(row["mae"]), persistence_mae)


def baseline_metrics_for_outer_folds(
    datasets: dict[int, pd.DataFrame],
    split_lookup: dict[tuple[str, int], dict[str, Any]],
    config: dict[str, Any],
) -> pd.DataFrame:
    """Rerun Scenario-B baselines on exactly the common six-fold rows."""
    rows: list[dict[str, Any]] = []
    for horizon, dataset in datasets.items():
        for fold in config["scope"]["approved_outer_folds"]:
            split = split_lookup[(fold, horizon)]
            _, validation = split_training_validation(dataset, split, "outer")
            baseline_frames: dict[str, pd.DataFrame] = {}
            for baseline, source_column in config["baselines"].items():
                if validation[source_column].isna().any():
                    raise ValueError(f"{baseline} is missing on a common outer-fold row")
                prediction = validation[
                    ["issue_time_sgt", "target_time_sgt", "region", "target_pm25_ugm3"]
                ].copy()
                prediction["prediction"] = validation[source_column].astype(float)
                baseline_frames[baseline] = prediction
            persistence_rows = prediction_metrics(baseline_frames["persistence"])
            persistence = {row["region"]: row["mae"] for row in persistence_rows}
            for baseline, prediction in baseline_frames.items():
                for metric in prediction_metrics(prediction):
                    rows.append(
                        {
                            "row_type": "fold_metric",
                            "baseline": baseline,
                            "horizon_hours": horizon,
                            "region": metric["region"],
                            "fold": fold,
                            "n": metric["n"],
                            "mae": metric["mae"],
                            "rmse": metric["rmse"],
                            "mae_skill_vs_persistence": forecast_skill(
                                metric["mae"], persistence[metric["region"]]
                            ),
                            "mae_std_across_folds": np.nan,
                            "rmse_std_across_folds": np.nan,
                        }
                    )
    fold_frame = pd.DataFrame(rows)
    summary_rows = []
    for keys, group in fold_frame.groupby(
        ["baseline", "horizon_hours", "region"], sort=True
    ):
        baseline, horizon, region = keys
        summary_rows.append(
            {
                "row_type": "summary",
                "baseline": baseline,
                "horizon_hours": horizon,
                "region": region,
                "fold": "ALL",
                "n": int(group["n"].sum()),
                "mae": float(group["mae"].mean()),
                "rmse": float(group["rmse"].mean()),
                "mae_skill_vs_persistence": float(
                    group["mae_skill_vs_persistence"].mean()
                ),
                "mae_std_across_folds": float(group["mae"].std(ddof=0)),
                "rmse_std_across_folds": float(group["rmse"].std(ddof=0)),
            }
        )
    return pd.concat([fold_frame, pd.DataFrame(summary_rows)], ignore_index=True)


def flags_only_diagnostics(fold_metrics: pd.DataFrame) -> pd.DataFrame:
    """Summarise the four predeclared flags-versus-measurement comparisons."""
    comparisons = (
        ("FG_FLAGS_ONLY", "FG0_PM25"),
        ("FG_ALL_APPROVED_WEATHER", "FG_FLAGS_ONLY"),
        ("FG_TEMP_HUMIDITY", "FG_FLAGS_ONLY"),
        ("FG_WIND", "FG_FLAGS_ONLY"),
    )
    rows = []
    keys = ["horizon_hours", "fold", "region"]
    for candidate, reference in comparisons:
        left = fold_metrics[fold_metrics["feature_group"] == candidate]
        right = fold_metrics[fold_metrics["feature_group"] == reference]
        paired = left.merge(right, on=keys, suffixes=("_candidate", "_reference"), validate="one_to_one")
        for horizon, group in paired.groupby("horizon_hours", sort=True):
            macro = group[group["region"] == "macro"]
            rows.append(
                {
                    "candidate_group": candidate,
                    "reference_group": reference,
                    "horizon_hours": int(horizon),
                    "mean_delta_mae": float((macro["mae_candidate"] - macro["mae_reference"]).mean()),
                    "macro_wins": int((macro["mae_candidate"] < macro["mae_reference"]).sum()),
                    "macro_losses": int((macro["mae_candidate"] > macro["mae_reference"]).sum()),
                    "region_fold_wins": int(
                        (
                            group[group["region"] != "macro"]["mae_candidate"]
                            < group[group["region"] != "macro"]["mae_reference"]
                        ).sum()
                    ),
                    "region_fold_losses": int(
                        (
                            group[group["region"] != "macro"]["mae_candidate"]
                            > group[group["region"] != "macro"]["mae_reference"]
                        ).sum()
                    ),
                }
            )
    return pd.DataFrame(rows)


def paired_deltas(fold_metrics: pd.DataFrame) -> pd.DataFrame:
    """Create exact paired deltas against FG0 for every group/fold/region."""
    keys = ["horizon_hours", "fold", "region"]
    reference = fold_metrics[fold_metrics["feature_group"] == "FG0_PM25"]
    rows = []
    for group in EXECUTABLE_GROUPS[1:]:
        candidate = fold_metrics[fold_metrics["feature_group"] == group]
        paired = candidate.merge(reference, on=keys, suffixes=("_group", "_fg0"), validate="one_to_one")
        for row in paired.itertuples(index=False):
            rows.append(
                {
                    "feature_group": group,
                    "horizon_hours": row.horizon_hours,
                    "fold": row.fold,
                    "region": row.region,
                    "mae_group": row.mae_group,
                    "mae_fg0": row.mae_fg0,
                    "rmse_group": row.rmse_group,
                    "rmse_fg0": row.rmse_fg0,
                    "delta_mae": row.mae_group - row.mae_fg0,
                    "delta_rmse": row.rmse_group - row.rmse_fg0,
                    "improvement_percent": 100.0 * (row.mae_fg0 - row.mae_group) / row.mae_fg0,
                    "mae_skill_vs_persistence": row.mae_skill_vs_persistence_group,
                }
            )
    return pd.DataFrame(rows)


def summarize_model_metrics(fold_metrics: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return per-region/horizon and macro comparison summaries."""
    regional_rows = []
    for keys, group in fold_metrics.groupby(
        ["feature_group", "horizon_hours", "region"], sort=True
    ):
        feature_group, horizon, region = keys
        regional_rows.append(
            {
                "feature_group": feature_group,
                "horizon_hours": horizon,
                "region": region,
                "folds": int(group["fold"].nunique()),
                "n_total": int(group["n"].sum()),
                "mae_mean": float(group["mae"].mean()),
                "mae_std": float(group["mae"].std(ddof=0)),
                "rmse_mean": float(group["rmse"].mean()),
                "rmse_std": float(group["rmse"].std(ddof=0)),
                "mae_skill_vs_persistence_mean": float(
                    group["mae_skill_vs_persistence"].mean()
                ),
            }
        )
    regional = pd.DataFrame(regional_rows)
    deltas = paired_deltas(fold_metrics)
    comparison_rows = []
    for group in EXECUTABLE_GROUPS:
        for horizon in sorted(fold_metrics["horizon_hours"].unique()):
            macro = fold_metrics[
                (fold_metrics["feature_group"] == group)
                & (fold_metrics["horizon_hours"] == horizon)
                & (fold_metrics["region"] == "macro")
            ]
            delta = deltas[
                (deltas["feature_group"] == group)
                & (deltas["horizon_hours"] == horizon)
            ] if group != "FG0_PM25" else pd.DataFrame()
            regional_delta = delta[delta["region"] != "macro"] if not delta.empty else delta
            macro_delta = delta[delta["region"] == "macro"] if not delta.empty else delta
            comparison_rows.append(
                {
                    "feature_group": group,
                    "horizon_hours": int(horizon),
                    "macro_mae_mean": float(macro["mae"].mean()),
                    "macro_mae_std": float(macro["mae"].std(ddof=0)),
                    "macro_rmse_mean": float(macro["rmse"].mean()),
                    "macro_skill_mean": float(macro["mae_skill_vs_persistence"].mean()),
                    "macro_delta_mae_vs_fg0": 0.0 if group == "FG0_PM25" else float(macro_delta["delta_mae"].mean()),
                    "macro_folds_won": 0 if group == "FG0_PM25" else int((macro_delta["delta_mae"] < 0).sum()),
                    "macro_folds_lost": 0 if group == "FG0_PM25" else int((macro_delta["delta_mae"] > 0).sum()),
                    "region_fold_pairs_won": 0 if group == "FG0_PM25" else int((regional_delta["delta_mae"] < 0).sum()),
                    "region_fold_pairs_lost": 0 if group == "FG0_PM25" else int((regional_delta["delta_mae"] > 0).sum()),
                    "best_regional_improvement_percent": 0.0 if group == "FG0_PM25" else float(regional_delta["improvement_percent"].max()),
                    "worst_regional_degradation_percent": 0.0 if group == "FG0_PM25" else float(regional_delta["improvement_percent"].min()),
                }
            )
    return regional, pd.DataFrame(comparison_rows)


def leading_weather_candidate(fold_metrics: pd.DataFrame, config: dict[str, Any]) -> str:
    """Choose the numerically leading weather candidate without declaring success."""
    order = {
        name: index for index, name in enumerate(config["scientific_rule"]["weather_candidate_order"])
    }
    macro = fold_metrics[
        (fold_metrics["region"] == "macro")
        & fold_metrics["feature_group"].isin(WEATHER_CANDIDATES)
    ]
    means = macro.groupby("feature_group")["mae"].mean().to_dict()
    return min(means, key=lambda name: (means[name], order[name]))


def candidate_variables(candidate: str) -> tuple[str, ...]:
    mapping = {
        "FG_TEMP_HUMIDITY": ("air_temperature", "relative_humidity"),
        "FG_WIND": ("wind_speed", "wind_direction"),
        "FG_ALL_APPROVED_WEATHER": (
            "air_temperature",
            "relative_humidity",
            "wind_speed",
            "wind_direction",
        ),
    }
    if candidate not in mapping:
        raise ValueError(f"No weather variables for {candidate}")
    return mapping[candidate]


def _load_sensitivity_station_hours(
    lineage_path: Path, variable: str, excluded_ids: set[str]
) -> pd.DataFrame:
    usecols = [
        "station_id",
        "assigned_region",
        "weather_hour_start",
        "station_hour_value",
        "native_valid_reading_count",
        "earliest_native_observation_time",
        "latest_native_observation_time",
        "earliest_usable_update_time",
        "latest_usable_update_time",
        "invalid_value_count",
        "duplicate_conflict_count",
        "update_time_failure_count",
        "unavailable_as_of_issue_count",
        "station_hour_sin",
        "station_hour_cos",
    ]
    parts = []
    for chunk in pd.read_csv(lineage_path, usecols=[*usecols, "variable"], chunksize=400_000):
        selected = chunk[
            (chunk["variable"] == variable) & ~chunk["station_id"].isin(excluded_ids)
        ].drop(columns="variable")
        if not selected.empty:
            parts.append(selected)
    if not parts:
        raise ValueError(f"No station-hour lineage remains for {variable}")
    frame = pd.concat(parts, ignore_index=True)
    for column in (
        "weather_hour_start",
        "earliest_native_observation_time",
        "latest_native_observation_time",
        "earliest_usable_update_time",
        "latest_usable_update_time",
    ):
        frame[column] = pd.to_datetime(frame[column], utc=True, errors="coerce").dt.tz_convert(
            "Asia/Singapore"
        )
    return frame


def build_mapping_sensitivity_additions(
    root: Path,
    config: dict[str, Any],
    candidate: str,
    modelling_keys: pd.DataFrame,
) -> pd.DataFrame:
    """Reaggregate audited station-hours after excluding frozen uncertain stations."""
    mapping = pd.read_csv(root / config["frozen_controls"]["mapping_table"])
    excluded_ids = set(
        mapping.loc[mapping["high_uncertainty_exclusion"].map(_as_bool), "station_id"].astype(str)
    )
    lineage_path = root / config["inputs"]["station_hour_lineage"]
    region_frames = []
    for variable in candidate_variables(candidate):
        station_hours = _load_sensitivity_station_hours(lineage_path, variable, excluded_ids)
        if variable == "wind_direction":
            regional = aggregate_wind_region_hours(station_hours)
        else:
            regional = aggregate_numeric_region_hours(station_hours, variable)
        region_frames.append(_region_table_from_variable(regional, variable))
    sensitivity = modelling_keys.drop_duplicates().rename(
        columns={"issue_time_sgt": "issue_time"}
    )
    for frame in region_frames:
        sensitivity = sensitivity.merge(
            frame, on=["issue_time", "region"], how="left", validate="one_to_one"
        )
    for variable in candidate_variables(candidate):
        prefix = f"weather_{variable}"
        for suffix in (
            "native_valid_reading_count",
            "valid_station_count",
            "invalid_value_count",
            "update_time_failure_count",
            "duplicate_conflict_count",
            "unavailable_as_of_issue_count",
        ):
            column = f"{prefix}_{suffix}"
            if column in sensitivity:
                sensitivity[column] = sensitivity[column].fillna(0)
        for suffix in (
            "missing_flag",
            "insufficient_station_count_flag",
        ):
            column = f"{prefix}_{suffix}"
            if column in sensitivity:
                sensitivity[column] = sensitivity[column].astype("boolean").fillna(True).astype(bool)
        for suffix in (
            "invalid_value_flag",
            "update_time_failure_flag",
            "duplicate_conflict_flag",
        ):
            column = f"{prefix}_{suffix}"
            count = column.replace("_flag", "_count")
            if count in sensitivity:
                sensitivity[column] = sensitivity[count].fillna(0) > 0
    return sensitivity.rename(columns={"issue_time": "issue_time_sgt"})


def mapping_coverage_table(
    primary: pd.DataFrame,
    sensitivity: pd.DataFrame,
    candidate: str,
) -> pd.DataFrame:
    """Report value availability before and after station exclusion."""
    value_columns = {
        "air_temperature": "weather_air_temperature_latest_completed_hour_deg_c",
        "relative_humidity": "weather_relative_humidity_latest_completed_hour_pct",
        "wind_speed": "weather_wind_speed_latest_completed_hour_knots",
        "wind_direction": "weather_wind_direction_latest_completed_hour_sin",
    }
    rows = []
    for variable in candidate_variables(candidate):
        column = value_columns[variable]
        for region in REGIONS:
            primary_region = primary[primary["region"] == region]
            sensitivity_region = sensitivity[sensitivity["region"] == region]
            primary_pct = 100.0 * primary_region[column].notna().mean()
            sensitivity_pct = 100.0 * sensitivity_region[column].notna().mean()
            rows.append(
                {
                    "row_type": "coverage",
                    "feature_group": candidate,
                    "variable": variable,
                    "horizon_hours": "ALL",
                    "fold": "ALL",
                    "region": region,
                    "primary_coverage_percentage": primary_pct,
                    "sensitivity_coverage_percentage": sensitivity_pct,
                    "coverage_change_percentage_points": sensitivity_pct - primary_pct,
                    "primary_mae": np.nan,
                    "sensitivity_mae": np.nan,
                    "delta_mae_sensitivity_minus_primary": np.nan,
                }
            )
    return pd.DataFrame(rows)


def scientific_verdict(
    fold_metrics: pd.DataFrame,
    paired: pd.DataFrame,
    flags: pd.DataFrame,
    reproducibility: pd.DataFrame,
    mapping: pd.DataFrame,
    leading_candidate: str,
    config: dict[str, Any],
) -> dict[str, Any]:
    """Apply the frozen scientific rule without forcing a weather winner."""
    candidate_deltas = paired[paired["feature_group"] == leading_candidate]
    macro = candidate_deltas[candidate_deltas["region"] == "macro"]
    regional = candidate_deltas[candidate_deltas["region"] != "macro"]
    aggregate_delta = float(macro["delta_mae"].mean())
    wins = int((macro["delta_mae"] < 0).sum())
    regional_status = []
    for region, group in regional.groupby("region", sort=True):
        regional_status.append(
            {
                "region": region,
                "mean_delta_mae": float(group["delta_mae"].mean()),
                "wins": int((group["delta_mae"] < 0).sum()),
                "losses": int((group["delta_mae"] > 0).sum()),
            }
        )
    systematic = [
        row["region"]
        for row in regional_status
        if row["mean_delta_mae"] > 0 and row["losses"] > row["wins"]
    ]
    flag_fg0 = flags[
        (flags["candidate_group"] == "FG_FLAGS_ONLY")
        & (flags["reference_group"] == "FG0_PM25")
    ]
    flag_improvement = -float(flag_fg0["mean_delta_mae"].mean())
    candidate_improvement = -aggregate_delta
    fraction = float(config["scientific_rule"]["flags_only_gain_reproduction_fraction"])
    gain_mainly_flags = candidate_improvement > 0 and flag_improvement >= fraction * candidate_improvement
    repro_pass = bool(reproducibility["within_tolerance"].all())
    mapping_metrics = mapping[mapping["row_type"] == "metric"]
    mapping_macro = mapping_metrics[mapping_metrics["region"] == "macro"]
    mapping_delta_vs_fg0 = float(mapping_macro["delta_mae_vs_fg0"].mean())
    mapping_sign_stable = (aggregate_delta < 0 and mapping_delta_vs_fg0 < 0) or (
        aggregate_delta >= 0 and mapping_delta_vs_fg0 >= 0
    )
    robust = all(
        [
            aggregate_delta < 0,
            wins >= int(config["scientific_rule"]["majority_macro_fold_horizon_wins_required"]),
            not systematic,
            not gain_mainly_flags,
            repro_pass,
            mapping_sign_stable,
        ]
    )
    any_weather_gain = any(
        paired[(paired["feature_group"] == group) & (paired["region"] == "macro")][
            "delta_mae"
        ].mean()
        < 0
        for group in WEATHER_CANDIDATES
    )
    if robust:
        verdict = "WEATHER FEATURES PROVIDE ROBUST DEVELOPMENT-FOLD VALUE"
        selected = leading_candidate
    elif any_weather_gain:
        verdict = "WEATHER FEATURES PROVIDE LIMITED OR MIXED VALUE"
        selected = "FG0_PM25"
    else:
        verdict = "WEATHER FEATURES DO NOT IMPROVE THE PM2.5-ONLY REFERENCE"
        selected = "FG0_PM25"
    return {
        "verdict": verdict,
        "leading_weather_candidate": leading_candidate,
        "selected_development_candidate": selected,
        "aggregate_macro_delta_mae": aggregate_delta,
        "macro_fold_horizon_wins": wins,
        "macro_fold_horizon_losses": int((macro["delta_mae"] > 0).sum()),
        "systematically_degraded_regions": systematic,
        "regional_status": regional_status,
        "flags_only_reproduces_most_gain": gain_mainly_flags,
        "flags_only_improvement_mae": flag_improvement,
        "weather_candidate_improvement_mae": candidate_improvement,
        "reproducibility_pass": repro_pass,
        "mapping_sign_stable": mapping_sign_stable,
        "mapping_macro_delta_mae_vs_fg0": mapping_delta_vs_fg0,
        "weather_adds_measurable_predictive_value": robust,
    }

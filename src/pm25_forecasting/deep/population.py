"""Versioned, read-only certification of the authorised Phase 5B population.

Contract creation and execution use ``measure_population`` without a model,
scaler, writable ledger, scientific directory, or score computation.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from pm25_forecasting.deep.orchestration import (
    PlanMismatchError,
    canonical_hash,
    read_json,
    sha256_file,
)

CONTRACT_PATH = "configs/phase5b_p1_6b2_bounded_population_v1.json"
SCHEMA = "phase5b_bounded_population_v1"
KEYS = ["issue_time_sgt", "target_time_sgt", "region", "horizon_hours"]
TARGET_COLUMNS = [*KEYS, "target_pm25_ugm3"]
REGIONS = ["north", "south", "east", "west", "central"]
HISTORY_COLUMNS = ["timestamp_sgt", *REGIONS, "quality_flag"]
P1_RUN = "experiments/deep/phase5b_p1/20260906T030416"
P1_SNAPSHOT_SHA256 = "38c89225d613cc11ea59a9913b9df4b11ca7b6ed0b451e09ee103ed8c84cb750"
EVIDENCE_FILES = [
    f"{P1_RUN}/leakage_audit.json",
    "reports/tables/phase5b_p1_6b1_population_hash_diagnostic.json",
    "reports/tables/phase5b_model_comparison_contract.csv",
    "reports/tables/phase3b2_model_lineage.csv",
    "configs/phase3b2_weather_model_comparison.json",
    "experiments/manifests/phase3b1_nested_split_manifest.json",
    "experiments/manifests/phase2_chronological_splits.json",
    "configs/forecast_vertical_slice_v0.json",
]


class PopulationMismatchError(PlanMismatchError):
    """No scientific state may be created after this identity failure."""


@dataclass
class CertifiedPopulation:
    audit: dict[str, Any]
    builder: Any
    data: dict[int, pd.DataFrame]
    splits: dict[Any, Any]
    references: dict[Any, pd.DataFrame]


def population_definition(protocol: dict, plan: dict) -> dict[str, Any]:
    """Describe the fixed implementation, with bounds derived from the fit plan."""
    scope = protocol["scope"]
    maximum_issue = max(pd.Timestamp(f["validation_interval"][1]) for f in plan["fits"])
    maximum_target = max(
        pd.Timestamp(f["validation_interval"][1]) + pd.Timedelta(hours=f["horizon_hours"])
        for f in plan["fits"]
    )
    if (
        maximum_issue != pd.Timestamp("2024-12-02T12:00:00+08:00")
        or maximum_target != pd.Timestamp("2024-12-02T18:00:00+08:00")
        or maximum_target >= pd.Timestamp(scope["holdout_start"])
        or scope["earliest_context"] != "2016-12-25T00:00:00+08:00"
        or scope["training_issue_start"] != "2017-01-01T00:00:00+08:00"
        or scope["horizons_hours"] != [1, 3, 6]
        or scope["regions"] != REGIONS
        or plan["fit_count"] != 91
        or plan["maximum_fit_epochs"] != 2730
        or plan["family"] != "TCN"
        or plan["configuration_id"] != "tcn_01"
    ):
        raise PopulationMismatchError("Population definition exceeds the frozen 91-fit boundary")
    return {
        "schema_version": SCHEMA,
        "protocol_version": protocol["protocol_version"],
        "protocol_hash": canonical_hash(protocol),
        "plan_id": plan["plan_id"],
        "family": plan["family"],
        "configuration": plan["configuration_id"],
        "fit_count": 91,
        "maximum_fit_epochs": 2730,
        "construction": "SequenceBuilder.targets on each hourly issue from training_issue_start through last authorised validation issue; drop missing targets only; unchanged stage partition_rows",
        "boundaries": {
            "earliest_context": scope["earliest_context"],
            "training_issue_start": scope["training_issue_start"],
            "maximum_validation_issue_time": maximum_issue.isoformat(),
            "maximum_target_time": maximum_target.isoformat(),
            "bounded_loader_end_exclusive": (maximum_target + pd.Timedelta(hours=1)).isoformat(),
            "holdout_start": scope["holdout_start"],
        },
        "row_key_columns": KEYS,
        "target_hash_columns": TARGET_COLUMNS,
        "canonical_order": ["issue_time_sgt", "region_alphabetical"],
        "neural_order": ["issue_time_sgt", *REGIONS],
        "normalisation": {
            "timestamps": "timezone-aware exact hours; datetime64[ns, Asia/Singapore]; convert via UTC; no flooring",
            "region": "object string; fixed five-region allowlist",
            "horizon_hours": "int64; exact value preserved",
            "target_pm25_ugm3": "float64; finite and nonnegative",
            "history_values": "float64; preserve NaN; no imputation",
            "index": "excluded from hashes; reset after validated ordering",
            "input_order": "reject unordered/duplicate history or neural rows before canonical comparison sort",
        },
        "missingness": {
            "history": "timestamp-bound uint8 observed masks; 1 finite, 0 NaN; fixed north/south/east/west/central order",
            "targets": "drop NaN targets only; retain missing input histories; counts and keys hash-bound",
            "mask_hash_columns": ["timestamp_sgt", *[f"{r}_observed" for r in REGIONS]],
        },
        "hash_algorithm": "sha256(UTF8 compact JSON ordered columns + pandas.hash_pandas_object(index=False) uint64 little-endian bytes); runtime pandas/numpy pinned",
        "stages": ["epoch", "inner", "outer"],
        "fit_provenance": "all 91 frozen fit records retained; 54 cell-stage identities; retained FG0 keys/targets checked for all 18 outer cells",
        "execution_provenance": "population contract bytes + executor code + amendment + plan + required runtime bind the successor execution identity",
        "final_holdout_access_allowed": False,
    }


def _timestamp(series: pd.Series) -> pd.Series:
    if not isinstance(series.dtype, pd.DatetimeTZDtype):
        raise PopulationMismatchError("Canonical timestamps must already be timezone-aware")
    result = pd.to_datetime(series, utc=True).dt.tz_convert("Asia/Singapore")
    if result.isna().any() or not result.eq(result.dt.floor("h")).all():
        raise PopulationMismatchError("Missing or unaligned population timestamps")
    return result.astype("datetime64[ns, Asia/Singapore]")


def canonical_history(history: pd.DataFrame, definition: dict) -> pd.DataFrame:
    """Normalise representation without sorting away input-order corruption."""
    if list(history.columns) != HISTORY_COLUMNS or history.empty:
        raise PopulationMismatchError("History column order/count differs")
    result = history.copy()
    result["timestamp_sgt"] = _timestamp(result.timestamp_sgt)
    bounds = definition["boundaries"]
    expected = pd.date_range(bounds["earliest_context"], bounds["maximum_target_time"], freq="h")
    actual = pd.DatetimeIndex(result.timestamp_sgt)
    if len(actual) != len(expected) or not np.array_equal(actual.asi8, expected.asi8):
        raise PopulationMismatchError("History time boundary/count/order differs")
    result[REGIONS] = result[REGIONS].astype("float64")
    values = result[REGIONS].to_numpy()
    if np.isinf(values).any() or (values[np.isfinite(values)] < 0).any():
        raise PopulationMismatchError("Invalid history values")
    result["quality_flag"] = result.quality_flag.astype("object")
    return result.reset_index(drop=True)


def canonical_rows(rows: pd.DataFrame, horizon: int, definition: dict) -> pd.DataFrame:
    """Validate neural ordering, then produce the declared comparison ordering."""
    if list(rows.columns) != TARGET_COLUMNS or rows.empty:
        raise PopulationMismatchError("Population column order/count differs")
    frame = rows.copy()
    for column in KEYS[:2]:
        frame[column] = _timestamp(frame[column])
    if not frame.horizon_hours.eq(horizon).all() or not frame.region.isin(REGIONS).all():
        raise PopulationMismatchError("Population horizon/region identity differs")
    frame["horizon_hours"] = frame.horizon_hours.astype("int64")
    frame["region"] = frame.region.astype("object")
    frame["target_pm25_ugm3"] = frame.target_pm25_ugm3.astype("float64")
    if not np.isfinite(frame.target_pm25_ugm3).all() or (frame.target_pm25_ugm3 < 0).any():
        raise PopulationMismatchError("Invalid retained targets")
    if frame.duplicated(KEYS).any():
        raise PopulationMismatchError("Duplicate population keys")
    neural_order = pd.MultiIndex.from_arrays(
        [frame.issue_time_sgt, frame.region.map(dict(zip(REGIONS, range(5), strict=True)))]
    )
    if not neural_order.is_monotonic_increasing:
        raise PopulationMismatchError("Neural population ordering differs")
    bounds = definition["boundaries"]
    if (
        frame.issue_time_sgt.min() != pd.Timestamp(bounds["training_issue_start"])
        or frame.issue_time_sgt.max() != pd.Timestamp(bounds["maximum_validation_issue_time"])
        or frame.target_time_sgt.max() > pd.Timestamp(bounds["maximum_target_time"])
        or not frame.target_time_sgt.eq(frame.issue_time_sgt + pd.Timedelta(hours=horizon)).all()
    ):
        raise PopulationMismatchError("Population time boundary differs")
    return frame.sort_values(["issue_time_sgt", "region"]).reset_index(drop=True)


def frame_identity(frame: pd.DataFrame) -> dict[str, Any]:
    """Bind target values to the exact ordered row keys everywhere."""
    from pm25_forecasting.deep.data import stable_frame_hash

    return {
        "row_count": len(frame),
        "row_hash": stable_frame_hash(frame, KEYS),
        "target_hash": stable_frame_hash(frame, TARGET_COLUMNS),
        "minimum_issue_time": frame.issue_time_sgt.min().isoformat(),
        "maximum_issue_time": frame.issue_time_sgt.max().isoformat(),
        "maximum_target_time": frame.target_time_sgt.max().isoformat(),
        "dtypes": {c: str(frame[c].dtype) for c in TARGET_COLUMNS},
        "missing_targets": int(frame.target_pm25_ugm3.isna().sum()),
    }


def measure_population(
    root: Path, protocol: dict, plan: dict, history: pd.DataFrame
) -> CertifiedPopulation:
    """The single construction/measurement path for creation, dry-run and launch."""
    from pm25_forecasting.deep.data import (
        SequenceBuilder,
        load_splits,
        partition_rows,
        stable_frame_hash,
    )
    from pm25_forecasting.forecasting.reconstruction import (
        load_historical_checkpoint_readonly,
        validate_validation_identity,
    )

    if sys.byteorder != "little":
        raise PopulationMismatchError("Population hash requires little-endian runtime")
    definition = population_definition(protocol, plan)
    history = canonical_history(history, definition)
    builder = SequenceBuilder(history, protocol)
    splits = load_splits(root, protocol)
    p1 = read_json(root / EVIDENCE_FILES[0])
    p1_cells = {(c["fold"], c["horizon"], c["stage"]): c for c in p1["cells"]}
    comparison = pd.read_csv(root / EVIDENCE_FILES[2])
    lineage = pd.read_csv(root / EVIDENCE_FILES[3])
    phase3 = read_json(root / EVIDENCE_FILES[4])
    masks = pd.DataFrame({"timestamp_sgt": history.timestamp_sgt})
    for region in REGIONS:
        masks[f"{region}_observed"] = history[region].notna().astype("uint8")
    history_identity = {
        "row_count": len(history),
        "frame_hash": stable_frame_hash(history, HISTORY_COLUMNS),
        "missingness_hash": stable_frame_hash(masks, list(masks.columns)),
        "missing_counts": {r: int(history[r].isna().sum()) for r in REGIONS},
        "start": history.timestamp_sgt.min().isoformat(),
        "end": history.timestamp_sgt.max().isoformat(),
    }
    data, references, populations, stages = {}, {}, [], []
    for horizon in protocol["scope"]["horizons_hours"]:
        bounds = definition["boundaries"]
        issues = pd.date_range(
            bounds["training_issue_start"], bounds["maximum_validation_issue_time"], freq="h"
        )
        neural = builder.targets(issues, horizon)
        rows = canonical_rows(neural, horizon, definition)
        data[horizon] = neural
        populations.append(
            {
                "horizon_hours": horizon,
                **frame_identity(rows),
                "missing_target_exclusions": len(issues) * 5 - len(rows),
            }
        )
        for fold in protocol["scope"]["outer_folds"]:
            split = splits[(fold, horizon)]
            train, valid = partition_rows(rows, split, "outer")
            anchor = comparison[
                (comparison.model == "TCN")
                & (comparison.outer_fold == fold)
                & (comparison.horizon_hours == horizon)
            ]
            record = lineage[
                (lineage.run_id == "primary")
                & (lineage.stage == "outer")
                & (lineage.feature_group == "FG0_PM25")
                & (lineage.outer_fold == fold)
                & (lineage.horizon_hours == horizon)
                & (lineage.mapping_scenario == "primary")
            ]
            if len(anchor) != 1 or len(record) != 1:
                raise PopulationMismatchError("Frozen FG0 population lineage is ambiguous")
            anchor, record = anchor.iloc[0], record.iloc[0]
            if (
                len(train) != anchor.train_rows
                or len(valid) != anchor.validation_rows
                or stable_frame_hash(valid, KEYS[:3]) != anchor.reference_prediction_row_order_hash
            ):
                raise PopulationMismatchError("Outer population differs from frozen FG0 contract")
            checkpoint = load_historical_checkpoint_readonly(
                root / protocol["comparison"]["fg0_prediction_source"],
                schema_version=phase3["checkpoint"]["schema_version"],
                horizon_hours=horizon,
                outer_fold=fold,
                parameter_set_id=record.parameter_set_id,
            )
            validate_validation_identity(valid, checkpoint.predictions)
            if (
                checkpoint.input_hash != record.input_hash
                or checkpoint.output_hash != record.prediction_hash
            ):
                raise PopulationMismatchError("Retained FG0 checkpoint lineage differs")
            references[(fold, horizon)] = checkpoint.predictions
            for stage in ("epoch", "inner", "outer"):
                stage_train, stage_valid = partition_rows(neural, split, stage)
                prior = p1_cells[(fold, horizon, stage)]
                # Explicit legacy provenance comparison only; new target identities all use KEYS+target.
                legacy = {
                    "training_rows": len(stage_train),
                    "validation_rows": len(stage_valid),
                    "training_row_hash": stable_frame_hash(stage_train, KEYS),
                    "target_hash": stable_frame_hash(stage_train, ["target_pm25_ugm3"]),
                    "validation_row_hash": stable_frame_hash(stage_valid, KEYS),
                }
                if any(prior[k] != v for k, v in legacy.items()):
                    raise PopulationMismatchError("Stage population differs from preserved P1")
                stages.append(
                    {
                        "fold": fold,
                        "horizon_hours": horizon,
                        "stage": stage,
                        "training": frame_identity(stage_train),
                        "validation": frame_identity(stage_valid),
                    }
                )
    identity = {"history": history_identity, "populations": populations, "stages": stages}
    identity["population_hash"] = canonical_hash(identity)
    audit = {
        "schema_version": SCHEMA,
        "definition": definition,
        "identity": identity,
        "retained_fg0_keys_targets_checks": 18,
        "p1_stage_checks": len(stages),
        "final_holdout_accessed": False,
        "scientific_fits": 0,
    }
    return CertifiedPopulation(audit, builder, data, splits, references)


def load_population_contract(root: Path, execution: dict, protocol: dict, plan: dict) -> dict:
    """Validate fixed metadata paths and bytes before any observational read."""
    if execution.get("population_contract") != CONTRACT_PATH:
        raise PopulationMismatchError("Population contract path differs")
    path = root / CONTRACT_PATH
    if sha256_file(path) != execution["population_contract_sha256"]:
        raise PopulationMismatchError("Population contract bytes differ")
    contract = read_json(path)
    if contract["schema_version"] != SCHEMA or contract["definition"] != population_definition(
        protocol, plan
    ):
        raise PopulationMismatchError("Population contract definition differs")
    if set(contract["evidence_files"]) != set(EVIDENCE_FILES):
        raise PopulationMismatchError("Population evidence allowlist differs")
    for name, expected in contract["evidence_files"].items():
        if sha256_file(root / name) != expected:
            raise PopulationMismatchError(f"Population provenance differs: {name}")
    return contract


def verify_measured_identity(actual: dict, expected: dict) -> None:
    """Reject count/order/bounds/target/missingness changes with explicit categories."""
    for key in ("history", "populations", "stages", "population_hash"):
        if actual[key] != expected[key]:
            raise PopulationMismatchError(f"Bounded population identity differs: {key}")


def certify_population(
    root: Path, execution: dict, protocol: dict, plan: dict
) -> CertifiedPopulation:
    """Certify current bounded input without writing state or importing trainers."""
    from pm25_forecasting.deep.scientific import install_scientific_holdout_guard

    expected = load_population_contract(root, execution, protocol, plan)
    install_scientific_holdout_guard(root, execution)
    from pm25_forecasting.deep.data import load_development_history

    history = load_development_history(
        root, execution["development_prefix_last_issue"], 6, protocol
    )
    result = measure_population(root, protocol, plan, history)
    verify_measured_identity(result.audit["identity"], expected["identity"])
    result.audit.update(
        status="PASS",
        contract_path=CONTRACT_PATH,
        contract_sha256=execution["population_contract_sha256"],
    )
    return result


def create_population_contract(root: Path, execution: dict, protocol: dict, plan: dict) -> dict:
    """Measure the independently preserved P1 snapshot through the same path."""
    from pm25_forecasting.deep.scientific import install_scientific_holdout_guard

    install_scientific_holdout_guard(root, execution)
    snapshot = root / P1_RUN / "development_history.csv"
    if sha256_file(snapshot) != P1_SNAPSHOT_SHA256:
        raise PopulationMismatchError("Preserved development-only P1 snapshot bytes differ")
    history = pd.read_csv(snapshot)
    history["timestamp_sgt"] = pd.to_datetime(history.timestamp_sgt, utc=True).dt.tz_convert(
        "Asia/Singapore"
    )
    measured = measure_population(root, protocol, plan, history)
    b1 = read_json(root / EVIDENCE_FILES[1])
    for actual, prior in zip(
        measured.audit["identity"]["populations"], b1["horizons"], strict=True
    ):
        if (
            actual["row_count"] != prior["derived"]["rows"]
            or actual["row_hash"] != prior["derived"]["row_hash"]
            or actual["target_hash"] != prior["derived"]["keyed_target_hash_diagnostic_only"]
        ):
            raise PopulationMismatchError("Independent P1 snapshot and B1 bounded evidence differ")
    return {
        "schema_version": SCHEMA,
        "project_title": protocol["project_title"],
        "definition": measured.audit["definition"],
        "identity": measured.audit["identity"],
        "execution_provenance": {
            "execution_contract": "configs/phase5b_p1_6b2_tcn_execution_v2.json",
            "amendment_sha256": execution["active_amendment_sha256"],
            "fit_plan_sha256": execution["frozen_plan_file_sha256"],
            "required_runtime_hash": execution["environment"]["required_runtime_provenance_hash"],
            "binding": "scientific run identity v2 binds this file SHA256 and executor source hash",
            "old_failed_run_id": "run_1e686ddb6cd861d97591",
        },
        "creation_source": {
            "path": snapshot.relative_to(root).as_posix(),
            "sha256": P1_SNAPSHOT_SHA256,
            "role": "independently preserved development-only P1 snapshot; not current loader output",
        },
        "evidence_files": {p: sha256_file(root / p) for p in EVIDENCE_FILES},
        "certification": {
            "p1_stage_checks": 54,
            "retained_fg0_keys_targets_checks": 18,
            "b1_bounded_row_and_keyed_target_checks": 3,
            "scientific_fits": 0,
        },
    }

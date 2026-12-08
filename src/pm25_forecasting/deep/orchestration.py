"""Fail-closed Phase 5B TCN fit planning, checkpointing, and resumability.

This module contains no model fitting and no observational-data loader.  It
turns the frozen P1.5 amendment into a deterministic 91-fit TCN plan and
provides the durable orchestration boundary used by the future P1.6B runner.
"""

from __future__ import annotations

import hashlib
import importlib.metadata
import json
import os
import platform
import shutil
import sqlite3
import sys
import time
import uuid
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

PLAN_SCHEMA = "phase5b_tcn_fit_plan_v1"
DEV_PLAN_SCHEMA = "phase5b_p1_6a_development_orchestration_plan_v1"
LEDGER_SCHEMA = "phase5b_fit_completion_ledger_v1"
CHECKPOINT_SCHEMA = "phase5b_atomic_checkpoint_bundle_v1"
RUN_MANIFEST_SCHEMA = "phase5b_long_runner_manifest_v1"

STAGES = ("epoch_selection", "full_inner_refit", "outer_refit", "repeat")
STAGE_COUNTS = {"epoch_selection": 18, "full_inner_refit": 18, "outer_refit": 54, "repeat": 1}
OUTER_SCORE_KEYS = frozenset(
    {
        "metric",
        "metrics",
        "mae",
        "rmse",
        "outer_metric",
        "outer_metrics",
        "outer_score",
        "outer_scores",
        "promotion",
        "selected_seed",
    }
)


class PlanMismatchError(ValueError):
    """The generated plan is not the independently frozen authorised plan."""


class LedgerStateError(RuntimeError):
    """The durable ledger is inconsistent with the plan or checkpoint state."""


class CheckpointIntegrityError(RuntimeError):
    """A checkpoint is missing, incomplete, unexpected, or corrupt."""


class ResourceConditionError(RuntimeError):
    """A runtime, memory, disk, or global-budget guard stopped execution."""


class PlannedInterruption(RuntimeError):
    """A controlled test interruption; the fit remains resumable, not complete."""


def utc_now() -> str:
    """Return a stable machine-readable UTC timestamp."""
    return datetime.now(UTC).isoformat(timespec="microseconds")


def canonical_json_bytes(value: Any) -> bytes:
    """Canonical UTF-8 encoding used for all orchestration identities."""
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def canonical_hash(value: Any) -> str:
    return hashlib.sha256(canonical_json_bytes(value)).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def atomic_write_json(path: Path, value: Any) -> None:
    """Write one JSON object through a synced sibling then atomically replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.partial")
    payload = (
        json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n"
    )
    try:
        with temporary.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def collect_runtime_provenance() -> dict[str, Any]:
    """Record the exact interpreter/platform and complete installed distribution set."""
    packages: dict[str, str] = {}
    for distribution in importlib.metadata.distributions():
        name = distribution.metadata.get("Name")
        if name:
            packages[name.lower()] = distribution.version
    return {
        "python": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "executable": str(Path(sys.executable).resolve()),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "packages": dict(sorted(packages.items())),
    }


def _parse_time(value: str) -> datetime:
    stamp = datetime.fromisoformat(value)
    if stamp.tzinfo is None or stamp.minute or stamp.second or stamp.microsecond:
        raise PlanMismatchError("Split timestamps must be timezone-aware exact hours")
    return stamp


def _iso(value: datetime) -> str:
    return value.isoformat(timespec="seconds")


def load_amended_protocol(root: Path, runner_contract: dict[str, Any]) -> dict[str, Any]:
    """Load and byte-anchor the P1.5 successor without treating it as authorisation."""
    relative = Path(runner_contract["active_amendment"])
    path = root / relative
    actual_sha = sha256_file(path)
    if actual_sha != runner_contract["active_amendment_sha256"]:
        raise PlanMismatchError(
            "Active amended-config bytes differ from the frozen runner contract"
        )
    protocol = read_json(path)
    if protocol["protocol_version"] != "phase5b_deep_temporal_v1_1_compute_amendment":
        raise PlanMismatchError("Wrong Phase 5B amendment version")
    if protocol["scope"]["scenario"] != "B":
        raise PlanMismatchError("Scenario B is mandatory")
    if protocol["scope"]["split_version"] != "phase2_chronological_v2_horizon_purged":
        raise PlanMismatchError("Corrected horizon-purged split is mandatory")
    if protocol["scope"]["outer_folds"] != [f"validation_fold_{i:02d}" for i in range(1, 7)]:
        raise PlanMismatchError("Exactly folds 01-06 are authorised")
    if protocol["scope"]["horizons_hours"] != [1, 3, 6]:
        raise PlanMismatchError("Exactly horizons 1/3/6 are authorised")
    if protocol["nested_selection"]["max_epochs"] != 30:
        raise PlanMismatchError("Amended epoch cap must be exactly 30")
    if protocol["training"]["outer_seeds"] != [20260713, 20260714, 20260715]:
        raise PlanMismatchError("Outer seed allocation differs")
    if protocol["training"]["search_seed"] != 20260713:
        raise PlanMismatchError("Search seed differs")
    candidates = protocol["training"]["candidates"]
    if [candidate["id"] for candidate in candidates] != ["tcn_01", "gru_01"]:
        raise PlanMismatchError("Amended candidates differ")
    budget = protocol["budget"]
    if (
        budget["max_fits_per_family"] != 91
        or budget["max_total_fits"] != 182
        or budget["max_total_fit_epochs"] != 5460
        or budget["max_total_training_wall_hours"] != 48
    ):
        raise PlanMismatchError("Amended global fit/epoch/runtime limits differ")
    if any(
        protocol[key] is not False
        for key in (
            "training_allowed_now",
            "holdout_access_allowed",
            "xgboost_refit_allowed",
            "weather_acquisition_allowed",
            "vision_allowed",
            "deployment_extension_allowed",
        )
    ):
        raise PlanMismatchError("P1.5 remains non-executable and holdout-closed")
    return protocol


def load_split_manifest(root: Path, protocol: dict[str, Any]) -> dict[str, Any]:
    manifest = read_json(root / protocol["scope"]["nested_split_manifest"])
    if (
        manifest["source_split_version"] != protocol["scope"]["split_version"]
        or manifest["approved_outer_folds"] != protocol["scope"]["outer_folds"]
        or manifest["horizons_hours"] != protocol["scope"]["horizons_hours"]
        or manifest["shared_embargo_hours"] != 6
        or manifest["outer_validation_used_for_selection"] is not False
    ):
        raise PlanMismatchError("Nested split manifest differs from the amended contract")
    return manifest


def _split_lookup(manifest: dict[str, Any]) -> dict[tuple[str, int], dict[str, Any]]:
    lookup: dict[tuple[str, int], dict[str, Any]] = {}
    for split in manifest["splits"]:
        key = (split["outer_fold"], int(split["horizon_hours"]))
        if key in lookup:
            raise PlanMismatchError(f"Duplicate split cell: {key}")
        lookup[key] = split
    return lookup


def _stage_intervals(split: dict[str, Any]) -> dict[str, list[str]]:
    inner_start = _parse_time(split["inner_training_start"])
    inner_end = _parse_time(split["inner_training_end"])
    epoch_validation_start = inner_end - timedelta(days=30) + timedelta(hours=1)
    epoch_training_end = epoch_validation_start - timedelta(hours=7)
    result = {
        "epoch_training": [_iso(inner_start), _iso(epoch_training_end)],
        "epoch_validation": [_iso(epoch_validation_start), _iso(inner_end)],
        "inner_training": [
            _iso(_parse_time(split["inner_training_start"])),
            _iso(_parse_time(split["inner_training_end"])),
        ],
        "inner_validation": [
            _iso(_parse_time(split["inner_validation_start"])),
            _iso(_parse_time(split["inner_validation_end"])),
        ],
        "outer_training": [
            _iso(_parse_time(split["outer_training_start"])),
            _iso(_parse_time(split["outer_training_end"])),
        ],
        "outer_validation": [
            _iso(_parse_time(split["outer_validation_start"])),
            _iso(_parse_time(split["outer_validation_end"])),
        ],
    }
    horizon = int(split["horizon_hours"])
    for stage in ("epoch", "inner", "outer"):
        training_end = _parse_time(result[f"{stage}_training"][1])
        validation_start = _parse_time(result[f"{stage}_validation"][0])
        if training_end + timedelta(hours=7) != validation_start:
            raise PlanMismatchError("Six-hour issue embargo differs")
        if training_end + timedelta(hours=horizon) >= validation_start:
            raise PlanMismatchError("Training target crosses validation boundary")
    return result


def _fit_identity(record: dict[str, Any]) -> dict[str, Any]:
    return {
        key: record[key]
        for key in (
            "execution_mode",
            "family",
            "configuration_id",
            "configuration_hash",
            "stage",
            "horizon_hours",
            "outer_fold",
            "seed",
            "training_interval",
            "validation_interval",
            "validation_role",
            "data_split_identity",
            "repeat_ordinal",
        )
    }


def _finalize_fit_record(record: dict[str, Any]) -> dict[str, Any]:
    record = dict(record)
    record["fit_id"] = "fit_" + canonical_hash(_fit_identity(record))
    return record


def build_tcn_fit_plan(protocol: dict[str, Any], split_manifest: dict[str, Any]) -> dict[str, Any]:
    """Generate the exact ordered 91-fit amended TCN plan without timestamps."""
    lookup = _split_lookup(split_manifest)
    candidate = next(c for c in protocol["training"]["candidates"] if c["id"] == "tcn_01")
    config_hash = canonical_hash(candidate)
    protocol_hash = canonical_hash(protocol)
    holdout_start = _parse_time(protocol["scope"]["holdout_start"])
    fits: list[dict[str, Any]] = []
    epoch_ids: dict[tuple[str, int], str] = {}
    outer_ids: dict[tuple[str, int, int], str] = {}
    sequence = 0

    def append(
        *,
        stage: str,
        fold: str,
        horizon: int,
        seed: int,
        training_interval: list[str],
        validation_interval: list[str],
        validation_role: str,
        selection_allowed: bool,
        epoch_source_fit_id: str | None = None,
        repeat_of_fit_id: str | None = None,
        repeat_ordinal: int = 0,
    ) -> str:
        nonlocal sequence
        split = lookup[(fold, horizon)]
        record = _finalize_fit_record(
            {
                "sequence": sequence,
                "execution_mode": "SCIENTIFIC_DEVELOPMENT_TCN",
                "scientific_fit": True,
                "family": "TCN",
                "configuration_id": "tcn_01",
                "configuration_hash": config_hash,
                "stage": stage,
                "horizon_hours": horizon,
                "outer_fold": fold,
                "seed": seed,
                "training_interval": training_interval,
                "validation_interval": validation_interval,
                "validation_role": validation_role,
                "selection_allowed": selection_allowed,
                "outer_score_access_allowed": False,
                "max_epochs": 30,
                "epoch_source_fit_id": epoch_source_fit_id,
                "repeat_of_fit_id": repeat_of_fit_id,
                "repeat_ordinal": repeat_ordinal,
                "data_split_identity": canonical_hash(
                    {
                        "split_version": protocol["scope"]["split_version"],
                        "manifest_version": split_manifest["manifest_version"],
                        "split": split,
                    }
                ),
            }
        )
        fits.append(record)
        sequence += 1
        return record["fit_id"]

    folds = protocol["scope"]["outer_folds"]
    horizons = protocol["scope"]["horizons_hours"]
    for fold in folds:
        for horizon in horizons:
            split = lookup[(fold, horizon)]
            intervals = _stage_intervals(split)
            if (
                _parse_time(intervals["outer_validation"][1]) + timedelta(hours=horizon)
                >= holdout_start
            ):
                raise PlanMismatchError("Plan would inspect the final holdout")
            epoch_ids[(fold, horizon)] = append(
                stage="epoch_selection",
                fold=fold,
                horizon=horizon,
                seed=protocol["training"]["search_seed"],
                training_interval=intervals["epoch_training"],
                validation_interval=intervals["epoch_validation"],
                validation_role="internal_30_day_epoch_selection_only",
                selection_allowed=True,
            )
    for fold in folds:
        for horizon in horizons:
            intervals = _stage_intervals(lookup[(fold, horizon)])
            append(
                stage="full_inner_refit",
                fold=fold,
                horizon=horizon,
                seed=protocol["training"]["search_seed"],
                training_interval=intervals["inner_training"],
                validation_interval=intervals["inner_validation"],
                validation_role="singleton_inner_score_recorded_nonadaptive",
                selection_allowed=False,
                epoch_source_fit_id=epoch_ids[(fold, horizon)],
            )
    for fold in folds:
        for horizon in horizons:
            intervals = _stage_intervals(lookup[(fold, horizon)])
            for seed in protocol["training"]["outer_seeds"]:
                outer_ids[(fold, horizon, seed)] = append(
                    stage="outer_refit",
                    fold=fold,
                    horizon=horizon,
                    seed=seed,
                    training_interval=intervals["outer_training"],
                    validation_interval=intervals["outer_validation"],
                    validation_role="outer_evaluation_deferred_until_family_lock",
                    selection_allowed=False,
                    epoch_source_fit_id=epoch_ids[(fold, horizon)],
                )
    repeat_fold, repeat_horizon, repeat_seed = "validation_fold_01", 1, 20260713
    intervals = _stage_intervals(lookup[(repeat_fold, repeat_horizon)])
    append(
        stage="repeat",
        fold=repeat_fold,
        horizon=repeat_horizon,
        seed=repeat_seed,
        training_interval=intervals["outer_training"],
        validation_interval=intervals["outer_validation"],
        validation_role="prediction_reproducibility_only_no_outer_score",
        selection_allowed=False,
        epoch_source_fit_id=epoch_ids[(repeat_fold, repeat_horizon)],
        repeat_of_fit_id=outer_ids[(repeat_fold, repeat_horizon, repeat_seed)],
        repeat_ordinal=1,
    )
    identity = {
        "schema_version": PLAN_SCHEMA,
        "protocol_version": protocol["protocol_version"],
        "protocol_hash": protocol_hash,
        "family": "TCN",
        "configuration_id": "tcn_01",
        "configuration_hash": config_hash,
        "stage_order": list(STAGES),
        "fits": fits,
    }
    plan = {
        **identity,
        "plan_id": canonical_hash(identity),
        "fit_count": len(fits),
        "maximum_fit_epochs": len(fits) * 30,
        "outer_scores_released": False,
        "final_holdout_access_allowed": False,
    }
    validate_tcn_fit_plan(plan, protocol)
    return plan


def validate_tcn_fit_plan(
    plan: dict[str, Any],
    protocol: dict[str, Any],
    expected_plan_id: str | None = None,
) -> None:
    fits = plan["fits"]
    if plan["schema_version"] != PLAN_SCHEMA or len(fits) != 91:
        raise PlanMismatchError("Authorised TCN plan must contain exactly 91 fits")
    ids = [fit["fit_id"] for fit in fits]
    if len(ids) != len(set(ids)):
        raise PlanMismatchError("Duplicate fit ID")
    if [fit["sequence"] for fit in fits] != list(range(91)):
        raise PlanMismatchError("Fit order is not deterministic and contiguous")
    if {fit["family"] for fit in fits} != {"TCN"} or {fit["configuration_id"] for fit in fits} != {
        "tcn_01"
    }:
        raise PlanMismatchError("Plan contains an unauthorised family/configuration")
    if any(fit["max_epochs"] != 30 for fit in fits) or plan["maximum_fit_epochs"] != 2730:
        raise PlanMismatchError("Plan exceeds the 30-epoch/2,730-fit-epoch ceiling")
    counts = {stage: sum(fit["stage"] == stage for fit in fits) for stage in STAGES}
    if counts != STAGE_COUNTS:
        raise PlanMismatchError(f"Stage counts differ: {counts}")
    encountered = [fit["stage"] for fit in fits]
    if encountered != sorted(encountered, key=STAGES.index):
        raise PlanMismatchError("Stage order differs")
    for fit in fits:
        if fit["fit_id"] != "fit_" + canonical_hash(_fit_identity(fit)):
            raise PlanMismatchError("Fit identity fields no longer hash to fit_id")
        if fit["outer_score_access_allowed"] or (
            fit["stage"] != "epoch_selection" and fit["selection_allowed"]
        ):
            raise PlanMismatchError("Outer/non-epoch fit can affect selection")
    identity = {
        key: plan[key]
        for key in (
            "schema_version",
            "protocol_version",
            "protocol_hash",
            "family",
            "configuration_id",
            "configuration_hash",
            "stage_order",
            "fits",
        )
    }
    if plan["plan_id"] != canonical_hash(identity):
        raise PlanMismatchError("Plan identity hash differs")
    if plan["protocol_hash"] != canonical_hash(protocol):
        raise PlanMismatchError("Plan was generated from a different amended config")
    if expected_plan_id is not None and plan["plan_id"] != expected_plan_id:
        raise PlanMismatchError("Generated plan differs from the frozen authorised plan")


def development_plan(scientific_plan: dict[str, Any], jobs: int = 3) -> dict[str, Any]:
    """Create clearly non-scientific jobs for the interruption/resume proof."""
    if jobs < 2 or jobs > 5:
        raise ValueError("Development orchestration proof requires two to five tiny jobs")
    fits = []
    for index, source in enumerate(scientific_plan["fits"][:jobs]):
        identity = {
            "execution_mode": "DEVELOPMENT_ORCHESTRATION_ONLY",
            "family": "FIXTURE",
            "configuration_id": "no_model_no_data",
            "configuration_hash": canonical_hash({"fixture": 1}),
            "stage": "fixture_checkpoint",
            "horizon_hours": 0,
            "outer_fold": "none",
            "seed": index,
            "training_interval": ["not_applicable", "not_applicable"],
            "validation_interval": ["not_applicable", "not_applicable"],
            "validation_role": "none_no_scientific_evaluation",
            "data_split_identity": canonical_hash({"synthetic_fixture": index}),
            "repeat_ordinal": 0,
        }
        fits.append(
            {
                "sequence": index,
                **identity,
                "fit_id": "devfit_" + canonical_hash(identity),
                "scientific_fit": False,
                "selection_allowed": False,
                "outer_score_access_allowed": False,
                "max_epochs": 0,
                "source_scientific_fit_id_not_executed": source["fit_id"],
            }
        )
    identity = {
        "schema_version": DEV_PLAN_SCHEMA,
        "source_authorised_plan_id": scientific_plan["plan_id"],
        "execution_mode": "DEVELOPMENT_ORCHESTRATION_ONLY",
        "fits": fits,
    }
    return {
        **identity,
        "plan_id": canonical_hash(identity),
        "fit_count": len(fits),
        "scientific_training_performed": False,
        "outer_validation_accessed": False,
        "final_holdout_accessed": False,
    }


@dataclass(frozen=True)
class RunLayout:
    root: Path

    @property
    def run_manifest(self) -> Path:
        return self.root / "manifest" / "run_manifest.json"

    @property
    def fit_plan(self) -> Path:
        return self.root / "manifest" / "fit_plan.json"

    @property
    def ledger(self) -> Path:
        return self.root / "ledger" / "fit_ledger.sqlite"

    @property
    def ledger_snapshot(self) -> Path:
        return self.root / "ledger" / "fit_ledger_snapshot.json"

    @property
    def checkpoints(self) -> Path:
        return self.root / "checkpoints"

    @property
    def failures(self) -> Path:
        return self.root / "failures"

    @property
    def metrics(self) -> Path:
        return self.root / "metrics"

    @property
    def logs(self) -> Path:
        return self.root / "logs"

    @property
    def summaries(self) -> Path:
        return self.root / "summaries"

    @property
    def locks(self) -> Path:
        return self.root / "locks"

    def create(self) -> None:
        for path in (
            self.root / "manifest",
            self.root / "ledger",
            self.checkpoints,
            self.checkpoints / ".partial",
            self.failures,
            self.metrics,
            self.logs,
            self.summaries,
            self.locks,
        ):
            path.mkdir(parents=True, exist_ok=True)


class CompletionLedger:
    """Transactional per-fit completion state with plan/environment binding."""

    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        try:
            self.connection = sqlite3.connect(path)
            self.connection.row_factory = sqlite3.Row
            self.connection.execute("PRAGMA journal_mode=WAL")
            self.connection.execute("PRAGMA synchronous=FULL")
            self.connection.execute("PRAGMA foreign_keys=ON")
            self.connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS metadata (
                    key TEXT PRIMARY KEY,
                    value_json TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS fits (
                    sequence INTEGER NOT NULL UNIQUE,
                    fit_id TEXT PRIMARY KEY,
                    status TEXT NOT NULL,
                    family TEXT NOT NULL,
                    configuration_id TEXT NOT NULL,
                    stage TEXT NOT NULL,
                    horizon_hours INTEGER NOT NULL,
                    outer_fold TEXT NOT NULL,
                    seed INTEGER NOT NULL,
                    start_time_utc TEXT,
                    completion_time_utc TEXT,
                    checkpoint_path TEXT,
                    checkpoint_hash TEXT,
                    config_hash TEXT NOT NULL,
                    data_split_identity TEXT NOT NULL,
                    runtime_provenance_hash TEXT NOT NULL,
                    elapsed_seconds REAL NOT NULL DEFAULT 0,
                    attempt_count INTEGER NOT NULL DEFAULT 0,
                    failure_message TEXT,
                    result_json TEXT,
                    plan_record_json TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS events (
                    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp_utc TEXT NOT NULL,
                    fit_id TEXT,
                    event TEXT NOT NULL,
                    details_json TEXT NOT NULL
                );
                """
            )
            self.connection.commit()
        except sqlite3.DatabaseError as exc:
            raise LedgerStateError("Completion ledger is unreadable or corrupt") from exc

    def close(self) -> None:
        self.connection.close()

    def _metadata(self, key: str) -> Any | None:
        row = self.connection.execute(
            "SELECT value_json FROM metadata WHERE key=?", (key,)
        ).fetchone()
        return None if row is None else json.loads(row[0])

    def _set_metadata(self, key: str, value: Any) -> None:
        self.connection.execute(
            "INSERT INTO metadata(key,value_json) VALUES (?,?) "
            "ON CONFLICT(key) DO UPDATE SET value_json=excluded.value_json",
            (key, canonical_json_bytes(value).decode("utf-8")),
        )

    def initialize(
        self,
        plan: dict[str, Any],
        config_hash: str,
        runtime_provenance_hash: str,
    ) -> None:
        bindings = {
            "schema_version": LEDGER_SCHEMA,
            "plan_id": plan["plan_id"],
            "config_hash": config_hash,
            "runtime_provenance_hash": runtime_provenance_hash,
        }
        with self.connection:
            existing = {key: self._metadata(key) for key in bindings}
            if any(value is not None for value in existing.values()):
                if existing != bindings:
                    raise LedgerStateError("Ledger config, plan, schema, or runtime mismatch")
            else:
                for key, value in bindings.items():
                    self._set_metadata(key, value)
                self._set_metadata("global_elapsed_seconds", 0.0)
                self._set_metadata("active_session", None)
                for fit in plan["fits"]:
                    self.connection.execute(
                        """
                        INSERT INTO fits(
                            sequence,fit_id,status,family,configuration_id,stage,
                            horizon_hours,outer_fold,seed,config_hash,data_split_identity,
                            runtime_provenance_hash,plan_record_json
                        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
                        """,
                        (
                            fit["sequence"],
                            fit["fit_id"],
                            "PENDING",
                            fit["family"],
                            fit["configuration_id"],
                            fit["stage"],
                            fit["horizon_hours"],
                            fit["outer_fold"],
                            fit["seed"],
                            fit["configuration_hash"],
                            fit["data_split_identity"],
                            runtime_provenance_hash,
                            canonical_json_bytes(fit).decode("utf-8"),
                        ),
                    )
            rows = self.connection.execute(
                "SELECT sequence,fit_id,plan_record_json FROM fits ORDER BY sequence"
            ).fetchall()
            if len(rows) != len(plan["fits"]):
                raise LedgerStateError("Ledger fit count differs from plan")
            for row, fit in zip(rows, plan["fits"], strict=True):
                if row["fit_id"] != fit["fit_id"] or json.loads(row["plan_record_json"]) != fit:
                    raise LedgerStateError("Ledger fit identity/order differs from plan")

    def event(self, event: str, details: dict[str, Any], fit_id: str | None = None) -> None:
        with self.connection:
            self.connection.execute(
                "INSERT INTO events(timestamp_utc,fit_id,event,details_json) VALUES (?,?,?,?)",
                (utc_now(), fit_id, event, canonical_json_bytes(details).decode("utf-8")),
            )

    def recover_active_session(self) -> None:
        active = self._metadata("active_session")
        if active is not None:
            with self.connection:
                self._set_metadata("active_session", None)
                self.connection.execute(
                    "INSERT INTO events(timestamp_utc,fit_id,event,details_json) VALUES (?,?,?,?)",
                    (
                        utc_now(),
                        None,
                        "SESSION_RECOVERED",
                        canonical_json_bytes(active).decode("utf-8"),
                    ),
                )

    def begin_session(self) -> tuple[str, float]:
        if self._metadata("active_session") is not None:
            raise LedgerStateError("Another runner session is marked active")
        session_id = uuid.uuid4().hex
        base = float(self._metadata("global_elapsed_seconds") or 0.0)
        with self.connection:
            self._set_metadata(
                "active_session",
                {"session_id": session_id, "start_time_utc": utc_now(), "base": base},
            )
        return session_id, base

    def heartbeat_session(self, session_id: str, elapsed_since_start: float) -> None:
        active = self._metadata("active_session")
        if active is None or active["session_id"] != session_id:
            raise LedgerStateError("Runtime heartbeat does not match active session")
        with self.connection:
            self._set_metadata(
                "global_elapsed_seconds", active["base"] + max(0.0, elapsed_since_start)
            )

    def end_session(self, session_id: str, elapsed_since_start: float) -> None:
        self.heartbeat_session(session_id, elapsed_since_start)
        with self.connection:
            self._set_metadata("active_session", None)

    def global_elapsed_seconds(self) -> float:
        return float(self._metadata("global_elapsed_seconds") or 0.0)

    def charge_external_elapsed(self, seconds: float, event: str) -> None:
        """Charge guarded setup/evaluation work performed outside a fit session."""
        if seconds < 0 or not event:
            raise LedgerStateError("External elapsed-time charge is invalid")
        if self._metadata("active_session") is not None:
            raise LedgerStateError("Cannot charge external time during an active session")
        total = self.global_elapsed_seconds() + seconds
        with self.connection:
            self._set_metadata("global_elapsed_seconds", total)
            self.connection.execute(
                "INSERT INTO events(timestamp_utc,fit_id,event,details_json) VALUES (?,?,?,?)",
                (
                    utc_now(),
                    None,
                    event,
                    canonical_json_bytes(
                        {"charged_seconds": seconds, "global_elapsed_seconds": total}
                    ).decode("utf-8"),
                ),
            )

    def recover_running_fits(self) -> list[str]:
        rows = self.connection.execute("SELECT fit_id FROM fits WHERE status='RUNNING'").fetchall()
        with self.connection:
            for row in rows:
                self.connection.execute(
                    "UPDATE fits SET status='INTERRUPTED', failure_message=? WHERE fit_id=?",
                    ("Process ended before atomic checkpoint completion", row["fit_id"]),
                )
        return [row["fit_id"] for row in rows]

    def rows(self) -> list[dict[str, Any]]:
        return [
            dict(row) for row in self.connection.execute("SELECT * FROM fits ORDER BY sequence")
        ]

    def row(self, fit_id: str) -> dict[str, Any]:
        row = self.connection.execute("SELECT * FROM fits WHERE fit_id=?", (fit_id,)).fetchone()
        if row is None:
            raise LedgerStateError(f"Unknown fit ID: {fit_id}")
        return dict(row)

    def counts(self) -> dict[str, int]:
        result = {
            status: 0 for status in ("PENDING", "RUNNING", "INTERRUPTED", "FAILED", "COMPLETE")
        }
        for row in self.connection.execute("SELECT status,COUNT(*) n FROM fits GROUP BY status"):
            result[row["status"]] = int(row["n"])
        return result

    def start_fit(self, fit_id: str) -> tuple[int, float]:
        row = self.row(fit_id)
        if row["status"] not in {"PENDING", "INTERRUPTED"}:
            raise LedgerStateError(f"Fit {fit_id} cannot start from {row['status']}")
        attempt = int(row["attempt_count"]) + 1
        prior_elapsed = float(row["elapsed_seconds"])
        with self.connection:
            self.connection.execute(
                """
                UPDATE fits SET status='RUNNING',start_time_utc=?,completion_time_utc=NULL,
                    checkpoint_path=NULL,checkpoint_hash=NULL,attempt_count=?,failure_message=NULL
                WHERE fit_id=?
                """,
                (utc_now(), attempt, fit_id),
            )
        self.event(
            "FIT_STARTED", {"attempt": attempt, "prior_elapsed_seconds": prior_elapsed}, fit_id
        )
        return attempt, prior_elapsed

    def heartbeat_fit(self, fit_id: str, cumulative_elapsed: float) -> None:
        row = self.row(fit_id)
        if row["status"] != "RUNNING" or cumulative_elapsed < float(row["elapsed_seconds"]):
            raise LedgerStateError("Fit heartbeat is invalid")
        with self.connection:
            self.connection.execute(
                "UPDATE fits SET elapsed_seconds=? WHERE fit_id=?",
                (cumulative_elapsed, fit_id),
            )

    def complete_fit(
        self,
        fit_id: str,
        checkpoint_path: str,
        checkpoint_hash: str,
        cumulative_elapsed: float,
        result: dict[str, Any],
    ) -> None:
        if self.row(fit_id)["status"] not in {"RUNNING", "INTERRUPTED"}:
            raise LedgerStateError(
                "Only a running or atomically published interrupted fit can complete"
            )
        with self.connection:
            self.connection.execute(
                """
                UPDATE fits SET status='COMPLETE',completion_time_utc=?,checkpoint_path=?,
                    checkpoint_hash=?,elapsed_seconds=?,failure_message=NULL,result_json=?
                WHERE fit_id=?
                """,
                (
                    utc_now(),
                    checkpoint_path,
                    checkpoint_hash,
                    cumulative_elapsed,
                    canonical_json_bytes(result).decode("utf-8"),
                    fit_id,
                ),
            )
        self.event("FIT_COMPLETED", {"checkpoint_hash": checkpoint_hash}, fit_id)

    def interrupt_fit(self, fit_id: str, cumulative_elapsed: float, message: str) -> None:
        with self.connection:
            self.connection.execute(
                "UPDATE fits SET status='INTERRUPTED',elapsed_seconds=?,failure_message=? WHERE fit_id=?",
                (cumulative_elapsed, message, fit_id),
            )
        self.event("FIT_INTERRUPTED", {"message": message}, fit_id)

    def fail_fit(self, fit_id: str, cumulative_elapsed: float, message: str) -> None:
        with self.connection:
            self.connection.execute(
                "UPDATE fits SET status='FAILED',completion_time_utc=?,elapsed_seconds=?,failure_message=? WHERE fit_id=?",
                (utc_now(), cumulative_elapsed, message, fit_id),
            )
        self.event("FIT_FAILED", {"message": message}, fit_id)

    def result(self, fit_id: str) -> dict[str, Any]:
        row = self.row(fit_id)
        if row["status"] != "COMPLETE" or row["result_json"] is None:
            raise LedgerStateError(f"Dependency fit is incomplete: {fit_id}")
        return json.loads(row["result_json"])

    def snapshot(self) -> dict[str, Any]:
        records = []
        for row in self.rows():
            records.append(
                {
                    key: row[key]
                    for key in (
                        "sequence",
                        "fit_id",
                        "status",
                        "family",
                        "configuration_id",
                        "stage",
                        "horizon_hours",
                        "outer_fold",
                        "seed",
                        "start_time_utc",
                        "completion_time_utc",
                        "checkpoint_path",
                        "checkpoint_hash",
                        "config_hash",
                        "data_split_identity",
                        "runtime_provenance_hash",
                        "elapsed_seconds",
                        "attempt_count",
                        "failure_message",
                    )
                }
            )
        return {
            "schema_version": LEDGER_SCHEMA,
            "plan_id": self._metadata("plan_id"),
            "config_hash": self._metadata("config_hash"),
            "runtime_provenance_hash": self._metadata("runtime_provenance_hash"),
            "global_elapsed_seconds": self.global_elapsed_seconds(),
            "counts": self.counts(),
            "fits": records,
        }


def write_checkpoint_bundle_manifest(
    directory: Path,
    fit: dict[str, Any],
    runtime_provenance_hash: str,
) -> dict[str, Any]:
    """Write the completion marker last, after every checkpoint member exists."""
    if not directory.is_dir():
        raise CheckpointIntegrityError("Executor did not create a checkpoint directory")
    manifest_path = directory / "checkpoint_manifest.json"
    if manifest_path.exists():
        raise CheckpointIntegrityError("Executor must not pre-create the bundle completion marker")
    members = []
    for path in sorted(directory.rglob("*")):
        if path.is_symlink():
            raise CheckpointIntegrityError("Checkpoint symlinks are prohibited")
        if path.is_file():
            members.append(
                {
                    "path": path.relative_to(directory).as_posix(),
                    "size_bytes": path.stat().st_size,
                    "sha256": sha256_file(path),
                }
            )
    if not members:
        raise CheckpointIntegrityError("Checkpoint bundle is empty")
    manifest = {
        "schema_version": CHECKPOINT_SCHEMA,
        "complete": True,
        "fit_id": fit["fit_id"],
        "configuration_hash": fit["configuration_hash"],
        "data_split_identity": fit["data_split_identity"],
        "runtime_provenance_hash": runtime_provenance_hash,
        "members": members,
    }
    atomic_write_json(manifest_path, manifest)
    return manifest


def validate_checkpoint_bundle(
    directory: Path,
    fit: dict[str, Any],
    runtime_provenance_hash: str,
) -> str:
    manifest_path = directory / "checkpoint_manifest.json"
    try:
        manifest = read_json(manifest_path)
    except (OSError, json.JSONDecodeError) as exc:
        raise CheckpointIntegrityError("Checkpoint completion manifest is missing/corrupt") from exc
    expected = {
        "schema_version": CHECKPOINT_SCHEMA,
        "complete": True,
        "fit_id": fit["fit_id"],
        "configuration_hash": fit["configuration_hash"],
        "data_split_identity": fit["data_split_identity"],
        "runtime_provenance_hash": runtime_provenance_hash,
    }
    if any(manifest.get(key) != value for key, value in expected.items()):
        raise CheckpointIntegrityError("Checkpoint identity/config/data/runtime binding differs")
    declared = {member["path"]: member for member in manifest.get("members", [])}
    actual = {
        path.relative_to(directory).as_posix(): path
        for path in directory.rglob("*")
        if path.is_file() and path != manifest_path
    }
    if not declared or set(declared) != set(actual):
        raise CheckpointIntegrityError(
            "Checkpoint member list is incomplete or has unexpected files"
        )
    for name, path in actual.items():
        member = declared[name]
        if path.stat().st_size != member["size_bytes"] or sha256_file(path) != member["sha256"]:
            raise CheckpointIntegrityError(f"Checkpoint member checksum failed: {name}")
    return canonical_hash(manifest)


@dataclass(frozen=True)
class DiskPolicy:
    expected_typical_bytes: int
    maximum_artifact_bytes: int
    post_run_free_floor_bytes: int

    @property
    def required_start_free_bytes(self) -> int:
        return self.maximum_artifact_bytes + self.post_run_free_floor_bytes

    def snapshot(self, path: Path, current_artifact_bytes: int = 0) -> dict[str, Any]:
        usage = shutil.disk_usage(path)
        required_now = max(0, self.maximum_artifact_bytes - current_artifact_bytes)
        required_now += self.post_run_free_floor_bytes
        return {
            "volume": str(path.resolve().anchor),
            "current_free_bytes": usage.free,
            "expected_typical_bytes": self.expected_typical_bytes,
            "expected_maximum_generated_artifact_bytes": self.maximum_artifact_bytes,
            "required_post_run_free_floor_bytes": self.post_run_free_floor_bytes,
            "required_current_free_bytes": required_now,
            "safe": usage.free >= required_now,
        }

    def assert_safe(self, path: Path, current_artifact_bytes: int = 0) -> dict[str, Any]:
        snapshot = self.snapshot(path, current_artifact_bytes)
        if not snapshot["safe"]:
            raise ResourceConditionError(
                "Insufficient disk headroom for atomic checkpoints and floor"
            )
        return snapshot


@dataclass(frozen=True)
class BudgetPolicy:
    global_ceiling_seconds: float
    tcn_training_seconds: float
    variable_multiplier: float
    tcn_fixed_seconds: float
    reserved_following_family_seconds: float
    per_fit_ceiling_seconds: float
    rss_ceiling_bytes: int
    planned_fit_count: int = 91

    @property
    def planned_training_seconds_per_fit(self) -> float:
        if self.planned_fit_count <= 0:
            raise ValueError("planned_fit_count must be positive")
        return self.tcn_training_seconds / self.planned_fit_count

    def snapshot(self, ledger: CompletionLedger) -> dict[str, Any]:
        rows = ledger.rows()
        complete = [row for row in rows if row["status"] == "COMPLETE"]
        remaining = len(rows) - len(complete)
        planned_completed = len(complete) * self.planned_training_seconds_per_fit
        observed_completed = sum(float(row["elapsed_seconds"]) for row in complete)
        observed_factor = (
            observed_completed / planned_completed
            if planned_completed > 0
            else self.variable_multiplier
        )
        projection_factor = max(self.variable_multiplier, observed_factor)
        remaining_tcn = remaining * self.planned_training_seconds_per_fit * projection_factor
        if remaining:
            remaining_tcn += self.tcn_fixed_seconds
        elapsed = ledger.global_elapsed_seconds()
        projected_global = elapsed + remaining_tcn + self.reserved_following_family_seconds
        return {
            "completed_fit_count": len(complete),
            "remaining_fit_count": remaining,
            "failed_fit_count": sum(row["status"] == "FAILED" for row in rows),
            "interrupted_fit_count": sum(row["status"] == "INTERRUPTED" for row in rows),
            "accounted_global_elapsed_seconds": elapsed,
            "observed_completed_fit_seconds": observed_completed,
            "observed_to_planned_training_factor": observed_factor,
            "projection_factor": projection_factor,
            "estimated_remaining_tcn_seconds": remaining_tcn,
            "reserved_gru_seconds": self.reserved_following_family_seconds,
            "estimated_remaining_global_seconds": remaining_tcn
            + self.reserved_following_family_seconds,
            "projected_global_runtime_seconds": projected_global,
            "budget_ceiling_seconds": self.global_ceiling_seconds,
            "remaining_safety_margin_seconds": self.global_ceiling_seconds - projected_global,
            "safe": projected_global <= self.global_ceiling_seconds,
        }

    def assert_safe(self, ledger: CompletionLedger) -> dict[str, Any]:
        snapshot = self.snapshot(ledger)
        if not snapshot["safe"]:
            raise ResourceConditionError(
                "Projected global Phase 5B runtime exceeds the 48-hour budget"
            )
        return snapshot


def directory_size(path: Path) -> int:
    return sum(item.stat().st_size for item in path.rglob("*") if item.is_file())


def _windows_rss_reader():
    """Initialize Windows types/API once; POINTER caches each distinct type forever."""
    import ctypes

    class ProcessMemoryCounters(ctypes.Structure):
        _fields_ = [
            ("cb", ctypes.c_ulong),
            ("PageFaultCount", ctypes.c_ulong),
            ("PeakWorkingSetSize", ctypes.c_size_t),
            ("WorkingSetSize", ctypes.c_size_t),
            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
            ("PagefileUsage", ctypes.c_size_t),
            ("PeakPagefileUsage", ctypes.c_size_t),
        ]

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    kernel32.GetCurrentProcess.restype = ctypes.c_void_p
    psapi.GetProcessMemoryInfo.argtypes = [
        ctypes.c_void_p,
        ctypes.POINTER(ProcessMemoryCounters),
        ctypes.c_ulong,
    ]
    psapi.GetProcessMemoryInfo.restype = ctypes.c_int

    def read() -> int:
        counters = ProcessMemoryCounters()
        counters.cb = ctypes.sizeof(counters)
        if not psapi.GetProcessMemoryInfo(
            kernel32.GetCurrentProcess(), ctypes.byref(counters), counters.cb
        ):
            raise ResourceConditionError("Windows RSS measurement failed; execution blocked")
        return int(counters.WorkingSetSize)

    return read


def current_rss_bytes() -> int | None:
    """Read process RSS without importing deployment scripts or adding dependencies."""
    if sys.platform == "win32":
        reader = getattr(current_rss_bytes, "_windows_reader", None)
        if reader is None:
            reader = _windows_rss_reader()
            current_rss_bytes._windows_reader = reader
        return reader()
    status = Path("/proc/self/status")
    if status.is_file():
        for line in status.read_text(encoding="utf-8").splitlines():
            if line.startswith("VmRSS:"):
                return int(line.split()[1]) * 1024
    return None


@dataclass
class FitContext:
    fit: dict[str, Any]
    ledger: CompletionLedger
    budget: BudgetPolicy
    disk: DiskPolicy
    layout: RunLayout
    session_id: str
    session_started: float
    prior_fit_elapsed: float
    attempt_started: float
    _last_persist: float = field(default=0.0, init=False)
    _last_disk_check: float = field(default=0.0, init=False)
    _last_reported_epoch: int = field(default=0, init=False)

    def heartbeat(self, details: dict[str, Any] | None = None) -> dict[str, Any]:
        now = time.perf_counter()
        attempt_elapsed = now - self.attempt_started
        cumulative = self.prior_fit_elapsed + attempt_elapsed
        event = None if details is None else details.get("event")
        if details is not None and "epoch" in details:
            epoch = details["epoch"]
            if (
                type(epoch) is not int
                or epoch < self._last_reported_epoch
                or not 1 <= epoch <= int(self.fit["max_epochs"])
            ):
                raise ResourceConditionError(
                    "Executor epoch progress differs from the frozen per-fit limit"
                )
            self._last_reported_epoch = epoch
        force = event in {"epoch_complete", "executor_complete"}
        if force or now - self._last_persist >= 5:
            self.ledger.heartbeat_fit(self.fit["fit_id"], cumulative)
            self.ledger.heartbeat_session(self.session_id, now - self.session_started)
            self._last_persist = now
        if cumulative > self.budget.per_fit_ceiling_seconds:
            raise ResourceConditionError("Two-hour per-fit wall-clock ceiling reached")
        if self.ledger.global_elapsed_seconds() + max(0.0, now - self._last_persist) > (
            self.budget.global_ceiling_seconds
        ):
            raise ResourceConditionError("Global Phase 5B wall-clock ceiling reached")
        rss = current_rss_bytes()
        if rss is not None and rss > self.budget.rss_ceiling_bytes:
            raise ResourceConditionError("12 GiB process RSS ceiling reached")
        disk = None
        if force or now - self._last_disk_check >= 60:
            size = directory_size(self.layout.root)
            if size > self.disk.maximum_artifact_bytes:
                raise ResourceConditionError("5 GiB new-run artifact ceiling reached")
            disk = self.disk.assert_safe(self.layout.root, size)
            self._last_disk_check = now
        budget = self.budget.assert_safe(self.ledger)
        if details:
            self.ledger.event("FIT_HEARTBEAT", details, self.fit["fit_id"])
        return {"fit_elapsed_seconds": cumulative, "rss_bytes": rss, "disk": disk, "budget": budget}


Executor = Callable[[dict[str, Any], Path, FitContext], dict[str, Any]]


class LongRunOrchestrator:
    """Execute a fixed plan sequentially with durable fail-closed state."""

    def __init__(
        self,
        layout: RunLayout,
        plan: dict[str, Any],
        config_hash: str,
        runtime_provenance: dict[str, Any],
        budget: BudgetPolicy,
        disk: DiskPolicy,
        execution_mode: str,
        scientific_execution_authorised: bool = False,
    ) -> None:
        self.layout = layout
        self.plan = plan
        self.config_hash = config_hash
        self.runtime_provenance = runtime_provenance
        self.runtime_hash = canonical_hash(runtime_provenance)
        self.budget = budget
        self.disk = disk
        self.execution_mode = execution_mode
        self.scientific_execution_authorised = scientific_execution_authorised
        self.fit_by_id = {fit["fit_id"]: fit for fit in plan["fits"]}
        if len(self.fit_by_id) != len(plan["fits"]):
            raise PlanMismatchError("Duplicate fit ID")
        layout.create()
        self._write_or_validate_manifest()
        self.ledger = CompletionLedger(layout.ledger)
        self.ledger.initialize(plan, config_hash, self.runtime_hash)
        self.ledger.recover_active_session()
        recovered = self.ledger.recover_running_fits()
        self._recover_checkpoint_state(recovered)
        self.validate_completed_checkpoints()
        self.write_snapshot()

    def close(self) -> None:
        self.ledger.close()

    def _write_or_validate_manifest(self) -> None:
        manifest = {
            "schema_version": RUN_MANIFEST_SCHEMA,
            "execution_mode": self.execution_mode,
            "scientific_execution_authorised": self.scientific_execution_authorised,
            "plan_id": self.plan["plan_id"],
            "config_hash": self.config_hash,
            "runtime_provenance_hash": self.runtime_hash,
            "runtime_provenance": self.runtime_provenance,
            "output_layout": {
                "manifest": "manifest/",
                "ledger": "ledger/fit_ledger.sqlite",
                "checkpoints": "checkpoints/<fit_id>/",
                "metrics": "metrics/",
                "logs": "logs/",
                "failures": "failures/",
                "summaries": "summaries/",
                "family_locks": "locks/",
            },
            "outer_score_release_requires_family_lock": True,
            "final_holdout_access_allowed": False,
        }
        for path, value in (
            (self.layout.run_manifest, manifest),
            (self.layout.fit_plan, self.plan),
        ):
            if path.exists():
                if read_json(path) != value:
                    raise LedgerStateError(f"Existing run manifest differs: {path}")
            else:
                atomic_write_json(path, value)

    def _recover_checkpoint_state(self, recovered: Iterable[str]) -> None:
        for fit_id in recovered:
            fit = self.fit_by_id[fit_id]
            final = self.layout.checkpoints / fit_id
            if final.exists():
                # Crash after atomic directory publication but before ledger commit.
                checkpoint_hash = validate_checkpoint_bundle(final, fit, self.runtime_hash)
                row = self.ledger.row(fit_id)
                self.ledger.complete_fit(
                    fit_id,
                    final.relative_to(self.layout.root).as_posix(),
                    checkpoint_hash,
                    float(row["elapsed_seconds"]),
                    {"recovered_after_atomic_publish": True},
                )
        partial_root = self.layout.checkpoints / ".partial"
        for partial in sorted(partial_root.iterdir()):
            if not partial.is_dir():
                raise CheckpointIntegrityError("Unexpected non-directory checkpoint partial")
            quarantine = self.layout.failures / f"{partial.name}.interrupted"
            if quarantine.exists():
                raise CheckpointIntegrityError("Checkpoint quarantine collision")
            os.replace(partial, quarantine)

    def write_snapshot(self) -> None:
        atomic_write_json(self.layout.ledger_snapshot, self.ledger.snapshot())

    def validate_completed_checkpoints(self) -> int:
        count = 0
        for row in self.ledger.rows():
            if row["status"] != "COMPLETE":
                continue
            fit = self.fit_by_id[row["fit_id"]]
            if row["checkpoint_path"] is None:
                raise CheckpointIntegrityError("Complete ledger row has no checkpoint path")
            directory = self.layout.root / row["checkpoint_path"]
            actual_hash = validate_checkpoint_bundle(directory, fit, self.runtime_hash)
            if actual_hash != row["checkpoint_hash"]:
                raise CheckpointIntegrityError("Ledger checkpoint hash differs")
            count += 1
        return count

    def budget_report(self) -> dict[str, Any]:
        size = directory_size(self.layout.root)
        return {
            "schema_version": "phase5b_runtime_preflight_v1",
            "plan_id": self.plan["plan_id"],
            "execution_mode": self.execution_mode,
            "fit_counts": self.ledger.counts(),
            "budget": self.budget.snapshot(self.ledger),
            "disk": self.disk.snapshot(self.layout.root, size),
            "current_run_artifact_bytes": size,
            "outer_scores_released": False,
            "final_holdout_accessed": False,
        }

    @staticmethod
    def _assert_result_nonadaptive(fit: dict[str, Any], result: dict[str, Any]) -> None:
        lowered = {str(key).lower() for key in result}
        score_like = lowered & OUTER_SCORE_KEYS
        score_like.update(
            key
            for key in lowered
            if "outer" in key and any(token in key for token in ("metric", "score", "mae", "rmse"))
        )
        if fit["stage"] in {"outer_refit", "repeat"} and score_like:
            raise LedgerStateError(
                "Outer score/metric cannot enter fit completion or selection state"
            )
        if result.get("plan_mutated") or result.get("seed_selected"):
            raise LedgerStateError("Fit result attempted to mutate the frozen plan")
        if fit["scientific_fit"]:
            if result.get("fit_id") != fit["fit_id"]:
                raise LedgerStateError("Scientific result does not identify the frozen fit")
            epochs_completed = result.get("epochs_completed")
            if type(epochs_completed) is not int or not 1 <= epochs_completed <= int(
                fit["max_epochs"]
            ):
                raise LedgerStateError(
                    "Scientific result epoch accounting exceeds the frozen fit limit"
                )
            if result.get("outer_validation_used") is not False:
                raise LedgerStateError("Scientific fit completion cannot include outer evaluation")

    def _assert_dependencies_complete(self, fit: dict[str, Any]) -> None:
        for key in ("epoch_source_fit_id", "repeat_of_fit_id"):
            dependency = fit.get(key)
            if dependency is not None and self.ledger.row(dependency)["status"] != "COMPLETE":
                raise LedgerStateError(f"Fit dependency is incomplete: {dependency}")

    def run(self, executor: Executor, max_completions: int | None = None) -> dict[str, Any]:
        if max_completions is not None and max_completions < 0:
            raise ValueError("max_completions must be nonnegative")
        if self.plan["schema_version"] == PLAN_SCHEMA and not self.scientific_execution_authorised:
            raise LedgerStateError(
                "Scientific execution is blocked until a separately authorised P1.6B task"
            )
        self.validate_completed_checkpoints()
        self.disk.assert_safe(self.layout.root, directory_size(self.layout.root))
        self.budget.assert_safe(self.ledger)
        session_id, _ = self.ledger.begin_session()
        session_started = time.perf_counter()
        completed_this_session = 0
        skipped = self.ledger.counts()["COMPLETE"]
        try:
            for fit in self.plan["fits"]:
                row = self.ledger.row(fit["fit_id"])
                if row["status"] == "COMPLETE":
                    continue
                if row["status"] == "FAILED":
                    raise LedgerStateError(
                        "Failed fit blocks dependent execution; no automatic retry"
                    )
                self._assert_dependencies_complete(fit)
                if max_completions is not None and completed_this_session >= max_completions:
                    break
                self.budget.assert_safe(self.ledger)
                self.disk.assert_safe(self.layout.root, directory_size(self.layout.root))
                _, prior_elapsed = self.ledger.start_fit(fit["fit_id"])
                attempt_started = time.perf_counter()
                staging = (
                    self.layout.checkpoints
                    / ".partial"
                    / (f"{fit['fit_id']}.attempt-{self.ledger.row(fit['fit_id'])['attempt_count']}")
                )
                if staging.exists():
                    raise CheckpointIntegrityError("Staging checkpoint path already exists")
                context = FitContext(
                    fit=fit,
                    ledger=self.ledger,
                    budget=self.budget,
                    disk=self.disk,
                    layout=self.layout,
                    session_id=session_id,
                    session_started=session_started,
                    prior_fit_elapsed=prior_elapsed,
                    attempt_started=attempt_started,
                )
                try:
                    result = executor(fit, staging, context)
                    self._assert_result_nonadaptive(fit, result)
                    context.heartbeat({"event": "executor_complete"})
                    write_checkpoint_bundle_manifest(staging, fit, self.runtime_hash)
                    checkpoint_hash = validate_checkpoint_bundle(staging, fit, self.runtime_hash)
                    final = self.layout.checkpoints / fit["fit_id"]
                    if final.exists():
                        raise CheckpointIntegrityError("Final checkpoint already exists")
                    os.replace(staging, final)
                    cumulative = prior_elapsed + (time.perf_counter() - attempt_started)
                    self.ledger.complete_fit(
                        fit["fit_id"],
                        final.relative_to(self.layout.root).as_posix(),
                        checkpoint_hash,
                        cumulative,
                        result,
                    )
                    completed_this_session += 1
                    self.write_snapshot()
                except (PlannedInterruption, ResourceConditionError) as exc:
                    cumulative = prior_elapsed + (time.perf_counter() - attempt_started)
                    self.ledger.interrupt_fit(fit["fit_id"], cumulative, str(exc))
                    self._quarantine_staging(staging, fit["fit_id"], "interrupted")
                    self.write_snapshot()
                    raise
                except Exception as exc:
                    cumulative = prior_elapsed + (time.perf_counter() - attempt_started)
                    self.ledger.fail_fit(fit["fit_id"], cumulative, f"{type(exc).__name__}: {exc}")
                    self._quarantine_staging(staging, fit["fit_id"], "failed")
                    atomic_write_json(
                        self.layout.failures / f"{fit['fit_id']}.failure.json",
                        {
                            "fit_id": fit["fit_id"],
                            "time_utc": utc_now(),
                            "error_type": type(exc).__name__,
                            "message": str(exc),
                            "automatic_retry_allowed": False,
                        },
                    )
                    self.write_snapshot()
                    raise
            elapsed = time.perf_counter() - session_started
            self.ledger.end_session(session_id, elapsed)
            session_id = ""
            self.write_snapshot()
            return {
                "completed_this_session": completed_this_session,
                "completed_fit_count": self.ledger.counts()["COMPLETE"],
                "remaining_fit_count": len(self.plan["fits"]) - self.ledger.counts()["COMPLETE"],
                "skipped_completed_fit_count": skipped,
                "stopped_after_max_completions": max_completions is not None
                and completed_this_session >= max_completions,
            }
        finally:
            if session_id:
                try:
                    self.ledger.end_session(session_id, time.perf_counter() - session_started)
                except LedgerStateError:
                    pass

    def _quarantine_staging(self, staging: Path, fit_id: str, suffix: str) -> None:
        if not staging.exists():
            return
        target = self.layout.failures / f"{fit_id}.attempt-{uuid.uuid4().hex}.{suffix}"
        os.replace(staging, target)

    def create_family_lock(self) -> dict[str, Any]:
        if self.plan["schema_version"] != PLAN_SCHEMA:
            raise LedgerStateError(
                "Development fixture plan cannot create a scientific family lock"
            )
        if self.ledger.counts() != {
            "PENDING": 0,
            "RUNNING": 0,
            "INTERRUPTED": 0,
            "FAILED": 0,
            "COMPLETE": 91,
        }:
            raise LedgerStateError("All 91 TCN fits must be complete before family lock")
        self.validate_completed_checkpoints()
        rows = self.ledger.rows()
        lock = {
            "schema_version": "phase5b_tcn_family_lock_v1",
            "plan_id": self.plan["plan_id"],
            "config_hash": self.config_hash,
            "runtime_provenance_hash": self.runtime_hash,
            "fit_count": 91,
            "checkpoint_hashes": [row["checkpoint_hash"] for row in rows],
            "created_at_utc": utc_now(),
            "outer_scores_released": False,
        }
        lock["lock_hash"] = canonical_hash({k: v for k, v in lock.items() if k != "lock_hash"})
        path = self.layout.locks / "tcn_family.lock.json"
        if path.exists():
            existing = read_json(path)
            # Timestamp is allowed to differ only if no prior valid lock exists.
            if (
                existing["plan_id"] != lock["plan_id"]
                or existing["checkpoint_hashes"] != lock["checkpoint_hashes"]
            ):
                raise LedgerStateError("Existing family lock differs")
            return existing
        atomic_write_json(path, lock)
        return lock

    def assert_outer_score_release_allowed(self) -> dict[str, Any]:
        path = self.layout.locks / "tcn_family.lock.json"
        if not path.exists():
            raise LedgerStateError(
                "Outer score release blocked until the complete family is locked"
            )
        lock = read_json(path)
        expected_hash = canonical_hash({k: v for k, v in lock.items() if k != "lock_hash"})
        if lock.get("lock_hash") != expected_hash or lock.get("outer_scores_released") is not False:
            raise LedgerStateError("Family lock is invalid")
        self.create_family_lock()
        return lock


def development_executor(fit: dict[str, Any], staging: Path, context: FitContext) -> dict[str, Any]:
    """Tiny deterministic no-model/no-data checkpoint used only for P1.6A proof."""
    if fit["scientific_fit"] or fit["execution_mode"] != "DEVELOPMENT_ORCHESTRATION_ONLY":
        raise ValueError("Development executor refuses scientific fits")
    staging.mkdir(parents=True, exist_ok=False)
    atomic_write_json(
        staging / "fixture.json",
        {
            "fit_id": fit["fit_id"],
            "sequence": fit["sequence"],
            "development_only": True,
            "model_trained": False,
            "observational_data_read": False,
            "outer_validation_accessed": False,
            "final_holdout_accessed": False,
        },
    )
    context.heartbeat({"event": "development_fixture_checkpoint_written"})
    return {
        "development_only": True,
        "model_trained": False,
        "outer_validation_accessed": False,
        "final_holdout_accessed": False,
    }

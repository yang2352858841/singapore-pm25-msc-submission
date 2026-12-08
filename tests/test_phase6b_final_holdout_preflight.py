"""Holdout-safe tests for the Phase 6B metadata-only preflight."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from pm25_forecasting.evaluation import final_holdout

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs" / "phase6b_final_evaluation_v2.json"
HISTORICAL_CONFIG = ROOT / "configs" / "phase6b_final_evaluation_v1.json"
OLD_ACKNOWLEDGEMENT = (
    "AUTHORISE_PHASE6A_FG0_PM25_FINAL_EVALUATION_V1_"
    "SUPERVISOR_FG0_FALLBACK_CONFIRMED_STRATEGY_"
    "311e1ce54068c8c9b3aaf9149ab9bf9d727d2568459aafaf16b3c89a27da7a0c"
)


def test_dry_run_never_calls_pandas_input_loader(monkeypatch: pytest.MonkeyPatch) -> None:
    def prohibited_read(*args: object, **kwargs: object) -> None:
        raise AssertionError("dry-run attempted to load a tabular input")

    monkeypatch.setattr(final_holdout.pd, "read_csv", prohibited_read)
    original_open = Path.open
    input_path = ROOT / "data" / "processed" / "pm25" / "pm25_regional_hourly_wide.csv"

    def guarded_open(path: Path, *args: object, **kwargs: object):  # type: ignore[no-untyped-def]
        if path.resolve() == input_path.resolve():
            raise AssertionError("dry-run attempted to open the holdout-bearing input")
        return original_open(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", guarded_open)
    result = final_holdout.build_preflight(ROOT, CONFIG)

    assert result["mode"] == "NO_HOLDOUT_ACCESS_DRY_RUN"
    assert result["scientific_final_evaluation_count"] == 0
    assert result["holdout_access"]["input_opened"] is False
    assert result["holdout_access"]["final_holdout_rows_loaded"] == 0
    assert result["holdout_access"]["final_holdout_rows_scored"] == 0
    assert result["holdout_access"]["input_container_hashed"] is False
    assert result["output_state"]["release_directory_absent"] is False
    assert result["output_state"]["execution_lock_absent"] is False
    assert result["readiness"]["technical_runner_ready"] is False
    assert result["readiness"]["classification"] == "BLOCKED"
    assert result["readiness"]["ready_for_separate_one_time_authorisation"] is False
    assert result["readiness"]["one_time_authorisation_already_granted"] is False
    assert result["governance_amendment"]["supervisor_approval_claimed"] is False


def test_frozen_contract_identities_match_authority() -> None:
    validated = final_holdout.validate_frozen_contract(ROOT, CONFIG)
    config = validated["config"]

    assert config["protocol_id"] == "phase6a_fg0_pm25_final_evaluation_v1"
    assert config["model"]["parameter_set_id"] == "xgb_p03_deeper_regularized"
    assert config["model"]["seed"] == 20260713
    assert config["model"]["fit_count"] == 3
    assert len(validated["feature_names"]) == 96
    assert final_holdout.canonical_feature_hash(validated["feature_names"]) == (
        "9fba69ac579fd1d88ccff18783376444a723b0ccf34991a148958bcda47f74b4"
    )
    assert config["population"]["horizons_hours"] == [1, 3, 6]
    assert config["population"]["shared_embargo_hours"] == 6


def test_execution_and_recovery_require_exact_acknowledgements() -> None:
    with pytest.raises(PermissionError, match="Exact Phase 6"):
        final_holdout.execute_once(ROOT, CONFIG, None)
    with pytest.raises(PermissionError, match="Exact recovery-only"):
        final_holdout.recover_publication(ROOT, CONFIG, None)


def test_old_supervisor_confirmation_acknowledgement_is_retired() -> None:
    with pytest.raises(PermissionError, match="Retired supervisor-confirmation"):
        final_holdout.execute_once(ROOT, CONFIG, OLD_ACKNOWLEDGEMENT)
    with pytest.raises(PermissionError, match="Retired supervisor-confirmation"):
        final_holdout.execute_once(ROOT, HISTORICAL_CONFIG, OLD_ACKNOWLEDGEMENT)


def test_v2_changes_only_governance_and_acknowledgement_fields() -> None:
    v1 = json.loads(HISTORICAL_CONFIG.read_text(encoding="utf-8"))
    v2 = json.loads(CONFIG.read_text(encoding="utf-8"))
    scientific_sections = (
        "protocol_id",
        "strategy_freeze",
        "model",
        "feature_contract",
        "population",
        "input",
        "metrics",
        "prohibited_routes",
        "publication",
        "post_score_rules",
    )
    for section in scientific_sections:
        assert v2[section] == v1[section]
    assert hashlib.sha256(HISTORICAL_CONFIG.read_bytes()).hexdigest() == (
        "985947e17d19cf7bd9e30bf629e61f501bfa71edd33d647fc81511dfd21c6bc8"
    )

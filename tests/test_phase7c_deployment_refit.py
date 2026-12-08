"""Integrity and compatibility tests for the Phase 7C deployment-only FG0 refit."""

from __future__ import annotations

import copy
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.config import load_json_config
from pm25_forecasting.data.historical_pm25 import REGIONS
from pm25_forecasting.data.live_pm25 import LivePM25Capture, OfficialPM25Item
from pm25_forecasting.forecasting.live import forecast_live_capture, load_live_config
from pm25_forecasting.forecasting.runtime import (
    canonical_feature_hash,
    load_verified_deployment_model_pack,
    load_verified_model_pack,
    sha256_file,
)

SGT = ZoneInfo("Asia/Singapore")
DEPLOYMENT_IDENTITY = "fg0_pm25_deployment_refit_v1"
SCIENTIFIC_IDENTITY = "phase6a_fg0_pm25_final_evaluation_v1"
FEATURE_HASH = "9fba69ac579fd1d88ccff18783376444a723b0ccf34991a148958bcda47f74b4"
LIVE_CONFIG_PATH = ROOT / "configs" / "live_pm25_runtime_v1.json"
REPLAY_CONFIG_PATH = ROOT / "configs" / "forecast_vertical_slice_v0.json"
PACK_MANIFEST_PATH = (
    ROOT / "models" / "deployment" / DEPLOYMENT_IDENTITY / "manifest.json"
)
REPORT_MANIFEST_PATH = ROOT / "reports" / "tables" / "phase7c_fg0_deployment_refit_manifest.json"


def _capture() -> LivePM25Capture:
    latest = datetime(2026, 9, 19, 0, 0, tzinfo=SGT)
    start = latest - timedelta(hours=167)
    history = tuple(
        OfficialPM25Item(
            observation_time=start + timedelta(hours=offset),
            updated_time=start + timedelta(hours=offset, minutes=15),
            values=tuple(
                (region, float(8 + region_index + offset % 11))
                for region_index, region in enumerate(REGIONS)
            ),
        )
        for offset in range(168)
    )
    return LivePM25Capture(
        source_id="data_gov_sg_nea_pm25_v2",
        source_name="Official data.gov.sg / NEA PM2.5 real-time API",
        source_url="https://api-open.data.gov.sg/v2/real-time/api/pm25",
        endpoint_identity="GET /v2/real-time/api/pm25",
        retrieved_at=latest + timedelta(minutes=15),
        source_status="OFFICIAL",
        fallback_status="NOT_USED",
        latest=history[-1],
        history=history,
        unit="ug/m3",
    )


def test_deployment_pack_is_exactly_three_verified_fg0_models() -> None:
    live_config = load_live_config(LIVE_CONFIG_PATH, root=ROOT)
    replay_config = load_json_config(REPLAY_CONFIG_PATH)
    pack = load_verified_deployment_model_pack(
        ROOT,
        replay_config,
        live_config["runtime"]["deployment_model_pack"],
    )

    assert pack.manifest["manifest_version"] == DEPLOYMENT_IDENTITY
    assert pack.manifest["scientific_model_identity"] == SCIENTIFIC_IDENTITY
    assert DEPLOYMENT_IDENTITY != SCIENTIFIC_IDENTITY
    assert pack.manifest["fit_count"] == 3
    assert pack.manifest["hyperparameter_search_count"] == 0
    assert pack.manifest["early_stopping_used"] is False
    assert pack.manifest["former_final_holdout_observations_in_training"] is True
    assert tuple(pack.boosters) == (1, 3, 6)
    assert len(pack.ordered_feature_names) == 96
    assert canonical_feature_hash(pack.ordered_feature_names) == FEATURE_HASH


def test_training_population_is_maximal_observed_and_horizon_purged() -> None:
    manifest = load_json_config(PACK_MANIFEST_PATH)
    rows = {int(row["horizon_hours"]): row for row in manifest["horizons"]}
    assert {
        horizon: row["training_rows"] for horizon, row in rows.items()
    } == {1: 533245, 3: 533235, 6: 533220}
    assert {
        horizon: row["issue_time_end_sgt"] for horizon, row in rows.items()
    } == {
        1: "2026-05-31T23:00:00+08:00",
        3: "2026-05-31T21:00:00+08:00",
        6: "2026-05-31T18:00:00+08:00",
    }
    assert {row["target_time_end_sgt"] for row in rows.values()} == {
        "2026-06-01T00:00:00+08:00"
    }
    assert all(
        row["persisted_prediction_max_abs_difference"] == 0.0
        for row in rows.values()
    )


def test_scientific_release_hashes_remain_identical_to_recorded_snapshot() -> None:
    manifest = load_json_config(REPORT_MANIFEST_PATH)
    protected = manifest["protected_scientific_release"]
    release = ROOT / protected["directory"]
    execution = release / "execution_manifest.json"
    validation = ROOT / "reports" / "tables" / "phase6c_final_holdout_release_manifest.json"
    assert sha256_file(execution) == protected["execution_manifest_sha256"]
    assert sha256_file(validation) == protected["release_validation_manifest_sha256"]
    assert all(
        sha256_file(release / relative_path) == expected_hash
        for relative_path, expected_hash in protected["member_sha256"].items()
    )
    assert manifest["final_scientific_release_modified"] is False


def test_historical_replay_pack_and_loader_remain_separate() -> None:
    replay_config = load_json_config(REPLAY_CONFIG_PATH)
    pack = load_verified_model_pack(ROOT, replay_config)
    assert replay_config["model_pack"]["manifest_version"] == (
        "strict_replay_fg0_fold06_model_pack_v1"
    )
    assert pack.manifest["manifest_version"] == "strict_replay_fg0_fold06_model_pack_v1"
    assert pack.pack_path != PACK_MANIFEST_PATH.parent


def test_fixed_capture_is_deterministic_under_both_runtime_paths() -> None:
    deployment_config = load_live_config(LIVE_CONFIG_PATH, root=ROOT)
    strict_config = copy.deepcopy(deployment_config)
    strict_config["runtime"].update(
        {
            "model_pack_mode": "STRICT_REPLAY_COMPATIBILITY_TEST",
            "operational_model_identity": "strict_replay_fg0_fold06_model_pack_v1",
            "operational_model_role": "DEVELOPMENT_FOLD_MODEL_USED_FOR_COMPATIBILITY_TEST",
            "deployment_refit_performed": False,
        }
    )

    deployment_first = forecast_live_capture(
        _capture(), live_config=deployment_config, root=ROOT
    )
    deployment_second = forecast_live_capture(
        _capture(), live_config=deployment_config, root=ROOT
    )
    strict_first = forecast_live_capture(_capture(), live_config=strict_config, root=ROOT)
    strict_second = forecast_live_capture(_capture(), live_config=strict_config, root=ROOT)

    for first, second, identity in (
        (deployment_first, deployment_second, DEPLOYMENT_IDENTITY),
        (strict_first, strict_second, "strict_replay_fg0_fold06_model_pack_v1"),
    ):
        result = first.forecast_result
        assert result.schema_version == "forecast_result_v1"
        assert result.regions == tuple(REGIONS)
        assert result.forecast_horizons_hours == (1, 3, 6)
        assert len(result.current_historical_pm25) == 5
        assert len(result.forecasts) == 15
        assert first.model_identity["operational_runtime_model"] == identity
        assert result.forecasts == second.forecast_result.forecasts
        assert first.to_json() == second.to_json()

    assert deployment_first.model_identity["scientific_final_evaluation_model"] == (
        SCIENTIFIC_IDENTITY
    )
    assert deployment_first.model_identity["deployment_refit_performed"] is True
    assert strict_first.model_identity["deployment_refit_performed"] is False
    assert json.loads(deployment_first.to_json())["forecast_result"]["mode"] == "LIVE"

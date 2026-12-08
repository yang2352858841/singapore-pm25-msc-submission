"""Holdout-independent tests for Phase 7A official live ingestion and runtime."""

from __future__ import annotations

import copy
import json
import sys
import urllib.parse
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.config import load_json_config
from pm25_forecasting.data.historical_pm25 import REGIONS
from pm25_forecasting.data.live_pm25 import (
    LivePM25Capture,
    LivePM25SourceError,
    OfficialPM25Item,
    fetch_official_pm25_history,
    fetch_official_pm25_latest,
    normalize_region_values,
    parse_official_pm25_payload,
)
from pm25_forecasting.forecasting.contracts import ForecastResult
from pm25_forecasting.forecasting.live import (
    LivePM25RuntimeError,
    classify_freshness,
    check_live_source_latest,
    forecast_live_capture,
    load_live_config,
)
from pm25_forecasting.forecasting.runtime import canonical_feature_hash

SGT = ZoneInfo("Asia/Singapore")
CONFIG_PATH = ROOT / "configs" / "live_pm25_runtime_v1.json"


def _values(offset: int) -> tuple[tuple[str, float], ...]:
    return tuple(
        (region, float(8 + region_index + (offset % 11)))
        for region_index, region in enumerate(REGIONS)
    )


def _history(latest: datetime) -> tuple[OfficialPM25Item, ...]:
    start = latest - timedelta(hours=167)
    return tuple(
        OfficialPM25Item(
            observation_time=start + timedelta(hours=offset),
            updated_time=start + timedelta(hours=offset, minutes=15),
            values=_values(offset),
        )
        for offset in range(168)
    )


def _capture(*, stale: bool = False, history_rows: int = 168) -> LivePM25Capture:
    latest = datetime(2026, 9, 19, 0, 0, tzinfo=SGT)
    history = _history(latest)[-history_rows:]
    return LivePM25Capture(
        source_id="data_gov_sg_nea_pm25_v2",
        source_name="Official data.gov.sg / NEA PM2.5 real-time API",
        source_url="https://api-open.data.gov.sg/v2/real-time/api/pm25",
        endpoint_identity="GET /v2/real-time/api/pm25",
        retrieved_at=latest + timedelta(hours=2 if stale else 0, minutes=15),
        source_status="OFFICIAL",
        fallback_status="NOT_USED",
        latest=history[-1],
        history=history,
        unit="ug/m3",
    )


def _payload(items: tuple[OfficialPM25Item, ...]) -> dict[str, object]:
    return {
        "code": 0,
        "data": {
            "regionMetadata": [{"name": region} for region in REGIONS],
            "items": [
                {
                    "date": item.observation_time.date().isoformat(),
                    "timestamp": item.observation_time.isoformat(),
                    "updatedTimestamp": item.updated_time.isoformat(),
                    "readings": {"pm25_one_hourly": item.value_by_region()},
                }
                for item in items
            ],
        },
        "errorMsg": "",
    }


def test_official_source_parser_preserves_timestamp_regions_and_values() -> None:
    item = _history(datetime(2026, 9, 19, 0, 0, tzinfo=SGT))[-1]
    parsed = parse_official_pm25_payload(_payload((item,)))
    assert parsed == (item,)
    assert tuple(parsed[0].value_by_region()) == tuple(REGIONS)
    assert parsed[0].observation_time.isoformat() == "2026-09-19T00:00:00+08:00"
    assert parsed[0].updated_time.isoformat() == "2026-09-19T00:15:00+08:00"


def test_region_normalisation_is_canonical_and_rejects_missing_region() -> None:
    raw = {"WEST": 5, "north": 1, "Central": 4, "east": 3, "south": 2}
    assert normalize_region_values(raw) == (
        ("north", 1.0),
        ("south", 2.0),
        ("east", 3.0),
        ("west", 5.0),
        ("central", 4.0),
    )
    raw.pop("south")
    with pytest.raises(LivePM25SourceError, match="missing regions") as raised:
        normalize_region_values(raw)
    assert raised.value.code == "MISSING_REGION"


def test_parser_rejects_duplicate_timestamp_and_malformed_value() -> None:
    item = _history(datetime(2026, 9, 19, 0, 0, tzinfo=SGT))[-1]
    with pytest.raises(LivePM25SourceError) as duplicate:
        parse_official_pm25_payload(_payload((item, item)))
    assert duplicate.value.code == "DUPLICATE_OBSERVATION"

    payload = _payload((item,))
    payload["data"]["items"][0]["readings"]["pm25_one_hourly"]["east"] = "unknown"
    with pytest.raises(LivePM25SourceError) as malformed:
        parse_official_pm25_payload(payload)
    assert malformed.value.code == "MALFORMED_RESPONSE"


def test_official_history_fetch_is_mocked_and_records_provenance() -> None:
    config = copy.deepcopy(load_live_config(CONFIG_PATH, root=ROOT))
    config["source"]["minimum_request_interval_seconds_without_key"] = 0.0
    latest = datetime(2026, 9, 19, 0, 0, tzinfo=SGT)
    history = _history(latest)
    by_date: dict[str, tuple[OfficialPM25Item, ...]] = {}
    for item in history:
        key = item.observation_time.date().isoformat()
        by_date[key] = (*by_date.get(key, ()), item)
    calls: list[str] = []

    def fake_fetch(url: str, headers, timeout: float):
        calls.append(url)
        assert headers["Accept"] == "application/json"
        assert timeout == 20.0
        query = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
        if not query:
            return _payload((history[-1],))
        return _payload(by_date[query["date"][0]])

    capture = fetch_official_pm25_history(
        config,
        fetch_json=fake_fetch,
        sleep=lambda _: None,
        clock=lambda: latest + timedelta(minutes=15),
        environment={},
    )
    assert len(calls) == 9
    assert len(capture.history) == 168
    assert capture.history[0].observation_time == latest - timedelta(hours=167)
    assert capture.history[-1].observation_time == latest
    assert capture.source_status == "OFFICIAL"
    assert capture.fallback_status == "NOT_USED"
    assert capture.retrieved_at.isoformat() == "2026-09-19T00:15:00+08:00"


def test_latest_probe_uses_one_request_and_does_not_fetch_history() -> None:
    config = copy.deepcopy(load_live_config(CONFIG_PATH, root=ROOT))
    latest = datetime(2026, 9, 19, 0, 0, tzinfo=SGT)
    item = _history(latest)[-1]
    calls: list[str] = []

    def fake_fetch(url: str, headers, timeout: float):
        calls.append(url)
        assert headers["Accept"] == "application/json"
        assert timeout == 20.0
        return _payload((item,))

    probe = fetch_official_pm25_latest(
        config,
        fetch_json=fake_fetch,
        clock=lambda: latest + timedelta(minutes=16),
        environment={},
    )
    assert calls == [config["source"]["endpoint"]]
    assert probe.latest == item
    assert probe.retrieved_at.isoformat() == "2026-09-19T00:16:00+08:00"


def test_runtime_latest_check_preserves_source_timestamps() -> None:
    latest = datetime(2026, 9, 19, 0, 0, tzinfo=SGT)
    item = _history(latest)[-1]

    def fake_fetch(url: str, headers, timeout: float):
        return _payload((item,))

    check = check_live_source_latest(root=ROOT, fetch_json=fake_fetch)
    assert check.observation_time == item.observation_time
    assert check.updated_time == item.updated_time


def test_mocked_timeout_fails_with_explicit_status() -> None:
    config = copy.deepcopy(load_live_config(CONFIG_PATH, root=ROOT))

    def timeout_fetch(url: str, headers, timeout: float):
        raise TimeoutError("timed out")

    with pytest.raises(LivePM25SourceError) as raised:
        fetch_official_pm25_history(config, fetch_json=timeout_fetch)
    assert raised.value.code == "TIMEOUT"


def test_freshness_classification_uses_explicit_provisional_threshold() -> None:
    config = load_live_config(CONFIG_PATH, root=ROOT)["freshness"]
    observation = datetime(2026, 9, 19, 0, 0, tzinfo=SGT)
    fresh = classify_freshness(observation, observation + timedelta(minutes=90), config)
    stale = classify_freshness(observation, observation + timedelta(minutes=91), config)
    assert fresh.classification == "FRESH"
    assert stale.classification == "STALE"
    assert stale.policy_status == "PROVISIONAL_OPERATIONAL_DEFAULT"


@pytest.fixture(scope="module")
def live_config():
    return load_live_config(CONFIG_PATH, root=ROOT)


@pytest.fixture(scope="module")
def live_result(live_config):
    return forecast_live_capture(_capture(), live_config=live_config, root=ROOT)


def test_live_feature_order_and_forecast_result_contract(live_result) -> None:
    result = live_result.forecast_result
    assert isinstance(result, ForecastResult)
    assert result.schema_version == "forecast_result_v1"
    assert result.mode == "LIVE"
    assert result.status == "SUCCESS"
    assert result.regions == tuple(REGIONS)
    assert result.forecast_horizons_hours == (1, 3, 6)
    assert len(result.current_historical_pm25) == 5
    assert len(result.forecasts) == 15
    assert result.provenance.feature_count == 96
    assert result.provenance.ordered_feature_hash == (
        "9fba69ac579fd1d88ccff18783376444a723b0ccf34991a148958bcda47f74b4"
    )
    manifest = load_json_config(
        ROOT / "models" / "deployment" / "fg0_pm25_deployment_refit_v1" / "manifest.json"
    )
    assert canonical_feature_hash(manifest["ordered_feature_names"]) == (
        result.provenance.ordered_feature_hash
    )


def test_current_observations_are_separate_from_project_forecasts(live_result) -> None:
    payload = live_result.to_dict()
    assert [row["region"] for row in payload["current_observations"]] == [
        "North",
        "South",
        "East",
        "West",
        "Central",
    ]
    assert "pm25_ugm3" in payload["current_observations"][0]
    assert "predicted_pm25_ugm3" not in payload["current_observations"][0]
    assert len(payload["forecast_result"]["forecasts"]) == 15
    assert all(
        "predicted_pm25_ugm3" in row
        for row in payload["forecast_result"]["forecasts"]
    )


def test_live_model_identity_is_explicitly_not_scientific_release(live_result) -> None:
    identity = live_result.model_identity
    assert identity["scientific_final_evaluation_model"] == (
        "phase6a_fg0_pm25_final_evaluation_v1"
    )
    assert identity["operational_runtime_model"] == (
        "fg0_pm25_deployment_refit_v1"
    )
    assert identity["same_model_artifacts"] is False
    assert identity["deployment_refit_performed"] is True
    assert not live_result.forecast_result.provenance.eligible_for_final_holdout_claim


def test_stale_capture_forecasts_are_anchored_and_prominently_labelled(live_config) -> None:
    result = forecast_live_capture(_capture(stale=True), live_config=live_config, root=ROOT)
    assert result.status == "STALE"
    assert result.freshness.classification == "STALE"
    assert result.forecast_result.issue_time == (
        result.forecast_result.information_cutoff + timedelta(hours=1)
    )
    assert all(point.status == "AVAILABLE_STALE_INPUT" for point in result.forecast_result.forecasts)
    assert any("STALE INPUT" in warning for warning in result.forecast_result.warnings)


def test_insufficient_history_fails_without_a_forecast(live_config) -> None:
    with pytest.raises(LivePM25RuntimeError) as raised:
        forecast_live_capture(
            _capture(history_rows=167), live_config=live_config, root=ROOT
        )
    assert raised.value.code == "INSUFFICIENT_HISTORY"


def test_fixed_mock_input_is_deterministic_and_json_is_finite(live_config) -> None:
    first = forecast_live_capture(_capture(), live_config=live_config, root=ROOT)
    second = forecast_live_capture(_capture(), live_config=live_config, root=ROOT)
    assert first.forecast_result.result_id == second.forecast_result.result_id
    assert first.forecast_result.forecasts == second.forecast_result.forecasts
    assert first.to_json() == second.to_json()
    payload = json.loads(first.to_json())
    assert payload["source"]["source_status"] == "OFFICIAL"
    assert payload["source"]["fallback_status"] == "NOT_USED"


def test_operational_model_identity_mismatch_is_rejected(live_config) -> None:
    tampered = copy.deepcopy(live_config)
    tampered["runtime"]["operational_model_identity"] = "wrong-model"
    with pytest.raises(LivePM25RuntimeError) as raised:
        forecast_live_capture(_capture(), live_config=tampered, root=ROOT)
    assert raised.value.code == "MODEL_LOAD_FAILURE"


def test_feature_contract_mismatch_has_distinct_error(live_config, monkeypatch) -> None:
    import pm25_forecasting.forecasting.live as live_module

    def invalid_pack(*args, **kwargs):
        raise ValueError("FG0 ordered feature-list hash does not match")

    monkeypatch.setattr(live_module, "load_verified_deployment_model_pack", invalid_pack)
    with pytest.raises(LivePM25RuntimeError) as raised:
        forecast_live_capture(_capture(), live_config=live_config, root=ROOT)
    assert raised.value.code == "FEATURE_CONTRACT_MISMATCH"

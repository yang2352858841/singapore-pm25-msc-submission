"""Read-only launch checks. Never load the scientific final-evaluation pack."""

from __future__ import annotations

import importlib
import importlib.metadata
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def dependencies() -> dict:
    """Check pinned versions and actual imports, including Windows timezone data."""
    errors = []
    broken_imports = []
    versions = {}
    modules = {
        "joblib": "joblib",
        "numpy": "numpy",
        "paho-mqtt": "paho.mqtt.client",
        "pandas": "pandas",
        "scikit-learn": "sklearn",
        "streamlit": "streamlit",
        "xgboost-cpu": "xgboost",
    }
    for line in (HERE / "requirements.txt").read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        name, expected = line.split("==")
        try:
            try:
                actual = importlib.metadata.version(name)
            except importlib.metadata.PackageNotFoundError:
                if name != "xgboost-cpu":
                    raise
                # A matching existing research XGBoost may be reused read-only.
                # Newly created Windows environments install only xgboost-cpu.
                actual = importlib.metadata.version("xgboost")
            versions[name] = actual
            if actual != expected:
                errors.append(f"{name}: expected {expected}, found {actual}")
            importlib.import_module(modules[name])
        except Exception as error:
            errors.append(f"{name}: {type(error).__name__}: {error}")
            # An installed distribution whose actual import fails needs a
            # targeted reinstall; `pip install -r` alone would skip it.
            if name in versions:
                broken_imports.append(name)
    from zoneinfo import ZoneInfo

    try:
        ZoneInfo("Asia/Singapore")
    except Exception as error:
        errors.append(f"tzdata: {error}")
    return {
        "ok": not errors,
        "errors": errors,
        "versions": versions,
        "broken_imports": broken_imports,
    }


def application() -> dict:
    """Reuse verified pack loaders and Streamlit's own UI runner, without API calls."""
    sys.path.insert(0, str(ROOT / "src"))
    sys.path.insert(0, str(ROOT))
    from streamlit.testing.v1 import AppTest

    from pm25_forecasting.config import load_json_config
    from pm25_forecasting.forecasting.live import load_live_config
    from pm25_forecasting.forecasting.runtime import (
        load_verified_deployment_model_pack,
        load_verified_model_pack,
    )
    from pm25_forecasting.forecasting.wind_momentum_replay import read_manifest, run_replay

    replay = load_json_config(ROOT / "configs/forecast_vertical_slice_v0.json")
    live = load_live_config(ROOT / "configs/live_pm25_runtime_v1.json", root=ROOT)
    if live["runtime"]["model_pack_mode"] != "DEPLOYMENT_REFIT":
        raise ValueError("LIVE must keep the authorised DEPLOYMENT_REFIT route")
    replay_pack = load_verified_model_pack(ROOT, replay)
    live_pack = load_verified_deployment_model_pack(
        ROOT, replay, live["runtime"]["deployment_model_pack"]
    )
    if replay_pack.manifest["manifest_version"] != "strict_replay_fg0_fold06_model_pack_v1":
        raise ValueError("Unexpected replay model identity")
    if live_pack.manifest["manifest_version"] != "fg0_pm25_deployment_refit_v1":
        raise ValueError("Unexpected live model identity")
    app = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=45).run()
    if app.exception or app.error:
        raise ValueError(
            "Application initial page failed: "
            + str([item.value for item in app.exception] + [item.value for item in app.error])
        )
    if not app.title or app.title[0].value != (
        "Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore"
    ):
        raise ValueError("Application initial page did not render the canonical title")
    if (
        not app.radio
        or list(app.radio[0].options) != [
            "HISTORICAL REPLAY", "LIVE / CURRENT", "WIND MOMENTUM REPLAY"
        ]
        or app.radio[0].value != "LIVE / CURRENT"
    ):
        raise ValueError("Application mode controls did not render")
    # Exercise all six wind checksum checks and the matched FG0 input contract offline.
    comparison = run_replay(ROOT, read_manifest(ROOT)["issue_times"][0])
    return {
        "ok": True,
        "replay_models": len(replay_pack.boosters),
        "live_models": len(live_pack.boosters),
        "wind_models": sum(len(records) - 1 for records in comparison.model_provenance.values()),
        "initial_page": "PASS",
        "official_data": "NOT_REQUESTED",
        "development_pairing_preflight_rows": len(comparison.forecasts),
    }


if __name__ == "__main__":
    try:
        result = dependencies() if sys.argv[1] == "dependencies" else application()
    except Exception as exc:
        result = {"ok": False, "errors": [f"{type(exc).__name__}: {exc}"]}
    print(json.dumps(result, ensure_ascii=False))
    raise SystemExit(0 if result["ok"] else 1)

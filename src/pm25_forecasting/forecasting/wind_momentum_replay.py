"""Local, inference-only comparison of the frozen fold-06 models."""

from __future__ import annotations

import hashlib
import io
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb

from pm25_forecasting.config import load_json_config
from pm25_forecasting.forecasting.runtime import load_verified_model_pack
from research_extensions.wind_momentum import wind_momentum_proxy as proxy

PACK_ID = "wind_momentum_replay_fold06_v1"
FOLD = "validation_fold_06"
FG0 = "FG0_PM25"
BASE = "FG_WIND"
CANDIDATE = "FG_WIND_MOMENTUM_PROXY"
HORIZONS = (1, 3, 6)
REGIONS = ("north", "south", "east", "west", "central")
WIND_VARIABLES = ("wind_speed", "wind_direction")
TIMESTAMP_SUFFIXES = ("hour_end", "latest_native_observation_time", "latest_usable_update_time")
TIMESTAMP_FIELDS = tuple(
    f"weather_{variable}_{suffix}" for variable in WIND_VARIABLES for suffix in TIMESTAMP_SUFFIXES
)
ISSUE = "issue_time_sgt"


@dataclass(frozen=True)
class WindReplay:
    """A completed paired inference and the audited inputs used for it."""

    issue_time: pd.Timestamp
    forecasts: pd.DataFrame
    inputs: pd.DataFrame
    model_provenance: dict


def _directory(root: Path) -> Path:
    return root / "models" / "deployment" / PACK_ID


def _verified_bytes(path: Path, expected_hash: str) -> bytes:
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected_hash:
        raise ValueError(f"Integrity check failed for {path.name}")
    return data


def read_manifest(root: Path) -> dict:
    """Read the local replay manifest without invoking any model or source."""
    manifest = json.loads((_directory(root) / "manifest.json").read_text(encoding="utf-8"))
    if (
        manifest["version"] != PACK_ID
        or manifest["fold"] != FOLD
        or manifest["timing_rule"] != "LATENCY_T_MINUS_2"
    ):
        raise ValueError("Unexpected development replay manifest")
    return manifest


def _feature_hash(names: list[str]) -> str:
    payload = json.dumps(names, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _read_sgt(values: pd.Series) -> pd.Series:
    present = values.dropna().astype(str)
    if not present.str.contains(r"(?:Z|[+-]\d\d:\d\d)$").all():
        raise ValueError("Replay timestamps must carry a timezone offset")
    return pd.to_datetime(values, utc=True, format="ISO8601").dt.tz_convert("Asia/Singapore")


def prepare_inputs(frame: pd.DataFrame, issue: pd.Timestamp, features: list[str]) -> pd.DataFrame:
    """Fail closed on malformed input, and preserve genuine missing wind as NaN."""
    if set(frame.columns) != {ISSUE, "region", *features, *TIMESTAMP_FIELDS}:
        raise ValueError("Replay input schema does not match the frozen feature contract")
    if issue.tzinfo is None or issue != issue.floor("h"):
        raise ValueError("Replay requires an exact timezone-aware issue hour")
    proxy.assert_development_boundary(
        pd.DataFrame(
            {ISSUE: [issue], "target_time_sgt": [issue + pd.Timedelta(hours=max(HORIZONS))]}
        )
    )
    rows = frame.loc[frame[ISSUE] == issue].copy().set_index("region")
    if len(rows) != len(REGIONS) or set(rows.index) != set(REGIONS):
        raise ValueError("The requested replay hour lacks one row per region")
    rows = rows.loc[list(REGIONS)]
    for field in TIMESTAMP_FIELDS:
        rows[field] = _read_sgt(rows[field])
    if not rows[proxy.SINE].isna().equals(rows[proxy.COSINE].isna()):
        raise ValueError("Incomplete circular direction inputs")
    proxy.assert_wind_availability(rows)
    for variable, feature in zip(WIND_VARIABLES, (proxy.SPEED, proxy.SINE), strict=True):
        prefix = f"weather_{variable}"
        if not (rows[f"{prefix}_missing_flag"] == rows[feature].isna()).all():
            raise ValueError(f"Inconsistent missingness for {variable}")
        native = rows[f"{prefix}_latest_native_observation_time"]
        update = rows[f"{prefix}_latest_usable_update_time"]
        if (rows[feature].notna() & (update < native)).any():
            raise ValueError(f"Negative archive update delay for {variable}")
    return proxy.add_proxies(rows)


def run_replay(root: Path, issue_time: str) -> WindReplay:
    """Run three frozen development boosters per horizon using matched input rows."""
    manifest = read_manifest(root)
    if issue_time not in manifest["issue_times"]:
        raise ValueError("Select an included development replay hour")
    issue = pd.Timestamp(issue_time)
    if not (
        pd.Timestamp(manifest["validation_start"])
        <= issue
        <= pd.Timestamp(manifest["validation_end"])
    ):
        raise ValueError("Replay hour falls outside the frozen fold-06 validation window")
    _verified_bytes(Path(proxy.__file__), manifest["proxy_source_sha256"])
    contracts = manifest["feature_names"]
    base_names = contracts[BASE]
    if (
        len(set(base_names)) != 114
        or len(base_names) != 114
        or contracts[CANDIDATE] != base_names + proxy.EXTRA
        or set(proxy.EXTRA) & set(base_names)
    ):
        raise ValueError("Expected the frozen 114 original features plus four audited proxies")
    data = _verified_bytes(_directory(root) / "replay_inputs.csv", manifest["input_sha256"])
    frame = pd.read_csv(io.BytesIO(data), float_precision="round_trip")
    frame[ISSUE] = _read_sgt(frame[ISSUE])
    proxy.assert_development_boundary(frame)
    rows = prepare_inputs(frame, issue, base_names)
    matrices = {group: rows[names].to_numpy(dtype=np.float32) for group, names in contracts.items()}
    if any(np.isinf(values).any() for values in matrices.values()):
        raise ValueError("Replay feature matrix contains an infinite value")
    forecasts = []
    for h in HORIZONS:
        result = pd.DataFrame(
            {
                "region": REGIONS,
                "horizon_hours": h,
                "target_time_sgt": (issue + pd.Timedelta(hours=h)).isoformat(),
            }
        )
        for group in (BASE, CANDIDATE):
            record = manifest["models"][str(h)][group]
            expected_file = f"{group.lower()}_h{h}.ubj"
            if (
                record["file"] != expected_file
                or record["ordered_feature_sha256"] != _feature_hash(contracts[group])
                or not pd.Timestamp(record["maximum_training_target"]) < issue
            ):
                raise ValueError(f"Model contract or training cutoff failed for {group} +{h} h")
            raw = _verified_bytes(_directory(root) / expected_file, record["sha256"])
            booster = xgb.Booster(params={"nthread": 1}, model_file=bytearray(raw))
            if booster.num_features() != matrices[group].shape[1]:
                raise ValueError(f"Incorrect model input width for {group} +{h} h")
            predictions = booster.inplace_predict(matrices[group])
            if predictions.shape != (len(REGIONS),) or not np.isfinite(predictions).all():
                raise ValueError(f"Invalid model output for {group} +{h} h")
            result[group] = predictions.astype(float)
        forecasts.append(result)
    config = load_json_config(root / "configs/forecast_vertical_slice_v0.json")
    pack = load_verified_model_pack(root, config)
    pairing = load_json_config(root / "configs/wind_replay_pairing_v1.json")
    if (
        pairing["fold"] != FOLD
        or pack.manifest["fold"] != FOLD
        or pairing["wind_manifest_sha256"]
        != hashlib.sha256((_directory(root) / "manifest.json").read_bytes()).hexdigest()
        or config["replay_interval"]
        != {"start": manifest["validation_start"], "end": manifest["validation_end"]}
        or tuple(base_names[: len(pack.ordered_feature_names)]) != pack.ordered_feature_names
    ):
        raise ValueError("FG0 and wind replay compatibility could not be verified")
    fg0_matrix = rows[list(pack.ordered_feature_names)].to_numpy(dtype=np.float32)
    for horizon, result in zip(HORIZONS, forecasts, strict=True):
        expected = pairing["horizons"][str(horizon)]
        fg0 = pack.horizon_metadata[horizon]
        models = manifest["models"][str(horizon)]
        cutoff = fg0["maximum_training_target_time"]
        if (
            fg0["row_checksum"] != expected["row_checksum"]
            or fg0["target_checksum"] != expected["target_checksum"]
            or cutoff != expected["maximum_training_target"]
            or not pd.Timestamp(cutoff) < issue
            or any(record["maximum_training_target"] != cutoff for record in models.values())
        ):
            raise ValueError(f"Fold-06 population or training cutoff mismatch for +{horizon} h")
        booster = pack.boosters[horizon]
        booster.set_param({"nthread": 1})
        predictions = booster.inplace_predict(fg0_matrix)
        if predictions.shape != (len(REGIONS),) or not np.isfinite(predictions).all():
            raise ValueError(f"Invalid FG0 model output for +{horizon} h")
        result.insert(3, FG0, predictions.astype(float))
        models[FG0] = {
            "file": Path(fg0["model_path"]).name,
            "pack": pack.manifest["manifest_version"],
            "sha256": pack.artifact_hashes[horizon],
            "ordered_feature_sha256": fg0["feature_hash"],
            "maximum_training_target": cutoff,
        }
    return WindReplay(issue, pd.concat(forecasts, ignore_index=True), rows, manifest["models"])

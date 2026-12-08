"""Restore fold-06 demo boosters from frozen lineage; export feature-only replay inputs.

Local research workspace only. Never run the scientific experiment runner.
"""

from __future__ import annotations

import hashlib
import io
import json
import sqlite3
import sys
import tempfile
import zlib
from contextlib import closing
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]

from pm25_forecasting.evaluation.phase3b2_weather_comparison import (
    combination_input_hash,
    feature_groups_from_frozen_spec,
    horizon_dataset,
    load_frozen_input_tables,
    nested_split_lookup,
    split_training_validation,
    stable_frame_hash,
)
from pm25_forecasting.features.weather_features import canonical_feature_list_hash
from pm25_forecasting.models.xgboost_validation import build_xgboost_model
from research_extensions.wind_momentum.wind_momentum_proxy import (
    EXTRA,
    add_proxies,
    assert_development_boundary,
    assert_wind_availability,
)

EXT = "research_extensions/wind_momentum/"
DEST = ROOT / "models/deployment/wind_momentum_replay_fold06_v1"
FOLD = "validation_fold_06"
HORIZONS = (1, 3, 6)
GROUPS = ("FG_WIND", "FG_WIND_MOMENTUM_PROXY")
TIMES = ["2024-10-15T14:00:00+08:00", "2024-10-15T17:00:00+08:00"]
DB = "experiments/checkpoints/phase3b2/checkpoints.sqlite"
CANDIDATE_DB = EXT + "local_only/candidate_checkpoints.sqlite"
REF = "data/processed/weather/phase3b1_pm25_reference_features.csv"
ROWS = "data/processed/weather/phase3b1_modelling_rows.csv"
LINEAGE = [
    f"weather_{variable}_{suffix}"
    for variable in ("wind_speed", "wind_direction")
    for suffix in ("hour_end", "latest_native_observation_time", "latest_usable_update_time")
]
KEYS = ["issue_time_sgt", "target_time_sgt", "region", "horizon_hours"]


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def file_hash(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def read_json(name: str):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def checkpoint(conn: sqlite3.Connection, run: str, group: str, horizon: int):
    matches = conn.execute(
        """SELECT parameter_set_id, input_hash, output_hash, metadata_json, predictions_zlib
           FROM completed_fits WHERE run_id=? AND stage='outer' AND mapping_scenario='primary'
           AND feature_group=? AND horizon_hours=? AND outer_fold=? AND completion_status='complete'""",
        (run, group, horizon, FOLD),
    ).fetchall()
    require(len(matches) == 1, f"Missing or ambiguous checkpoint: {group}/{horizon}")
    param, input_hash, output_hash, metadata, blob = matches[0]
    raw = zlib.decompress(blob)
    require(hashlib.sha256(raw).hexdigest() == output_hash, "Checkpoint prediction hash failed")
    data = pd.read_csv(io.BytesIO(raw))
    for name in KEYS[:2]:
        data[name] = pd.to_datetime(data[name], utc=True).dt.tz_convert("Asia/Singapore")
    assert_development_boundary(data)
    return param, input_hash, output_hash, json.loads(metadata), data


def export() -> None:
    if DEST.exists():
        raise FileExistsError(f"Choose a new deployment version before overwriting {DEST.name}")
    frozen = read_json(EXT + "PRESERVATION_AFTER.json")
    implementation = read_json(EXT + "IMPLEMENTATION_HASHES.json")
    for name in (
        REF,
        ROWS,
        DB,
        "configs/phase3_xgboost.json",
        "configs/phase3b2_weather_model_comparison.json",
        "experiments/manifests/phase3b1_nested_split_manifest.json",
        "experiments/manifests/phase3b2_model_input_manifest.json",
        "reports/tables/phase3b1_pm25_reference_spec.csv",
        "reports/tables/phase3b1_feature_group_spec.csv",
    ):
        require(file_hash(ROOT / name) == frozen[name], f"Frozen hash mismatch: {name}")
    require(
        file_hash(ROOT / EXT / "wind_momentum_proxy.py")
        == implementation["wind_momentum_proxy.py"],
        "Audited implementation hash mismatch",
    )
    env = read_json(EXT + "ENVIRONMENT.json")
    for name in ("numpy", "pandas", "scikit-learn", "xgboost"):
        require(version(name) == env["packages"][name], f"Wrong version of {name}")
    config = read_json("configs/phase3b2_weather_model_comparison.json")
    require(
        config["inputs"]["pm25_reference_features"] == REF
        and config["inputs"]["modelling_rows"] == ROWS
        and config["frozen_controls"]["feature_group_spec"]
        == "reports/tables/phase3b1_feature_group_spec.csv",
        "Unexpected frozen input path",
    )
    reference_spec = pd.read_csv(ROOT / "reports/tables/phase3b1_pm25_reference_spec.csv")
    fg0 = reference_spec["feature_name"].tolist()
    features = feature_groups_from_frozen_spec(ROOT, config, fg0)[GROUPS[0]]
    contracts = dict(zip(GROUPS, (features, features + EXTRA), strict=True))
    expected_original = read_json("experiments/manifests/phase3b2_model_input_manifest.json")
    expected_candidate = read_json(EXT + "CANDIDATE_INPUT_MANIFEST.json")
    candidate_lineage = read_json(EXT + "FIT_LINEAGE.json")
    splits = nested_split_lookup(
        read_json("experiments/manifests/phase3b1_nested_split_manifest.json")
    )
    parameters = {
        p["parameter_set_id"]: p for p in read_json("configs/phase3_xgboost.json")["parameter_sets"]
    }
    evidence = pd.read_csv(ROOT / EXT / "SUMMARY_RESULTS.csv")
    evidence = evidence.loc[
        (evidence.reference == GROUPS[0]) & (evidence.region == "macro"),
        ["horizon_hours", "folds", "reference_mae", "candidate_mae", "fold_wins", "fold_losses"],
    ]
    print("Verified audited development CSVs. Loading frozen development features.", flush=True)
    reference, modelling = load_frozen_input_tables(
        ROOT, config, {"FG0_PM25": fg0, GROUPS[0]: features}
    )
    assert_development_boundary(reference)
    assert_development_boundary(modelling)
    assert_wind_availability(modelling)

    manifest = {
        "version": DEST.name,
        "fold": FOLD,
        "timing_rule": "LATENCY_T_MINUS_2",
        "issue_times": TIMES,
        "validation_start": splits[FOLD, 1]["outer_validation_start"],
        "validation_end": splits[FOLD, 1]["outer_validation_end"],
        "proxy_source_sha256": implementation["wind_momentum_proxy.py"],
        "source_hashes": {name: frozen[name] for name in (REF, ROWS, DB)},
        "feature_names": contracts,
        "published_development_mae": evidence.sort_values("horizon_hours").to_dict("records"),
        "published_development_mae_source_sha256": file_hash(ROOT / EXT / "SUMMARY_RESULTS.csv"),
        "models": {},
    }
    inputs = None
    DEST.parent.mkdir(parents=True, exist_ok=True)
    with (
        tempfile.TemporaryDirectory(dir=DEST.parent) as work,
        closing(
            sqlite3.connect((ROOT / DB).as_uri() + "?mode=ro&immutable=1", uri=True)
        ) as original,
        closing(
            sqlite3.connect((ROOT / CANDIDATE_DB).as_uri() + "?mode=ro&immutable=1", uri=True)
        ) as candidate,
    ):
        pending = Path(work) / DEST.name
        pending.mkdir()
        for h in HORIZONS:
            frame = add_proxies(horizon_dataset(reference, modelling, h))
            split = splits[FOLD, h]
            require(
                (split["outer_validation_start"], split["outer_validation_end"])
                == (manifest["validation_start"], manifest["validation_end"]),
                "Fold intervals differ",
            )
            training, validation = split_training_validation(frame, split, "outer")
            selected = validation.loc[
                validation.issue_time_sgt.isin(pd.to_datetime(TIMES)),
                ["issue_time_sgt", "region", *features, *LINEAGE],
            ]
            require(len(selected) == len(TIMES) * 5, "Incomplete demo grid")
            if inputs is None:
                inputs = selected.reset_index(drop=True)
            else:
                pd.testing.assert_frame_equal(
                    inputs, selected.reset_index(drop=True), check_exact=True
                )

            manifest["models"][str(h)] = {}
            for group, names in contracts.items():
                is_candidate = group == GROUPS[1]
                expected = next(
                    row
                    for row in (
                        expected_candidate if is_candidate else expected_original["matrices"]
                    )
                    if row["horizon_hours"] == h and (is_candidate or row["feature_group"] == group)
                )
                for label, columns in (
                    ("matrix_checksum", KEYS + names),
                    ("row_checksum", KEYS),
                    ("target_checksum", [*KEYS, "target_pm25_ugm3"]),
                ):
                    require(
                        stable_frame_hash(frame, columns) == expected[label],
                        f"Frozen {label} mismatch",
                    )
                require(
                    names == expected["features" if is_candidate else "ordered_feature_names"],
                    "Unexpected ordered feature names",
                )
                param, input_hash, output_hash, meta, retained = checkpoint(
                    candidate if is_candidate else original,
                    "candidate" if is_candidate else "primary",
                    group,
                    h,
                )
                require(
                    combination_input_hash(
                        expected["matrix_checksum"], split, "outer", parameters[param], "primary"
                    )
                    == input_hash,
                    "Checkpoint input identity mismatch",
                )
                require(
                    meta["ordered_feature_hash"] == canonical_feature_list_hash(names)
                    and meta["training_rows"] == len(training)
                    and meta["maximum_training_target_time"]
                    == training.target_time_sgt.max().isoformat(),
                    "Frozen fit population/feature identity mismatch",
                )
                columns = [*KEYS[:3], "target_pm25_ugm3"]
                pd.testing.assert_frame_equal(
                    validation[columns].reset_index(drop=True),
                    retained[columns],
                    check_exact=True,
                    check_dtype=False,
                )
                if is_candidate:
                    recorded = next(
                        row
                        for row in candidate_lineage
                        if row["stage"] == "outer"
                        and row["fold"] == FOLD
                        and row["horizon_hours"] == h
                    )
                    require(
                        all(
                            recorded[key] == meta[key]
                            for key in ("booster_sha256", "input_hash", "ordered_feature_hash")
                        )
                        and recorded["prediction_hash"] == output_hash
                        and recorded["parameter_set_id"] == param,
                        "Candidate lineage mismatch",
                    )
                    model = build_xgboost_model(
                        parameters[param],
                        **{
                            key: config["model"][key]
                            for key in ("random_seed", "n_jobs", "tree_method")
                        },
                    )
                    model.fit(
                        training[names].to_numpy(dtype=np.float32, copy=True),
                        training.target_pm25_ugm3.to_numpy(dtype=np.float32),
                    )
                    raw = bytes(model.get_booster().save_raw(raw_format="ubj"))
                    origin = "deterministic reconstruction of frozen candidate outer booster"
                else:
                    archive = ROOT / f"experiments/shap/phase4/run_1/h{h}_{FOLD}.npz"
                    with np.load(archive, allow_pickle=False) as data:
                        raw = data["booster_bytes"].tobytes()
                    origin = "original matching FG_WIND booster bytes from Phase 4 archive"
                require(
                    hashlib.sha256(raw).hexdigest() == meta["booster_sha256"],
                    f"Frozen booster bytes do not match: {group}/{h}",
                )
                booster = xgb.Booster(params={"nthread": 1}, model_file=bytearray(raw))
                require(
                    booster.num_features() == len(names), "Persisted model feature count mismatch"
                )
                predicted = booster.inplace_predict(validation[names].to_numpy(dtype=np.float32))
                max_error = float(np.max(np.abs(predicted.astype(float) - retained.prediction)))
                require(
                    max_error <= 1e-12, f"Retained prediction mismatch: {group}/{h} {max_error}"
                )
                filename = f"{group.lower()}_h{h}.ubj"
                (pending / filename).write_bytes(raw)
                manifest["models"][str(h)][group] = {
                    "file": filename,
                    "sha256": meta["booster_sha256"],
                    "ordered_feature_sha256": meta["ordered_feature_hash"],
                    "input_sha256": input_hash,
                    "retained_prediction_sha256": output_hash,
                    "origin": origin,
                    "parameter_set": param,
                    "maximum_training_target": meta["maximum_training_target_time"],
                    "equivalence_rows": len(retained),
                    "max_absolute_error": max_error,
                }
                print(
                    f"{group} h={h}: exact original booster hash; max prediction delta={max_error:.3g}",
                    flush=True,
                )

        inputs.to_csv(pending / "replay_inputs.csv", index=False, lineterminator="\n")
        manifest["input_sha256"] = file_hash(pending / "replay_inputs.csv")
        (pending / "manifest.json").write_text(
            json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
        )
        pending.rename(DEST)
    print(f"Published isolated replay deployment: {DEST.name}", flush=True)


if __name__ == "__main__":
    export()

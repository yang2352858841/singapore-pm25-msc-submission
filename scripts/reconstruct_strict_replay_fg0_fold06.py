"""Reconstruct and gate the frozen fold-06 FG0 strict-replay model pack."""

from __future__ import annotations

import argparse
import gc
import json
import os
import platform
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from importlib import metadata
from pathlib import Path
from typing import Any

import numpy as np
import xgboost as xgb

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pm25_forecasting.config import load_json_config
from pm25_forecasting.evaluation.phase3b2_weather_comparison import (
    combination_input_hash,
    feature_groups_from_frozen_spec,
    horizon_dataset,
    load_frozen_input_tables,
    nested_split_lookup,
    prediction_metrics,
    sha256_file,
    split_training_validation,
    stable_frame_hash,
)
from pm25_forecasting.features.weather_features import canonical_feature_list_hash
from pm25_forecasting.forecasting.reconstruction import (
    compare_metric_rows,
    compare_predictions,
    load_historical_checkpoint_readonly,
    sha256_bytes,
    validate_validation_identity,
)
from pm25_forecasting.models.xgboost_validation import build_xgboost_model

FOLD = "validation_fold_06"
FEATURE_GROUP = "FG0_PM25"
PARAMETER_SET_ID = "xgb_p03_deeper_regularized"
PREDICTION_TOLERANCE = 1e-12
METRIC_TOLERANCE = 1e-12
DEFAULT_OUTPUT = ROOT / "models" / "strict_replay" / "fg0_validation_fold_06"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    return parser.parse_args()


def git_commit() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unavailable"


def require_equal(actual: Any, expected: Any, label: str) -> None:
    if actual != expected:
        raise ValueError(f"{label} changed: expected {expected!r}, found {actual!r}")


def package_versions() -> dict[str, str]:
    names = ("numpy", "pandas", "scikit-learn", "xgboost")
    return {name: metadata.version(name) for name in names}


def main() -> int:
    args = parse_args()
    output_dir = args.output_dir.resolve()
    if output_dir.exists():
        raise FileExistsError(f"Refusing to overwrite an existing model pack: {output_dir}")
    config_path = ROOT / "configs" / "phase3b2_weather_model_comparison.json"
    model_config_path = ROOT / "configs" / "phase3_xgboost.json"
    phase3b1_manifest_path = ROOT / "experiments" / "manifests" / "phase3b1_weather_feature_manifest.json"
    input_manifest_path = ROOT / "experiments" / "manifests" / "phase3b2_model_input_manifest.json"
    model_manifest_path = ROOT / "experiments" / "manifests" / "phase3b2_model_manifest.json"
    environment_manifest_path = ROOT / "experiments" / "manifests" / "phase3b2_environment_manifest.json"

    config = load_json_config(config_path)
    model_config = load_json_config(model_config_path)
    phase3b1_manifest = load_json_config(phase3b1_manifest_path)
    input_manifest = load_json_config(input_manifest_path)
    model_manifest = load_json_config(model_manifest_path)
    frozen_environment = load_json_config(environment_manifest_path)
    nested_path = ROOT / config["frozen_controls"]["nested_split_manifest"]
    nested = load_json_config(nested_path)

    require_equal(sha256_file(config_path), model_manifest["config_sha256"], "Phase 3.3B-2 config hash")
    require_equal(
        sha256_file(input_manifest_path),
        model_manifest["model_input_manifest_sha256"],
        "Phase 3.3B-2 model-input manifest hash",
    )
    require_equal(
        sha256_file(environment_manifest_path),
        model_manifest["environment_manifest_sha256"],
        "Phase 3.3B-2 environment manifest hash",
    )
    require_equal(config["frozen_controls"]["scenario"], "B", "information scenario")
    require_equal(config["frozen_controls"]["split_version"], nested["source_split_version"], "split version")
    require_equal(config["scope"]["final_holdout_access_allowed"], False, "holdout access control")
    require_equal(phase3b1_manifest["final_holdout_evaluated"], False, "Phase 3.3B-1 holdout flag")
    require_equal(phase3b1_manifest["final_holdout_values_requested"], False, "Phase 3.3B-1 holdout-request flag")
    require_equal(metadata.version("xgboost"), frozen_environment["packages"]["xgboost"], "XGBoost version")

    for relative, expected_hash in phase3b1_manifest["output_hashes"].items():
        if relative in {
            config["inputs"]["pm25_reference_features"],
            config["inputs"]["modelling_rows"],
            config["frozen_controls"]["feature_group_spec"],
            config["frozen_controls"]["pm25_reference_spec"],
        }:
            require_equal(sha256_file(ROOT / relative), expected_hash, f"frozen input {relative}")

    phase3_feature_manifest_path = ROOT / config["frozen_controls"]["phase3_feature_manifest"]
    require_equal(
        sha256_file(phase3_feature_manifest_path),
        config["frozen_controls"]["phase3_feature_manifest_sha256"],
        "Phase 3 feature manifest hash",
    )
    phase3_feature_manifest = load_json_config(phase3_feature_manifest_path)
    features = list(phase3_feature_manifest["feature_groups"]["D"]["cyclical"])
    require_equal(len(features), 96, "FG0 feature count")
    require_equal(
        canonical_feature_list_hash(features),
        config["frozen_controls"]["fg0_ordered_feature_hash"],
        "FG0 ordered feature hash",
    )
    groups = feature_groups_from_frozen_spec(ROOT, config, features)
    require_equal(groups[FEATURE_GROUP], features, "FG0 executable feature order")

    parameter_sets = {
        str(row["parameter_set_id"]): row for row in model_config["parameter_sets"]
    }
    parameters = parameter_sets[PARAMETER_SET_ID]
    selected = {
        int(row["horizon_hours"]): row
        for row in model_manifest["selected_parameters"]
        if row["feature_group"] == FEATURE_GROUP
        and row["outer_fold"] == FOLD
        and row["selected_parameter_set_id"] == PARAMETER_SET_ID
    }
    require_equal(set(selected), {1, 3, 6}, "selected fold-06 horizons")
    for horizon, row in selected.items():
        for key, expected in parameters.items():
            if key != "parameter_set_id":
                require_equal(row[key], expected, f"h{horizon} hyperparameter {key}")

    split_lookup = nested_split_lookup(nested)
    matrix_manifest = {
        int(row["horizon_hours"]): row
        for row in input_manifest["matrices"]
        if row["feature_group"] == FEATURE_GROUP
    }
    require_equal(set(matrix_manifest), {1, 3, 6}, "FG0 input-manifest horizons")
    checkpoint_path = ROOT / config["checkpoint"]["database"]
    checkpoint_database_sha256_before = sha256_file(checkpoint_path)

    reference, modelling = load_frozen_input_tables(ROOT, config, groups)
    preflight: dict[int, dict[str, Any]] = {}
    print("Provenance preflight:", flush=True)
    for horizon in (1, 3, 6):
        split = split_lookup[(FOLD, horizon)]
        dataset = horizon_dataset(reference, modelling, horizon)
        matrix = matrix_manifest[horizon]
        key_columns = ["issue_time_sgt", "target_time_sgt", "region", "horizon_hours"]
        matrix_hash = stable_frame_hash(dataset, [*key_columns, *features])
        row_hash = stable_frame_hash(dataset, key_columns)
        target_hash = stable_frame_hash(dataset, [*key_columns, "target_pm25_ugm3"])
        require_equal(matrix_hash, matrix["matrix_checksum"], f"h{horizon} matrix checksum")
        require_equal(row_hash, matrix["row_checksum"], f"h{horizon} row checksum")
        require_equal(target_hash, matrix["target_checksum"], f"h{horizon} target checksum")
        training, validation = split_training_validation(dataset, split, "outer")
        checkpoint = load_historical_checkpoint_readonly(
            checkpoint_path,
            schema_version=config["checkpoint"]["schema_version"],
            horizon_hours=horizon,
            outer_fold=FOLD,
            parameter_set_id=PARAMETER_SET_ID,
        )
        expected_input_hash = combination_input_hash(
            matrix_hash, split, "outer", parameters, "primary"
        )
        require_equal(checkpoint.input_hash, expected_input_hash, f"h{horizon} checkpoint input hash")
        require_equal(checkpoint.metadata["feature_count"], 96, f"h{horizon} checkpoint feature count")
        require_equal(
            checkpoint.metadata["ordered_feature_hash"],
            config["frozen_controls"]["fg0_ordered_feature_hash"],
            f"h{horizon} checkpoint feature hash",
        )
        require_equal(checkpoint.metadata["training_rows"], len(training), f"h{horizon} training rows")
        require_equal(checkpoint.metadata["validation_rows"], len(validation), f"h{horizon} validation rows")
        require_equal(
            checkpoint.metadata["minimum_training_issue_time"],
            training["issue_time_sgt"].min().isoformat(),
            f"h{horizon} training start",
        )
        require_equal(
            checkpoint.metadata["maximum_training_issue_time"],
            training["issue_time_sgt"].max().isoformat(),
            f"h{horizon} training cutoff",
        )
        require_equal(
            checkpoint.metadata["maximum_training_target_time"],
            training["target_time_sgt"].max().isoformat(),
            f"h{horizon} maximum training target",
        )
        require_equal(
            checkpoint.metadata["minimum_validation_issue_time"],
            validation["issue_time_sgt"].min().isoformat(),
            f"h{horizon} validation start",
        )
        require_equal(
            checkpoint.metadata["maximum_validation_issue_time"],
            validation["issue_time_sgt"].max().isoformat(),
            f"h{horizon} validation end",
        )
        require_equal(checkpoint.metadata["random_seed"], config["model"]["random_seed"], f"h{horizon} seed")
        require_equal(checkpoint.metadata["n_jobs"], config["model"]["n_jobs"], f"h{horizon} n_jobs")
        require_equal(checkpoint.metadata["tree_method"], config["model"]["tree_method"], f"h{horizon} tree method")
        identity = validate_validation_identity(validation, checkpoint.predictions)
        preflight[horizon] = {
            "split": split,
            "matrix": matrix,
            "matrix_hash": matrix_hash,
            "training_rows": int(len(training)),
            "validation_rows": int(len(validation)),
            "checkpoint": checkpoint,
            "validation_identity": identity,
        }
        print(
            f"  h{horizon}: train={split['outer_training_start']}..{split['outer_training_end']}; "
            f"validation={split['outer_validation_start']}..{split['outer_validation_end']}; "
            f"rows={len(training)}/{len(validation)}; input={matrix_hash}",
            flush=True,
        )
        del dataset, training, validation
        gc.collect()

    print("All provenance checks passed before fitting; reconstructing frozen models.", flush=True)
    reconstructed: dict[int, dict[str, Any]] = {}
    for horizon in (1, 3, 6):
        started = time.perf_counter()
        split = preflight[horizon]["split"]
        checkpoint = preflight[horizon]["checkpoint"]
        dataset = horizon_dataset(reference, modelling, horizon)
        training, validation = split_training_validation(dataset, split, "outer")
        model = build_xgboost_model(
            parameters,
            int(config["model"]["random_seed"]),
            int(config["model"]["n_jobs"]),
            str(config["model"]["tree_method"]),
        )
        x_train = training[features].to_numpy(dtype=np.float32, copy=True)
        y_train = training["target_pm25_ugm3"].to_numpy(dtype=np.float32)
        x_validation = validation[features].to_numpy(dtype=np.float32, copy=True)
        model.fit(x_train, y_train)
        predictions = model.predict(x_validation).astype(np.float64)
        prediction_comparison = compare_predictions(
            predictions,
            checkpoint.predictions["prediction"].to_numpy(dtype=np.float64),
            PREDICTION_TOLERANCE,
        )
        prediction_frame = validation[
            ["issue_time_sgt", "target_time_sgt", "region", "target_pm25_ugm3"]
        ].copy()
        prediction_frame["prediction"] = predictions
        recreated_metrics = prediction_metrics(prediction_frame)
        metric_comparison = compare_metric_rows(
            recreated_metrics, checkpoint.metrics, METRIC_TOLERANCE
        )
        if not prediction_comparison["all_rows_pass"] or not metric_comparison["all_metrics_pass"]:
            raise ValueError(f"h{horizon} reconstruction failed strict equivalence")
        booster = model.get_booster()
        require_equal(booster.num_features(), 96, f"h{horizon} reconstructed booster feature count")
        booster_bytes = bytes(booster.save_raw(raw_format="ubj"))
        reconstructed[horizon] = {
            "booster_bytes": booster_bytes,
            "x_validation": x_validation,
            "predictions": predictions,
            "prediction_comparison": prediction_comparison,
            "metric_comparison": metric_comparison,
            "recreated_metrics": recreated_metrics,
            "reconstructed_booster_sha256": sha256_bytes(booster_bytes),
            "fit_seconds": time.perf_counter() - started,
        }
        print(
            f"  h{horizon}: max prediction delta="
            f"{prediction_comparison['maximum_absolute_difference']:.17g}; "
            f"max metric delta={metric_comparison['maximum_absolute_difference']:.17g}; "
            f"booster={reconstructed[horizon]['reconstructed_booster_sha256']}",
            flush=True,
        )
        del dataset, training, validation, x_train, y_train, model, booster, prediction_frame
        gc.collect()

    require_equal(
        sha256_file(checkpoint_path),
        checkpoint_database_sha256_before,
        "historical checkpoint database after reconstruction",
    )
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    horizon_manifest = []
    with tempfile.TemporaryDirectory(
        dir=output_dir.parent, prefix=".fg0_validation_fold_06_"
    ) as temporary:
        temporary_dir = Path(temporary)
        for horizon in (1, 3, 6):
            result = reconstructed[horizon]
            checkpoint = preflight[horizon]["checkpoint"]
            split = preflight[horizon]["split"]
            filename = f"fg0_validation_fold_06_h{horizon}.ubj"
            model_path = temporary_dir / filename
            model_path.write_bytes(result["booster_bytes"])
            require_equal(sha256_file(model_path), result["reconstructed_booster_sha256"], f"h{horizon} persisted model hash")
            loaded = xgb.Booster()
            loaded.load_model(model_path)
            loaded_predictions = loaded.predict(xgb.DMatrix(result["x_validation"]))
            load_comparison = compare_predictions(
                loaded_predictions,
                result["predictions"],
                PREDICTION_TOLERANCE,
            )
            if not load_comparison["all_rows_pass"]:
                raise ValueError(f"h{horizon} persisted booster load smoke test failed")
            horizon_manifest.append(
                {
                    "horizon_hours": horizon,
                    "train_interval": {
                        "start": split["outer_training_start"],
                        "end": split["outer_training_end"],
                    },
                    "training_cutoff": split["outer_training_end"],
                    "maximum_training_target_time": preflight[horizon]["checkpoint"].metadata[
                        "maximum_training_target_time"
                    ],
                    "validation_interval": {
                        "start": split["outer_validation_start"],
                        "end": split["outer_validation_end"],
                    },
                    "training_rows": preflight[horizon]["training_rows"],
                    "validation_rows": preflight[horizon]["validation_rows"],
                    "input_matrix_checksum": preflight[horizon]["matrix_hash"],
                    "row_checksum": preflight[horizon]["matrix"]["row_checksum"],
                    "target_checksum": preflight[horizon]["matrix"]["target_checksum"],
                    "feature_count": 96,
                    "feature_hash": config["frozen_controls"]["fg0_ordered_feature_hash"],
                    "split_version": config["frozen_controls"]["split_version"],
                    "model_configuration": {
                        "architecture": config["model"]["architecture"],
                        "objective": "reg:squarederror",
                        "tree_method": config["model"]["tree_method"],
                        "n_jobs": config["model"]["n_jobs"],
                        "missing_value_handling": config["model"]["missing_value_handling"],
                    },
                    "hyperparameters": parameters,
                    "random_seed": config["model"]["random_seed"],
                    "original_python_version": frozen_environment["python_version"],
                    "reconstruction_python_version": platform.python_version(),
                    "expected_xgboost_version": frozen_environment["packages"]["xgboost"],
                    "reconstruction_xgboost_version": package_versions()["xgboost"],
                    "git_commit_base_revision": git_commit(),
                    "recreated_model": True,
                    "original_booster_bytes_recovered": False,
                    "hyperparameter_tuning_performed": False,
                    "scientific_model_selection_performed": False,
                    "final_holdout_used": False,
                    "model_path": f"models/strict_replay/fg0_validation_fold_06/{filename}",
                    "new_model_sha256": result["reconstructed_booster_sha256"],
                    "historical_checkpoint_identifier": checkpoint.identifier,
                    "historical_checkpoint_input_hash": checkpoint.input_hash,
                    "historical_checkpoint_prediction_hash": checkpoint.output_hash,
                    "historical_booster_sha256": checkpoint.metadata["booster_sha256"],
                    "reconstructed_bytes_match_historical_booster_hash": (
                        result["reconstructed_booster_sha256"]
                        == checkpoint.metadata["booster_sha256"]
                    ),
                    "prediction_equivalence": result["prediction_comparison"],
                    "metric_equivalence": result["metric_comparison"],
                    "persisted_load_prediction_equivalence": load_comparison,
                    "fit_seconds": result["fit_seconds"],
                }
            )
        manifest = {
            "manifest_version": "strict_replay_fg0_fold06_model_pack_v1",
            "purpose": "STRICT DEVELOPMENT-FOLD REPLAY",
            "source": "deterministic reconstruction of frozen validation_fold_06 FG0 models",
            "created_at": datetime.now().astimezone().isoformat(),
            "fold": FOLD,
            "feature_group": FEATURE_GROUP,
            "information_scenario": "B",
            "ordered_feature_names": features,
            "feature_count": 96,
            "feature_hash": config["frozen_controls"]["fg0_ordered_feature_hash"],
            "split_version": config["frozen_controls"]["split_version"],
            "prediction_equivalence_tolerance": PREDICTION_TOLERANCE,
            "metric_equivalence_tolerance": METRIC_TOLERANCE,
            "source_files": {
                str(path.relative_to(ROOT)).replace("\\", "/"): sha256_file(path)
                for path in (
                    config_path,
                    model_config_path,
                    phase3b1_manifest_path,
                    input_manifest_path,
                    model_manifest_path,
                    environment_manifest_path,
                    nested_path,
                )
            },
            "historical_checkpoint_database": str(checkpoint_path.relative_to(ROOT)).replace("\\", "/"),
            "historical_checkpoint_database_sha256": checkpoint_database_sha256_before,
            "original_environment": frozen_environment,
            "reconstruction_environment": {
                "python_version": platform.python_version(),
                "packages": package_versions(),
                "operating_system": platform.platform(),
            },
            "git_commit_base_revision": git_commit(),
            "recreated_model": True,
            "original_booster_bytes_recovered": False,
            "hyperparameter_tuning_performed": False,
            "scientific_model_selection_performed": False,
            "final_holdout_used": False,
            "weather_2025_2026_acquired": False,
            "all_prediction_equivalence_pass": True,
            "all_metric_equivalence_pass": True,
            "strict_replay_technically_unblocked": True,
            "horizons": horizon_manifest,
        }
        (temporary_dir / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        os.replace(temporary_dir, output_dir)
    print(f"Model pack written: {output_dir}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

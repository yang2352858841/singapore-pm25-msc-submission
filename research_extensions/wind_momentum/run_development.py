"""Isolated exploratory runner. Only allowlisted, hash-bound DEVELOPMENT inputs.

Run from project root with .venv/Scripts/python.exe -B -X utf8
research_extensions/wind_momentum/run_development.py --run
Never invokes original CLIs or their raw/mixed-period data validators.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import io
import json
import platform
import sqlite3
import sys
import time
import zlib
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "src"))

DEV = ["data/processed/weather/phase3b1_modelling_rows.csv",
       "data/processed/weather/phase3b1_pm25_reference_features.csv"]
DB = "experiments/checkpoints/phase3b2/checkpoints.sqlite"
SAFE = [*DEV, DB, "configs/phase3b2_weather_model_comparison.json",
        "configs/phase3_xgboost.json", "configs/phase3b_weather_feature_engineering.json",
        "configs/weather_sources.json",
        "experiments/manifests/phase3b1_weather_feature_manifest.json",
        "experiments/manifests/phase3b1_nested_split_manifest.json",
        "experiments/manifests/phase3b2_model_input_manifest.json",
        "experiments/manifests/phase3b2_environment_manifest.json",
        "reports/tables/phase3b1_pm25_reference_spec.csv",
        "reports/tables/phase3b1_feature_group_spec.csv",
        "reports/tables/phase3b1_issue_time_coverage.csv",
        "reports/tables/phase3b1_actual_coverage_decisions.csv",
        "reports/tables/phase3b2_summary_metrics.csv",
        "reports/tables/phase3b2_fold_metrics.csv",
        "reports/tables/phase3b2_selected_parameters.csv"]
for name in ("Singapore_PM25_Dissertation_v0.9.4_R3_CANDIDATE.docx",
             "Singapore_PM25_Dissertation_v0.9.4_R3_CANDIDATE.pdf",
             "PM25_R3_SUPERVISOR_FEEDBACK_REVIEW_PACK_20261104.zip"):
    SAFE.append("paper/revisions/v0.9.4_R3_candidate/" + name)
ALLOWED = {(ROOT / name).resolve() for name in SAFE}
READS: dict[str, int] = {}
DENIED: list[str] = []


def audit(event, args):
    """Deny Python project-file access outside explicit paths; enforce output root.

    This is a Python audit guard, not a claim of OS-wide surveillance of C I/O.
    SQLite is separately restricted to immutable read-only original and own DB.
    """
    if event == "sqlite3.connect":
        value = str(args[0])
        if value == (ROOT / DB).as_uri() + "?mode=ro&immutable=1":
            READS[DB + " [sqlite immutable read-only]"] = READS.get(DB + " [sqlite immutable read-only]", 0) + 1
            return
        if str(OUT) not in value:
            raise PermissionError("Unapproved SQLite connection")
    if event != "open" or not isinstance(args[0], (str, bytes)):
        return
    path = Path(args[0]).resolve()
    if not path.is_relative_to(ROOT):
        return
    mode, flags = args[1], args[2]
    writing = (isinstance(mode, str) and any(c in mode for c in "wax+")) or bool(flags & (1 | 2 | 64 | 512 | 1024))
    if path.is_relative_to(OUT):
        return
    relative = path.relative_to(ROOT).as_posix()
    source = path.is_relative_to(ROOT / "src") and path.suffix in (".py", ".pyc")
    environment = path.is_relative_to(ROOT / ".venv")
    if writing or (path not in ALLOWED and not source and not environment):
        DENIED.append(relative)
        raise PermissionError("Project access outside extension whitelist: " + relative)
    if path in ALLOWED:
        READS[relative] = READS.get(relative, 0) + 1


sys.addaudithook(audit)

import numpy as np
import pandas as pd
from pm25_forecasting.evaluation.phase3b2_weather_comparison import (
    CheckpointKey, CheckpointStore, canonical_json_hash, create_model_input_manifest,
    deterministic_select, feature_groups_from_frozen_spec, fit_or_resume,
    horizon_dataset, load_frozen_input_tables, nested_split_lookup,
    prediction_metrics, sha256_file, split_training_validation, stable_frame_hash)
from wind_momentum_proxy import (EXTRA, SPEED, SINE, COSINE, add_proxies,
                                 assert_development_boundary, assert_wind_availability)


def read_json(relative):
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def save_json(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2, ensure_ascii=False, default=str)+"\n", encoding="utf-8")


def original_predictions(connection, group, horizon, fold):
    rows = connection.execute("""SELECT predictions_zlib,output_hash,metadata_json,
        parameter_set_id FROM completed_fits WHERE run_id='primary' AND stage='outer'
        AND mapping_scenario='primary' AND feature_group=? AND horizon_hours=? AND outer_fold=?""",
        (group,horizon,fold)).fetchall()
    if len(rows) != 1:
        raise ValueError("Expected exactly one frozen development outer checkpoint")
    blob, digest, metadata, parameter = rows[0]
    raw = zlib.decompress(blob)
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("Frozen prediction hash failed")
    frame = pd.read_csv(io.BytesIO(raw))
    for name in ("issue_time_sgt", "target_time_sgt"):
        frame[name] = pd.to_datetime(frame[name], utc=True).dt.tz_convert("Asia/Singapore")
    assert_development_boundary(frame)
    return frame, json.loads(metadata), parameter


def assert_pairs(a,b):
    columns = ["issue_time_sgt","target_time_sgt","region","target_pm25_ugm3"]
    pd.testing.assert_frame_equal(a[columns].reset_index(drop=True),b[columns].reset_index(drop=True),
                                  check_dtype=False, check_exact=True)


def main(run: bool):
    started = datetime.now().astimezone().isoformat()
    config = read_json("configs/phase3b2_weather_model_comparison.json")
    manifest = read_json("experiments/manifests/phase3b1_weather_feature_manifest.json")
    previous = read_json("experiments/manifests/phase3b2_model_input_manifest.json")
    for item in (manifest,previous):
        assert item["common_period"] == {"start":"2017-01-01T00:00:00+08:00","end":"2024-12-31T23:00:00+08:00"}
    before = {name:sha256_file(ROOT/name) for name in SAFE}
    for name in DEV:
        if before[name] != manifest["output_hashes"][name]:
            raise ValueError("Unrecognized development input bytes: " + name)
    save_json("PRESERVATION_BEFORE.json",before)
    expected = read_json("experiments/manifests/phase3b2_environment_manifest.json")
    packages = {name:importlib.metadata.version(name) for name in ("numpy","pandas","xgboost","scikit-learn","scipy")}
    for name in ("numpy","pandas","xgboost","scikit-learn"):
        assert packages[name] == expected["packages"][name], "Key modelling dependency drift"
    save_json("ENVIRONMENT.json", {"started":started,"python":sys.version,"platform":platform.platform(),
        "packages":packages,"original_python":expected["python_version"],
        "original_packages":expected["packages"],"patch_drift_disclosed":True,
        "git_commands_executed":False,"n_jobs":1,"seed":20260713})
    fg0 = pd.read_csv(ROOT/"reports/tables/phase3b1_pm25_reference_spec.csv")["feature_name"].tolist()
    groups_all = feature_groups_from_frozen_spec(ROOT,config,fg0)
    groups = {name:groups_all[name] for name in ("FG0_PM25","FG_WIND")}
    assert len(groups["FG_WIND"]) == 114
    reference, modelling = load_frozen_input_tables(ROOT,config,groups)
    assert_development_boundary(reference)
    assert_development_boundary(modelling)
    assert_wind_availability(modelling)
    recreated = create_model_input_manifest(reference,modelling,groups,config)
    for matrix in recreated["matrices"]:
        frozen = next(x for x in previous["matrices"] if x["feature_group"]==matrix["feature_group"] and x["horizon_hours"]==matrix["horizon_hours"])
        for key in ("matrix_checksum","row_checksum","target_checksum","matrix_row_count"):
            assert matrix[key] == frozen[key], "Original input identity mismatch: " + key
    save_json("REUSED_INPUT_IDENTITY.json",recreated)
    nested = read_json("experiments/manifests/phase3b1_nested_split_manifest.json")
    splits = nested_split_lookup(nested)
    parameters = read_json("configs/phase3_xgboost.json")["parameter_sets"]
    order = [x["parameter_set_id"] for x in parameters]
    connection = sqlite3.connect((ROOT/DB).as_uri()+"?mode=ro&immutable=1",uri=True)
    source_fold = pd.read_csv(ROOT/"reports/tables/phase3b2_fold_metrics.csv")
    originals = {}
    for h in (1,3,6):
        for fold in nested["approved_outer_folds"]:
            _, validation = split_training_validation(horizon_dataset(reference,modelling,h),splits[(fold,h)],"outer")
            for group in groups:
                pred,metadata,parameter = original_predictions(connection,group,h,fold)
                assert_pairs(validation,pred)
                for row in prediction_metrics(pred):
                    published = source_fold[(source_fold.feature_group==group)&(source_fold.horizon_hours==h)&(source_fold.fold==fold)&(source_fold.region==row["region"])].iloc[0]
                    assert abs(row["mae"]-published.mae)<1e-12
                    assert abs(row["rmse"]-published.rmse)<1e-12
                originals[(group,h,fold)] = (pred,metadata,parameter)
    connection.close()
    save_json("PREFLIGHT.json",{"status":"PASS","time":datetime.now().astimezone().isoformat(),
        "development_hashes_match":True,"all_6_original_matrices_match":True,
        "all_36_cached_original_outer_predictions_paired":True,"published_original_metrics_reproduced":True,
        "source_availability_checks_pass":True,"protected_final_access":False,
        "original_inputs_read_only":True,"protocol_sha256":sha256_file(OUT/"PROTOCOL_LOCK.json")})
    print("PREFLIGHT PASS: dev hashes, six matrices, 36 original outer checkpoints and published metrics",flush=True)
    if not run:
        return
    store = CheckpointStore(OUT/"local_only"/"candidate_checkpoints.sqlite","wind_momentum_extension_v1")
    # Runtime witness is a new isolated fit; original model and checkpoint never written.
    h,fold = 1,"validation_fold_01"
    dataset = horizon_dataset(reference,modelling,h)
    original,_,parameter_id = originals[("FG_WIND",h,fold)]
    parameter = next(p for p in parameters if p["parameter_set_id"]==parameter_id)
    witness = fit_or_resume(store,CheckpointKey("runtime_witness","outer","FG_WIND",h,fold,parameter_id),
        dataset,groups["FG_WIND"],splits[(fold,h)],parameter,config,
        next(m["matrix_checksum"] for m in recreated["matrices"] if m["feature_group"]=="FG_WIND" and m["horizon_hours"]==h))
    assert_pairs(original,witness["predictions"])
    maximum = float(np.max(np.abs(original.prediction.to_numpy()-witness["predictions"].prediction.to_numpy())))
    save_json("RUNTIME_WITNESS.json",{"maximum_prediction_absolute_difference":maximum,"tolerance":1e-12,"pass":maximum<=1e-12,
        "original_parameter":parameter_id,"scope":"FG_WIND h1 fold01 isolated refit, not a new published reference"})
    if maximum > 1e-12:
        raise ValueError("Runtime witness failed; candidate fitting stopped")
    print("Runtime witness PASS; candidate fits enabled",flush=True)
    selected,inner_rows,metrics,paired,input_rows,coverage,training_log = [],[],[],[],[],[],[]
    for h in (1,3,6):
        base = horizon_dataset(reference,modelling,h)
        dataset = add_proxies(base)
        pd.testing.assert_frame_equal(dataset[base.columns],base,check_exact=True)
        features = groups["FG_WIND"]+EXTRA
        keys = ["issue_time_sgt","target_time_sgt","region","horizon_hours"]
        matrix_hash = stable_frame_hash(dataset,keys+features)
        input_rows.append({"horizon_hours":h,"rows":len(dataset),"features":features,"feature_count":len(features),
            "matrix_checksum":matrix_hash,"target_checksum":stable_frame_hash(dataset,keys+["target_pm25_ugm3"]),
            "row_checksum":stable_frame_hash(dataset,keys),"minimum_issue":dataset.issue_time_sgt.min(),
            "maximum_issue":dataset.issue_time_sgt.max(),"maximum_target":dataset.target_time_sgt.max()})
        for region,g in dataset.groupby("region"):
            coverage.append({"horizon_hours":h,"region":region,"rows":len(g),
                "valid_speed":int(g[SPEED].notna().sum()),"valid_direction":int(g[SINE].notna().sum()),
                "proxy_available":int(g[EXTRA[0]].notna().sum()),"calm":int((g[SPEED]==0).sum()),
                "undefined_positive_speed_direction":int(((g[SPEED]>0)&g[EXTRA[0]].isna()).sum())})
        for fold in nested["approved_outer_folds"]:
            candidates=[]
            for parameter in parameters:
                pid=parameter["parameter_set_id"]
                result=fit_or_resume(store,CheckpointKey("candidate","inner","FG_WIND_MOMENTUM_PROXY",h,fold,pid),
                    dataset,features,splits[(fold,h)],parameter,config,matrix_hash)
                macro=next(m for m in result["metrics"] if m["region"]=="macro")
                row={"horizon_hours":h,"fold":fold,"parameter_set_id":pid,"macro_mae":macro["mae"],"macro_rmse":macro["rmse"]}
                candidates.append(row); inner_rows.append(row)
                training_log.append({"stage":"inner",**row,"prediction_hash":result["output_hash"],**result["metadata"]})
                pd.DataFrame(inner_rows).to_csv(OUT/"INNER_SELECTION.csv",index=False)
                print(f"Completed inner h={h} {fold} {pid}",flush=True)
            choice=deterministic_select(candidates,order)
            selected.append(choice)
            parameter=next(p for p in parameters if p["parameter_set_id"]==choice["parameter_set_id"])
            result=fit_or_resume(store,CheckpointKey("candidate","outer","FG_WIND_MOMENTUM_PROXY",h,fold,choice["parameter_set_id"]),
                dataset,features,splits[(fold,h)],parameter,config,matrix_hash)
            prediction=result["predictions"]
            for group in groups:
                original=originals[(group,h,fold)][0]
                assert_pairs(original,prediction)
            for row in result["metrics"]:
                metrics.append({"horizon_hours":h,"fold":fold,**row})
                for group in groups:
                    ref=next(x for x in prediction_metrics(originals[(group,h,fold)][0]) if x["region"]==row["region"])
                    paired.append({"reference":group,"horizon_hours":h,"fold":fold,"region":row["region"],"n":row["n"],
                        "reference_mae":ref["mae"],"candidate_mae":row["mae"],"delta_mae_candidate_minus_reference":row["mae"]-ref["mae"],
                        "improvement_pct":100*(ref["mae"]-row["mae"])/ref["mae"],"reference_rmse":ref["rmse"],"candidate_rmse":row["rmse"]})
            training_log.append({"stage":"outer",**choice,"prediction_hash":result["output_hash"],**result["metadata"]})
            pd.DataFrame(metrics).to_csv(OUT/"CANDIDATE_FOLD_METRICS.csv",index=False)
            pd.DataFrame(paired).to_csv(OUT/"PAIRED_FOLD_REGION_RESULTS.csv",index=False)
            print(f"Completed outer h={h} {fold}",flush=True)
    store.close()
    save_json("CANDIDATE_INPUT_MANIFEST.json",input_rows)
    pd.DataFrame(coverage).to_csv(OUT/"PROXY_COVERAGE.csv",index=False)
    pd.DataFrame(selected).to_csv(OUT/"SELECTED_PARAMETERS.csv",index=False)
    save_json("FIT_LINEAGE.json",training_log)
    p=pd.DataFrame(paired)
    summary=[]
    for (ref,h,region),g in p.groupby(["reference","horizon_hours","region"]):
        reference_mae,candidate_mae=g.reference_mae.mean(),g.candidate_mae.mean()
        summary.append({"reference":ref,"horizon_hours":int(h),"region":region,"folds":len(g),"n_total":int(g.n.sum()),
            "reference_mae":reference_mae,"candidate_mae":candidate_mae,"delta_mae":candidate_mae-reference_mae,
            "improvement_pct":100*(reference_mae-candidate_mae)/reference_mae,
            "fold_wins":int((g.delta_mae_candidate_minus_reference<0).sum()),"fold_losses":int((g.delta_mae_candidate_minus_reference>0).sum()),
            "reference_rmse_mean":g.reference_rmse.mean(),"candidate_rmse_mean":g.candidate_rmse.mean()})
    pd.DataFrame(summary).to_csv(OUT/"SUMMARY_RESULTS.csv",index=False)
    after={name:sha256_file(ROOT/name) for name in SAFE}
    assert before==after,"Frozen allowlisted files changed during run"
    save_json("PRESERVATION_AFTER.json",after)
    save_json("RUN_COMPLETION.json",{"status":"COMPLETE","started":started,"finished":datetime.now().astimezone().isoformat(),
        "candidate_inner_fits":54,"candidate_outer_fits":18,"reference_witness_fits":1,
        "paired_key_and_target_checks":36,"original_files_unchanged":before==after,
        "denied_access_attempts":DENIED,"protected_final_access":False,"P001":"OPEN",
        "paper_updated":False,"git_operations":False,"independent_review":"PENDING"})


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--run",action="store_true",help="Enable candidate fits after mandatory preflight")
    args=parser.parse_args()
    try:
        main(args.run)
    finally:
        save_json("DATA_ACCESS_RECORD.json",{"approved_project_file_opens":READS,"denied_attempts":DENIED,
            "access_guard":"Python audit allowlist plus explicit immutable read-only SQLite; not an OS-wide C-I/O monitor",
            "raw_or_mixed_pm25_opened":False,"protected_final_rows_opened":False,
            "development_row_outputs":"Local-only SQLite; excluded from review ZIP",
            "original_data_no_write_policy":True})

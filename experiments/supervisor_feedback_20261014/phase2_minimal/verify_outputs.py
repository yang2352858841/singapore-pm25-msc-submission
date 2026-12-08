"""Independent verification of the new saved development outputs only."""
from pathlib import Path
import csv
from collections import defaultdict
from datetime import datetime, timedelta
import hashlib
import json
import math

ROOT=Path(__file__).resolve().parents[3]
REPORT=ROOT/"reports/supervisor_feedback_20261014/phase2_minimal"
EXPERIMENT=ROOT/"experiments/supervisor_feedback_20261014/phase2_minimal"

def main():
    cells=defaultdict(list)
    keys=set()
    max_formula=max_spread=max_ae=0.
    p=EXPERIMENT/"development_ensemble_predictions.csv"
    with p.open(encoding="utf-8",newline="") as stream:
        for row in csv.DictReader(stream):
            h=int(row["horizon_hours"]);f=row["fold"];r=row["region"]
            key=(h,f,row["issue_time_sgt"],row["target_time_sgt"],r)
            assert key not in keys;keys.add(key)
            issue=datetime.fromisoformat(row["issue_time_sgt"])
            target_time=datetime.fromisoformat(row["target_time_sgt"])
            assert target_time==issue+timedelta(hours=h)
            assert target_time<datetime.fromisoformat("2025-05-31T19:00:00+08:00")
            target=float(row["target_pm25_ugm3"])
            member=[float(row[m+"_prediction"]) for m in ["fg0","tcn","gru"]]
            mean=math.fsum(member)/3
            spread=math.sqrt(math.fsum((v-mean)**2 for v in member)/2)
            max_formula=max(max_formula,abs(mean-float(row["ensemble_prediction"])))
            max_spread=max(max_spread,abs(spread-float(row["member_spread_sample_sd"])))
            max_ae=max(max_ae,abs(abs(target-mean)-float(row["ensemble_absolute_error"])))
            for model in ["fg0","ensemble","persistence"]:
                cells[(h,f,r,model)].append(target-float(row[model+"_prediction"]))
    assert len(keys)==194400 and len(cells)==270
    assert all(len(v)==2160 for v in cells.values())
    assert max(max_formula,max_spread,max_ae)<1e-12
    regional={k:(math.fsum(abs(x) for x in e)/len(e), math.sqrt(math.fsum(x*x for x in e)/len(e))) for k,e in cells.items()}
    max_regional=0.
    with (REPORT/"tables/fold_regional_metrics.csv").open(newline="",encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            values=regional[(int(row["horizon_hours"]),row["fold"],row["region"],row["model"])]
            max_regional=max(max_regional,abs(values[0]-float(row["mae"])),abs(values[1]-float(row["rmse"])))
    reconstructed={}
    for h in [1,3,6]:
        for model in ["fg0","ensemble","persistence"]:
            maes=[];rmses=[];skills=[]
            for i in range(1,7):
                f=f"validation_fold_{i:02d}"
                regs=["north","south","east","west","central"]
                a=math.fsum(regional[(h,f,r,model)][0] for r in regs)/5
                b=math.fsum(regional[(h,f,r,model)][1] for r in regs)/5
                base=math.fsum(regional[(h,f,r,"persistence")][0] for r in regs)/5
                maes.append(a);rmses.append(b);skills.append(1-a/base)
            reconstructed[(h,model)]=(math.fsum(maes)/6,math.fsum(rmses)/6,math.fsum(skills)/6)
    max_macro=0.
    with (REPORT/"tables/horizon_macro_metrics.csv").open(newline="",encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            vals=reconstructed[(int(row["horizon_hours"]),row["model"])]
            max_macro=max(max_macro,*(abs(v-float(row[k])) for v,k in zip(vals,["mae","rmse","mae_skill_vs_persistence"])))
    assert max(max_regional,max_macro)<1e-12
    expected={"fold_regional_metrics.csv":270,"fold_macro_metrics.csv":54,"horizon_macro_metrics.csv":9,
        "region_macro_metrics.csv":45,"paired_regional_fold_deltas.csv":90,"paired_fold_macro_deltas.csv":18,
        "paired_horizon_macro_deltas.csv":3,"paired_region_macro_deltas.csv":15,"member_spread_descriptive_summary.csv":36}
    for name,count in expected.items():
        with (REPORT/"tables"/name).open(newline="",encoding="utf-8") as f:
            assert sum(1 for _ in csv.DictReader(f))==count
    result={"status":"PASS","rows":len(keys),"regional_metric_cells":len(cells),
        "max_equal_weight_prediction_difference":max_formula,"max_sample_sd_difference":max_spread,
        "max_absolute_error_difference":max_ae,"max_regional_metric_difference":max_regional,
        "max_macro_metric_difference":max_macro,"table_rows":expected,
        "scope":"new saved development results only; no frozen/final scores recomputed"}
    (REPORT/"INDEPENDENT_OUTPUT_VERIFICATION.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result))

if __name__=="__main__":
    main()

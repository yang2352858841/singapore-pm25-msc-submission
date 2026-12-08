"""Synthetic safety and estimand tests; no saved target or model file is opened."""
import importlib.util
from pathlib import Path
import numpy as np
import pandas as pd
import pytest

spec = importlib.util.spec_from_file_location("fixed_phase2", Path(__file__).with_name("run_analysis.py"))
a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(a)
a.libraries()

def test_one_fixed_mean_and_sample_sd_without_clipping():
    mean, spread = a.fixed_ensemble(np.array([[-6., -3., 0.], [1., 2., 3.]]))
    np.testing.assert_allclose(mean, [-3., 2.])
    np.testing.assert_allclose(spread, [3., 1.])

def test_missing_or_extra_member_fails():
    with pytest.raises(ValueError):
        a.fixed_ensemble(np.ones((2, 2)))
    with pytest.raises(ValueError):
        a.fixed_ensemble(np.array([[1., np.nan, 3.]]))

def test_future_protected_target_rejected_without_reading_any_file():
    x = a.normalise(pd.DataFrame({"issue_time_sgt": ["2025-05-31T18:00:00+08:00"],
        "target_time_sgt": ["2025-05-31T19:00:00+08:00"], "horizon_hours": [1]}))
    with pytest.raises(ValueError, match="Protected temporal"):
        a.validate_times(x)

def test_wrong_horizon_target_rejected():
    x = a.normalise(pd.DataFrame({"issue_time_sgt": ["2023-01-01T00:00:00+08:00"],
        "target_time_sgt": ["2023-01-01T03:00:00+08:00"], "horizon_hours": [1]}))
    with pytest.raises(ValueError, match="alignment"):
        a.validate_times(x)

def test_project_input_allowlist_and_write_boundary():
    with pytest.raises(PermissionError):
        a.validate_project_read(a.ROOT / "reports/final/SYNTHETIC_FORBIDDEN_NAME.csv")
    with pytest.raises(PermissionError):
        a.validate_project_read(a.ROOT / "data/SYNTHETIC_UNLISTED_NAME.csv")
    with pytest.raises(PermissionError):
        a.validate_write(a.ROOT / "AGENTS.md")
    a.validate_write(a.REPORT / "SYNTHETIC_ALLOWED_NAME.json")

def test_macro_rmse_is_mean_regional_rmse():
    frame = pd.DataFrame({"horizon_hours": [1]*4, "fold": ["f"]*4, "region": ["a","a","b","b"],
        "target_pm25_ugm3": [0.]*4, "persistence_prediction": [2.]*4,
        "fg0_prediction": [0.,0.,4.,4.], "ensemble_prediction": [0.,0.,2.,2.]})
    regional = a.regional_metrics(frame)
    _, h, _ = a.aggregate_metrics(regional)
    assert h[h.model.eq("fg0")].rmse.iloc[0] == 2.
    assert not np.isclose(2., np.sqrt(8.))

def test_mean_fold_skill_differs_from_grand_ratio():
    rows=[]
    for fold, baseline, fg0 in [("f1",1.,.5),("f2",10.,9.)]:
        for r in ["north","south","east","west","central"]:
            for model, mae in [("persistence",baseline),("fg0",fg0),("ensemble",fg0)]:
                rows.append({"horizon_hours":1,"fold":fold,"region":r,"model":model,"n":2,
                    "mae":mae,"rmse":mae,"mae_skill_vs_persistence":1-mae/baseline,
                    "negative_prediction_count":0})
    _, h, _=a.aggregate_metrics(pd.DataFrame(rows))
    assert h[h.model.eq("fg0")].mae_skill_vs_persistence.iloc[0] == pytest.approx(.3)
    assert h[h.model.eq("fg0")].mae_skill_vs_persistence.iloc[0] != pytest.approx(1-4.75/5.5)

def test_zero_denominator_is_undefined():
    frame = pd.DataFrame({"horizon_hours":[1,1],"fold":["f","f"],"region":["north","north"],
        "target_pm25_ugm3":[0.,0.],"persistence_prediction":[0.,0.],
        "fg0_prediction":[1.,1.],"ensemble_prediction":[2.,2.]})
    assert a.regional_metrics(frame).mae_skill_vs_persistence.isna().all()

def test_pairwise_loss_is_retained():
    frame=pd.DataFrame({"horizon_hours":[1,1],"model":["fg0","ensemble"],"n":[10,10],
                        "mae":[1.,1.2],"rmse":[2.,2.1]})
    out=a.paired_table(frame,["horizon_hours"])
    assert out.mae_direction.iloc[0]=="ensemble_worse"
    assert out.delta_mae_ensemble_minus_fg0.iloc[0]==pytest.approx(.2)

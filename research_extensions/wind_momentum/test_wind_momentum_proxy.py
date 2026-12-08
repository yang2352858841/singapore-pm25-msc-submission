"""Physics, missingness and issue-time boundary tests on synthetic inputs only."""
import numpy as np
import pandas as pd
import pytest

from wind_momentum_proxy import (EXTRA, SPEED, SINE, COSINE, KNOT_TO_MPS,
    add_proxies, assert_development_boundary, assert_wind_availability)


def sample(speed=10, direction=0, resultant=1):
    angle = np.deg2rad(direction)
    return pd.DataFrame({SPEED: [speed], SINE: [resultant * np.sin(angle)],
                         COSINE: [resultant * np.cos(angle)]})


@pytest.mark.parametrize("direction,signs", [(0,(0,-1)),(90,(-1,0)),(180,(0,1)),(270,(1,0)),(360,(0,-1))])
def test_cardinal_from_direction(direction, signs):
    out = add_proxies(sample(direction=direction))
    s = 10 * KNOT_TO_MPS
    np.testing.assert_allclose(out[EXTRA].iloc[0], [s*signs[0],s*signs[1],s*s*signs[0],s*s*signs[1]], atol=1e-12)


def test_exact_unit_and_nonunit_resultant():
    out = add_proxies(sample(speed=3600/1852, direction=90, resultant=.2))
    np.testing.assert_allclose(out[EXTRA].iloc[0], [-1,0,-1,0], atol=1e-12)


@pytest.mark.parametrize("speed,direction", [(np.nan,0),(5,np.nan)])
def test_missing_input_retains_row(speed,direction):
    out = add_proxies(sample(speed,direction))
    assert len(out) == 1 and out[EXTRA].isna().all().all()


def test_calm_without_direction():
    assert (add_proxies(sample(0,np.nan))[EXTRA] == 0).all().all()


def test_cancelled_direction():
    assert add_proxies(sample(5,0,0))[EXTRA].isna().all().all()


@pytest.mark.parametrize("speed,resultant", [(-1,1),(np.inf,1),(1,1.1)])
def test_invalid_input_rejected(speed,resultant):
    with pytest.raises(ValueError):
        add_proxies(sample(speed,0,resultant))


def test_inputs_unchanged_and_quadratic_scaling():
    original = sample(4,37,.4)
    copy = original.copy(deep=True)
    out, doubled = add_proxies(original), add_proxies(sample(8,37,.4))
    pd.testing.assert_frame_equal(original,copy)
    pd.testing.assert_frame_equal(out[copy.columns],copy)
    np.testing.assert_allclose(doubled[EXTRA[:2]],out[EXTRA[:2]]*2)
    np.testing.assert_allclose(doubled[EXTRA[2:]],out[EXTRA[2:]]*4)


def timed_sample():
    f = sample()
    issue = pd.Timestamp("2024-01-01T12:00:00+08:00")
    f["issue_time_sgt"] = issue
    f["target_time_sgt"] = issue + pd.Timedelta(hours=6)
    for var in ("wind_speed","wind_direction"):
        for suffix,offset in (("hour_end",2),("latest_native_observation_time",3),("latest_usable_update_time",1)):
            f[f"weather_{var}_{suffix}"] = issue-pd.Timedelta(hours=offset)
    return f


def test_valid_boundary_and_availability():
    f=timed_sample()
    assert_development_boundary(f)
    assert_wind_availability(f)


@pytest.mark.parametrize("suffix",["hour_end","latest_native_observation_time","latest_usable_update_time"])
def test_future_timestamp_rejected(suffix):
    f=timed_sample()
    f["weather_wind_speed_"+suffix]=f["issue_time_sgt"]+pd.Timedelta(hours=1)
    with pytest.raises(ValueError):
        assert_wind_availability(f)


def test_protected_period_rejected():
    f=timed_sample()
    f["target_time_sgt"]=pd.Timestamp("2025-06-01T00:00:00+08:00")
    with pytest.raises(ValueError):
        assert_development_boundary(f)

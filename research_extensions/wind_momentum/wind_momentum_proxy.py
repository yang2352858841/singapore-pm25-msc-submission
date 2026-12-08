"""Deterministic regional composite wind proxies; no data-file access."""
from __future__ import annotations

import numpy as np
import pandas as pd

KNOT_TO_MPS = 1852.0 / 3600.0
EPSILON = 1e-12
SPEED = "weather_wind_speed_latest_completed_hour_knots"
SINE = "weather_wind_direction_latest_completed_hour_sin"
COSINE = "weather_wind_direction_latest_completed_hour_cos"
EXTRA = ["wind_proxy_u_east_mps", "wind_proxy_v_north_mps",
         "wind_proxy_q_east_m2ps2", "wind_proxy_q_north_m2ps2"]


def add_proxies(frame: pd.DataFrame) -> pd.DataFrame:
    """Append four fields without changing inputs, rows, flags or missingness.

    Original sin/cos are circular means, NOT unit-vector components. Normalize
    their resultant to obtain a composite mean bearing before multiplying by
    regional median speed. This is not a measured regional velocity or flux.
    """
    if any(name in frame for name in EXTRA):
        raise ValueError("Proxy columns already exist")
    s = frame[SPEED].to_numpy(dtype=float) * KNOT_TO_MPS
    a = frame[SINE].to_numpy(dtype=float)
    b = frame[COSINE].to_numpy(dtype=float)
    if (np.isfinite(s) & (s < 0)).any() or np.isinf(s).any():
        raise ValueError("Invalid wind speed")
    if np.isinf(a).any() or np.isinf(b).any():
        raise ValueError("Invalid direction")
    r = np.hypot(a, b)
    if (np.isfinite(r) & (r > 1 + 1e-10)).any():
        raise ValueError("Circular resultant exceeds one")
    valid = np.isfinite(s) & np.isfinite(r) & (r > EPSILON)
    u, v = np.full(len(frame), np.nan), np.full(len(frame), np.nan)
    u[valid], v[valid] = -s[valid] * a[valid] / r[valid], -s[valid] * b[valid] / r[valid]
    calm = np.isfinite(s) & (s == 0)
    u[calm], v[calm] = 0.0, 0.0
    result = frame.copy()
    for name, values in zip(EXTRA, (u, v, s * u, s * v), strict=True):
        result[name] = values
    return result


def assert_development_boundary(frame: pd.DataFrame) -> None:
    """Reject any non-development issue or target time before modelling."""
    start = pd.Timestamp("2017-01-01T00:00:00+08:00")
    end = pd.Timestamp("2024-12-31T23:00:00+08:00")
    for name in ("issue_time_sgt", "target_time_sgt"):
        if name in frame:
            times = pd.to_datetime(frame[name], utc=True)
            if times.isna().any() or not times.between(start, end).all():
                raise ValueError(f"Development boundary failed: {name}")


def assert_wind_availability(frame: pd.DataFrame) -> None:
    """Require frozen hourly/native/update constraints wherever values exist."""
    issue = frame["issue_time_sgt"]
    for variable, value in (("wind_speed", SPEED), ("wind_direction", SINE)):
        prefix = "weather_" + variable
        valid = frame[value].notna()
        for suffix, offset in (("hour_end", 2), ("latest_native_observation_time", 2),
                               ("latest_usable_update_time", 0)):
            times = frame[prefix + "_" + suffix]
            if (valid & (times.isna() | (times > issue - pd.Timedelta(hours=offset)))).any():
                raise ValueError(f"Unavailable wind input: {variable}/{suffix}")
        if (valid & (frame[prefix + "_hour_end"] != issue - pd.Timedelta(hours=2))).any():
            raise ValueError("Wrong frozen completed hour")
    both = frame[SPEED].notna() & frame[SINE].notna()
    if (both & (frame["weather_wind_speed_hour_end"] !=
                frame["weather_wind_direction_hour_end"])).any():
        raise ValueError("Wind source hours do not match")

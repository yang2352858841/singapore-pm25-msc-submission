"""Opt-in pytest guard: block legacy whole-container PM2.5 reads before open.

Run with PYTEST_PLUGINS=phase5b_holdout_guard and PYTHONPATH=src;scripts.
Blocked legacy integrity tests fail visibly; no assertion is skipped or faked.
"""

from __future__ import annotations

import functools
import os
import sys
import threading
from pathlib import Path


def pytest_configure(config) -> None:
    """Install a process-wide open audit and permit only the bounded 2024 loader."""
    import pandas as pd

    from pm25_forecasting.features import pm25_features

    root = Path(__file__).resolve().parents[1]
    raw_root = os.path.normcase(str(root / "data/raw/pm25")) + os.sep
    processed_root = os.path.normcase(str(root / "data/processed/pm25")) + os.sep
    wide_path = os.path.normcase(str(root / "data/processed/pm25/pm25_regional_hourly_wide.csv"))
    local = threading.local()

    def audit(event, args):
        if event != "open" or not isinstance(args[0], (str, bytes, os.PathLike)):
            return
        path = os.path.normcase(os.path.abspath(os.fsdecode(args[0])))
        if path.startswith(raw_root) or path.startswith(processed_root):
            if path == wide_path and getattr(local, "bounded", False):
                return
            raise PermissionError("PHASE5B_HOLDOUT_GUARD: prohibited PM2.5 container open blocked")

    original = pm25_features.load_issue_history_wide

    @functools.wraps(original)
    def bounded(path, manifest, issue_time, **kwargs):
        stamp = pd.Timestamp(issue_time)
        actual_path = os.path.normcase(os.path.abspath(path))
        if actual_path == wide_path:
            if stamp.tzinfo is None or stamp > pd.Timestamp("2024-12-02T19:00:00+08:00"):
                raise PermissionError("PHASE5B_HOLDOUT_GUARD: request exceeds 2024 prefix cap")
            local.bounded = True
        try:
            return original(path, manifest, issue_time, **kwargs)
        finally:
            local.bounded = False

    pm25_features.load_issue_history_wide = bounded
    sys.addaudithook(audit)

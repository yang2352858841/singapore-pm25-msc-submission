"""Forecast metric helpers."""

from __future__ import annotations

import math

import pandas as pd


def mae(actual: pd.Series, predicted: pd.Series) -> float:
    """Mean absolute error."""
    return float((actual - predicted).abs().mean())


def rmse(actual: pd.Series, predicted: pd.Series) -> float:
    """Root mean squared error."""
    return float(math.sqrt(((actual - predicted) ** 2).mean()))


def forecast_skill(model_mae: float, persistence_mae: float) -> float | None:
    """MAE skill relative to persistence."""
    if persistence_mae == 0 or math.isnan(persistence_mae):
        return None
    return float(1 - (model_mae / persistence_mae))

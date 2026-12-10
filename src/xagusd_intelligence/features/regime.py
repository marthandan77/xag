"""Deterministic, configurable market regime classifier."""

from __future__ import annotations

from enum import StrEnum

import pandas as pd


class Regime(StrEnum):
    TRENDING_UP = "TRENDING_UP"
    TRENDING_DOWN = "TRENDING_DOWN"
    SIDEWAYS = "SIDEWAYS"
    HIGH_VOLATILITY = "HIGH_VOLATILITY"
    LOW_VOLATILITY = "LOW_VOLATILITY"
    UNKNOWN = "UNKNOWN"


def classify_regimes(features: pd.DataFrame, volatility_high: float = 0.02, volatility_low: float = 0.005) -> pd.Series:
    required = {"ema_separation_9_20", "trend_slope_20", "realised_vol_20"}
    if not required.issubset(features.columns):
        raise ValueError(f"missing regime columns: {sorted(required - set(features.columns))}")

    def classify(row: pd.Series) -> str:
        if row[list(required)].isna().any():
            return Regime.UNKNOWN.value
        vol = row["realised_vol_20"]
        if vol >= volatility_high:
            return Regime.HIGH_VOLATILITY.value
        if vol <= volatility_low:
            return Regime.LOW_VOLATILITY.value
        if row["ema_separation_9_20"] > 0 and row["trend_slope_20"] > 0:
            return Regime.TRENDING_UP.value
        if row["ema_separation_9_20"] < 0 and row["trend_slope_20"] < 0:
            return Regime.TRENDING_DOWN.value
        return Regime.SIDEWAYS.value

    return features.apply(classify, axis=1).rename("market_regime")


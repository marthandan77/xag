"""Compact M15 feature engine using only current and historical bars."""

from __future__ import annotations

import pandas as pd


FEATURE_VERSION = "features-v1"


def _rsi(close: pd.Series, period: int = 14) -> pd.Series:
    delta = close.diff()
    gains = delta.clip(lower=0).rolling(period, min_periods=period).mean()
    losses = (-delta.clip(upper=0)).rolling(period, min_periods=period).mean()
    return 100 - (100 / (1 + gains / losses.replace(0, float("nan"))))


def build_features(bars: pd.DataFrame) -> pd.DataFrame:
    """Build versioned features indexed by UTC timestamp without future data."""
    required = {"timestamp_utc", "open", "high", "low", "close"}
    missing = required - set(bars.columns)
    if missing:
        raise ValueError(f"missing bar columns: {sorted(missing)}")
    frame = bars.copy()
    frame["timestamp_utc"] = pd.to_datetime(frame["timestamp_utc"], utc=True)
    frame = frame.sort_values("timestamp_utc").drop_duplicates("timestamp_utc").set_index("timestamp_utc")
    close, high, low, open_ = frame["close"], frame["high"], frame["low"], frame["open"]
    out = pd.DataFrame(index=frame.index)
    out["return"] = close.pct_change()
    out["log_return"] = (close / close.shift(1)).apply(lambda x: __import__("math").log(x) if x > 0 else float("nan"))
    out["candle_body"] = close - open_
    out["upper_wick"] = high - pd.concat([open_, close], axis=1).max(axis=1)
    out["lower_wick"] = pd.concat([open_, close], axis=1).min(axis=1) - low
    out["candle_range"] = high - low
    out["rolling_high_20"] = high.rolling(20, min_periods=20).max()
    out["rolling_low_20"] = low.rolling(20, min_periods=20).min()
    out["distance_from_high"] = close - out["rolling_high_20"]
    out["distance_from_low"] = close - out["rolling_low_20"]
    for period in (9, 20, 50, 100, 200):
        out[f"ema_{period}"] = close.ewm(span=period, adjust=False, min_periods=period).mean()
    out["ema_separation_9_20"] = out["ema_9"] - out["ema_20"]
    out["trend_slope_20"] = out["ema_20"].diff(4)
    true_range = pd.concat([high - low, (high - close.shift()).abs(), (low - close.shift()).abs()], axis=1).max(axis=1)
    out["atr_14"] = true_range.rolling(14, min_periods=14).mean()
    out["atr_pct"] = out["atr_14"] / close
    out["realised_vol_20"] = out["log_return"].rolling(20, min_periods=20).std()
    out["rsi_14"] = _rsi(close)
    out["momentum_10"] = close.pct_change(10)
    out["utc_hour"] = out.index.hour
    out["day_of_week"] = out.index.dayofweek
    out["session"] = pd.cut(out["utc_hour"], [-1, 7, 13, 20, 24], labels=["ASIA", "EUROPE", "US", "OFF_HOURS"], right=False).astype("string")
    out["feature_version"] = FEATURE_VERSION
    return out


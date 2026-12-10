import numpy as np
import pandas as pd

from xagusd_intelligence.features.engine import FEATURE_VERSION, build_features
from xagusd_intelligence.features.regime import Regime, classify_regimes


def bars(count=230):
    timestamps = pd.date_range("2026-01-01", periods=count, freq="15min", tz="UTC")
    close = 30 + np.arange(count) * 0.01
    return pd.DataFrame({"timestamp_utc": timestamps, "open": close - .01, "high": close + .02, "low": close - .02, "close": close})


def test_features_have_warmup_and_version():
    result = build_features(bars())
    assert result.iloc[0]["return"] != result.iloc[0]["return"]
    assert result.iloc[-1]["feature_version"] == FEATURE_VERSION
    assert result.iloc[-1]["ema_20"] == result.iloc[-1]["ema_20"]


def test_feature_calculation_does_not_change_when_future_rows_are_appended():
    source = bars()
    first = build_features(source.iloc[:150])
    second = build_features(source)
    columns = ["return", "ema_20", "atr_14", "realised_vol_20", "rsi_14"]
    pd.testing.assert_frame_equal(first.iloc[-30:][columns], second.iloc[149-29:150][columns])


def test_trending_data_is_classified_deterministically():
    regimes = classify_regimes(build_features(bars()), volatility_low=0.0)
    assert regimes.iloc[-1] == Regime.TRENDING_UP.value
    assert regimes.iloc[0] == Regime.UNKNOWN.value


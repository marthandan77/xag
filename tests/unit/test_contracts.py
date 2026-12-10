from datetime import datetime, timezone

import pytest

from xagusd_intelligence.contracts import (
    AppSettings,
    ContractError,
    ForecastRecord,
    MarketBar,
    ModelIdentity,
    ModelVersion,
    OutcomeRecord,
    OutcomeStatus,
)


UTC = timezone.utc
NOW = datetime(2026, 12, 10, 8, 0, tzinfo=UTC)


def model() -> ModelVersion:
    return ModelVersion(ModelIdentity.CHRONOS3_BASELINE, "chronos3-mini-v1", "abc123")


def test_market_bar_accepts_valid_xagusd_m15() -> None:
    bar = MarketBar(NOW, "XAGUSD", "M15", 30.0, 31.0, 29.5, 30.5, "twelve_data", "XAG/USD", "2026-12-10T08:00:00Z", NOW)
    assert bar.close == 30.5


@pytest.mark.parametrize("kwargs", [{"instrument": "EURUSD"}, {"timeframe": "H1"}, {"open": 32.0, "high": 31.0}])
def test_market_bar_rejects_frozen_or_invalid_values(kwargs) -> None:
    values = dict(timestamp_utc=NOW, instrument="XAGUSD", timeframe="M15", open=30.0, high=31.0, low=29.5, close=30.5, provider="p", provider_symbol="s", source_timestamp="t", retrieved_at_utc=NOW)
    values.update(kwargs)
    with pytest.raises(ContractError):
        MarketBar(**values)


def test_forecast_requires_ordered_quantiles_and_is_immutable() -> None:
    forecast = ForecastRecord("f-1", NOW, "2026-12-10", "XAGUSD", "M15", "1h", 30.0, {"P10": 29.0, "P50": 30.0, "P90": 31.0}, model(), "data-1", "features-1", NOW, "SIDEWAYS")
    with pytest.raises(TypeError):
        forecast.quantiles["P50"] = 99.0


def test_matured_outcome_requires_complete_actuals() -> None:
    with pytest.raises(ContractError):
        OutcomeRecord("f-1", NOW, OutcomeStatus.MATURED, actual_high=31.0)
    outcome = OutcomeRecord("f-1", NOW, OutcomeStatus.MATURED, 31.0, 29.0, 30.0)
    assert outcome.status is OutcomeStatus.MATURED


def test_settings_enforce_cpu_and_no_trading() -> None:
    assert AppSettings().chronos_device == "cpu"
    with pytest.raises(ContractError):
        AppSettings(chronos_device="cuda")
    with pytest.raises(ContractError):
        AppSettings(allow_trading=True)


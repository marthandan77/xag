"""Forecast horizon orchestration and excursion calculations."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from .chronos import Chronos3Adapter, QuantileForecast


HORIZONS = {"1h": 4, "4h": 16, "8h": 32}


@dataclass(frozen=True, slots=True)
class ExcursionForecast:
    horizon: str
    bars: int
    reference_price: float
    path_forecast: QuantileForecast
    daily_high: QuantileForecast | None
    daily_low: QuantileForecast | None
    upward_excursion: dict[str, float] | None
    downward_excursion: dict[str, float] | None
    created_at_utc: datetime


def _excursion(reference: float, forecast: QuantileForecast, upward: bool) -> dict[str, float]:
    return {name: (values[-1] - reference if upward else reference - values[-1]) for name, values in forecast.quantiles.items()}


def generate_forecast(adapter: Chronos3Adapter, context: list[float], reference_price: float, horizon: str, created_at_utc: datetime, remaining_bars: int | None = None) -> ExcursionForecast:
    bars = remaining_bars if horizon == "remaining_day" else HORIZONS.get(horizon)
    if bars is None or bars < 1:
        raise ValueError("horizon must be 1h, 4h, 8h, or remaining_day with positive remaining_bars")
    path = adapter.predict(context, bars)
    high = low = None
    if hasattr(adapter, "predict_aggregates"):
        try:
            high, low = adapter.predict_aggregates(context, bars)
        except NotImplementedError:
            pass
    return ExcursionForecast(horizon, bars, reference_price, path, high, low, _excursion(reference_price, high, True) if high else None, _excursion(reference_price, low, False) if low else None, created_at_utc)


def generate_standard_forecasts(adapter: Chronos3Adapter, context: list[float], reference_price: float, created_at_utc: datetime, remaining_bars: int) -> list[ExcursionForecast]:
    return [generate_forecast(adapter, context, reference_price, name, created_at_utc, remaining_bars if name == "remaining_day" else None) for name in (*HORIZONS, "remaining_day")]


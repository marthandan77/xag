"""Outcome calculations with explicit maturity and data-quality states."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from xagusd_intelligence.contracts import OutcomeStatus


@dataclass(frozen=True, slots=True)
class OutcomeCalculation:
    status: OutcomeStatus
    actual_high: float | None
    actual_low: float | None
    actual_close: float | None
    upward_excursion: float | None
    downward_excursion: float | None
    evaluated_at_utc: datetime
    revision: int = 0


def horizon_duration(horizon: str, remaining_bars: int | None = None) -> timedelta:
    bars = {"1h": 4, "4h": 16, "8h": 32}.get(horizon, remaining_bars if horizon == "remaining_day" else None)
    if bars is None or bars < 1:
        raise ValueError("invalid outcome horizon")
    return timedelta(minutes=15 * bars)


def is_matured(created_at_utc: datetime, evaluated_at_utc: datetime, horizon: str, remaining_bars: int | None = None) -> bool:
    return evaluated_at_utc >= created_at_utc + horizon_duration(horizon, remaining_bars)


def calculate_outcome(reference_price: float, bars: list[dict], evaluated_at_utc: datetime, matured: bool) -> OutcomeCalculation:
    if not matured:
        return OutcomeCalculation(OutcomeStatus.PENDING, None, None, None, None, None, evaluated_at_utc)
    if not bars:
        return OutcomeCalculation(OutcomeStatus.PENDING_DATA, None, None, None, None, None, evaluated_at_utc)
    try:
        highs = [float(row["high"]) for row in bars]
        lows = [float(row["low"]) for row in bars]
        close = float(bars[-1]["close"])
        actual_high, actual_low = max(highs), min(lows)
        if actual_low > actual_high or reference_price != reference_price:
            raise ValueError("invalid outcome values")
    except (KeyError, TypeError, ValueError):
        return OutcomeCalculation(OutcomeStatus.INVALID_DATA, None, None, None, None, None, evaluated_at_utc)
    return OutcomeCalculation(OutcomeStatus.MATURED, actual_high, actual_low, close, actual_high - reference_price, reference_price - actual_low, evaluated_at_utc)


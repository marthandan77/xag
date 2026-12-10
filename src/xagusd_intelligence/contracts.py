"""Stable, dependency-free data contracts for the forecasting system."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from math import isfinite
from types import MappingProxyType
from typing import Any, Mapping


class ContractError(ValueError):
    """Raised when a persisted contract violates an invariant."""


class OutcomeStatus(StrEnum):
    PENDING = "PENDING"
    MATURED = "MATURED"
    PENDING_DATA = "PENDING_DATA"
    INVALID_DATA = "INVALID_DATA"
    REVISED = "REVISED"


class DataQualityStatus(StrEnum):
    VALID = "VALID"
    WARNING = "WARNING"
    INVALID = "INVALID"


class ModelIdentity(StrEnum):
    CHRONOS3_BASELINE = "chronos3_baseline"
    CHRONOS3_LIGHTGBM = "chronos3_lightgbm"
    CHRONOS3_RIVER = "chronos3_river"
    COMBINED_CANDIDATE = "combined_candidate"


def require_utc(value: datetime, field_name: str) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ContractError(f"{field_name} must be timezone-aware UTC")
    if value.utcoffset().total_seconds() != 0:
        raise ContractError(f"{field_name} must use UTC")
    return value


def require_finite(value: float, field_name: str) -> float:
    if not isfinite(value):
        raise ContractError(f"{field_name} must be finite")
    return float(value)


def readonly_metadata(values: Mapping[str, Any]) -> Mapping[str, Any]:
    return MappingProxyType(dict(values))


@dataclass(frozen=True, slots=True)
class MarketBar:
    timestamp_utc: datetime
    instrument: str
    timeframe: str
    open: float
    high: float
    low: float
    close: float
    provider: str
    provider_symbol: str
    source_timestamp: str
    retrieved_at_utc: datetime
    volume: float | None = None
    quality_status: DataQualityStatus = DataQualityStatus.VALID

    def __post_init__(self) -> None:
        require_utc(self.timestamp_utc, "timestamp_utc")
        require_utc(self.retrieved_at_utc, "retrieved_at_utc")
        if self.instrument != "XAGUSD":
            raise ContractError("instrument must be XAGUSD")
        if self.timeframe != "M15":
            raise ContractError("timeframe must be M15")
        prices = {name: require_finite(getattr(self, name), name) for name in ("open", "high", "low", "close")}
        if prices["low"] > min(prices["open"], prices["close"]) or prices["high"] < max(prices["open"], prices["close"]):
            raise ContractError("OHLC relationship is invalid")
        if prices["low"] > prices["high"]:
            raise ContractError("low cannot exceed high")
        if self.volume is not None and self.volume < 0:
            raise ContractError("volume cannot be negative")


@dataclass(frozen=True, slots=True)
class ModelVersion:
    name: ModelIdentity
    version: str
    code_commit_sha: str
    artifact_hash: str | None = None
    pretrained_weights_frozen: bool = True

    def __post_init__(self) -> None:
        if not self.version or not self.code_commit_sha:
            raise ContractError("model version and code commit SHA are required")
        if self.name is ModelIdentity.CHRONOS3_BASELINE and not self.pretrained_weights_frozen:
            raise ContractError("Chronos-3 pretrained weights must remain frozen")


@dataclass(frozen=True, slots=True)
class ForecastRecord:
    forecast_id: str
    created_at_utc: datetime
    forecast_date: str
    instrument: str
    timeframe: str
    horizon: str
    reference_price: float
    quantiles: Mapping[str, float]
    model: ModelVersion
    data_snapshot_id: str
    feature_snapshot_id: str
    news_cutoff_utc: datetime
    market_regime: str
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        require_utc(self.created_at_utc, "created_at_utc")
        require_utc(self.news_cutoff_utc, "news_cutoff_utc")
        if not self.forecast_id or self.instrument != "XAGUSD" or self.timeframe != "M15":
            raise ContractError("forecast identity is invalid")
        require_finite(self.reference_price, "reference_price")
        required = {"P10", "P50", "P90"}
        if not required.issubset(self.quantiles):
            raise ContractError("quantiles must include P10, P50, and P90")
        for name, value in self.quantiles.items():
            require_finite(value, f"quantiles[{name}]")
        if not (self.quantiles["P10"] <= self.quantiles["P50"] <= self.quantiles["P90"]):
            raise ContractError("quantiles must be monotonically ordered")
        object.__setattr__(self, "quantiles", readonly_metadata(self.quantiles))
        object.__setattr__(self, "metadata", readonly_metadata(self.metadata))


@dataclass(frozen=True, slots=True)
class OutcomeRecord:
    forecast_id: str
    evaluated_at_utc: datetime
    status: OutcomeStatus
    actual_high: float | None = None
    actual_low: float | None = None
    actual_close: float | None = None
    revision: int = 0

    def __post_init__(self) -> None:
        require_utc(self.evaluated_at_utc, "evaluated_at_utc")
        if not self.forecast_id or self.revision < 0:
            raise ContractError("outcome identity is invalid")
        values = (self.actual_high, self.actual_low, self.actual_close)
        if self.status is OutcomeStatus.MATURED and any(value is None for value in values):
            raise ContractError("matured outcomes require actual high, low, and close")
        for value in values:
            if value is not None:
                require_finite(value, "actual outcome")
        if self.actual_high is not None and self.actual_low is not None and self.actual_low > self.actual_high:
            raise ContractError("actual low cannot exceed actual high")


@dataclass(frozen=True, slots=True)
class AppSettings:
    instrument: str = "XAGUSD"
    timeframe: str = "M15"
    timezone: str = "UTC"
    primary_provider: str = "tickerlayer"
    news_provider: str = "finnhub"
    chronos_device: str = "cpu"
    allow_trading: bool = False

    def __post_init__(self) -> None:
        if (self.instrument, self.timeframe, self.timezone) != ("XAGUSD", "M15", "UTC"):
            raise ContractError("frozen instrument, timeframe, and timezone cannot be changed")
        if self.chronos_device.lower() != "cpu":
            raise ContractError("production inference must be CPU-only")
        if self.allow_trading:
            raise ContractError("trading execution is prohibited")


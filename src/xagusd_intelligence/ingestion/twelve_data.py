"""Twelve Data XAG/USD M15 adapter with fail-closed validation."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from xagusd_intelligence.contracts import ContractError, MarketBar


class ProviderError(RuntimeError):
    """Raised for provider, authentication, entitlement, or schema failures."""


class TwelveDataClient:
    BASE_URL = "https://api.twelvedata.com"
    SYMBOL = "XAG/USD"
    INTERVAL = "15min"

    def __init__(self, api_key: str | None = None, timeout_seconds: float = 30.0) -> None:
        self.api_key = api_key or os.getenv("TWELVEDATA_API_KEY")
        self.timeout_seconds = timeout_seconds

    def _request(self, endpoint: str, params: dict[str, str]) -> dict:
        if not self.api_key:
            raise ProviderError("TWELVEDATA_API_KEY is not configured")
        query = urlencode({**params, "apikey": self.api_key})
        request = Request(f"{self.BASE_URL}/{endpoint}?{query}", headers={"User-Agent": "xagusd-chronos/0.1"})
        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except Exception as exc:  # urllib errors vary by platform and are wrapped consistently.
            raise ProviderError("Twelve Data request failed") from exc
        if not isinstance(payload, dict):
            raise ProviderError("Twelve Data returned a non-object response")
        if payload.get("status") == "error" or "code" in payload and "values" not in payload:
            message = str(payload.get("message", "provider returned an error"))
            raise ProviderError(message)
        return payload

    def validate_symbol(self) -> dict:
        """Verify the exact configured symbol before accepting market data."""
        payload = self._request("symbol_search", {"symbol": self.SYMBOL, "type": "forex"})
        results = payload.get("data", payload.get("values", []))
        if not isinstance(results, list):
            raise ProviderError("symbol validation response has no result list")
        exact = [item for item in results if isinstance(item, dict) and item.get("symbol") == self.SYMBOL]
        if not exact:
            raise ProviderError(f"exact provider symbol {self.SYMBOL} was not verified")
        return exact[0]

    def fetch_bars(self, *, outputsize: int = 500, start_date: str | None = None, end_date: str | None = None) -> list[MarketBar]:
        if outputsize < 1 or outputsize > 5000:
            raise ValueError("outputsize must be between 1 and 5000")
        params = {"symbol": self.SYMBOL, "interval": self.INTERVAL, "outputsize": str(outputsize), "timezone": "UTC"}
        if start_date:
            params["start_date"] = start_date
        if end_date:
            params["end_date"] = end_date
        payload = self._request("time_series", params)
        meta = payload.get("meta", {})
        if meta.get("symbol") not in (None, self.SYMBOL):
            raise ProviderError("provider returned an unexpected symbol")
        values = payload.get("values")
        if not isinstance(values, list):
            raise ProviderError("time series response has no values")
        retrieved = datetime.now(timezone.utc)
        bars: list[MarketBar] = []
        for item in values:
            try:
                timestamp = datetime.fromisoformat(str(item["datetime"]).replace("Z", "+00:00"))
                if timestamp.tzinfo is None:
                    timestamp = timestamp.replace(tzinfo=timezone.utc)
                bars.append(MarketBar(timestamp, "XAGUSD", "M15", float(item["open"]), float(item["high"]), float(item["low"]), float(item["close"]), "twelve_data", self.SYMBOL, str(item["datetime"]), retrieved, float(item["volume"]) if item.get("volume") is not None else None))
            except (KeyError, TypeError, ValueError, ContractError) as exc:
                raise ProviderError("invalid OHLC record in Twelve Data response") from exc
        return bars


"""Twelve Data XAG/USD M15 adapter with fail-closed validation."""
from __future__ import annotations
import json
import os
from datetime import datetime, timezone
from urllib.parse import urlencode
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from xagusd_intelligence.contracts import ContractError, MarketBar

class ProviderError(RuntimeError):
    pass

class TwelveDataClient:
    BASE_URL = "https://api.twelvedata.com"
    SYMBOL = "XAG/USD"
    INTERVAL = "15min"

    def __init__(self, api_key: str | None = None, timeout_seconds: float = 30.0):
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
        except HTTPError as exc:
            detail = ""
            try:
                detail = exc.read().decode("utf-8", errors="replace")[:300]
            except Exception:
                pass
            raise ProviderError(f"Twelve Data HTTP {exc.code}: {detail or exc.reason}") from exc
        except URLError as exc:
            raise ProviderError(f"Twelve Data network error: {exc.reason}") from exc
        except (TimeoutError, OSError) as exc:
            raise ProviderError(f"Twelve Data connection error: {exc}") from exc
        if not isinstance(payload, dict):
            raise ProviderError("Twelve Data returned a non-object response")
        if payload.get("status") == "error" or ("code" in payload and "values" not in payload):
            raise ProviderError(str(payload.get("message", "provider returned an error")))
        return payload

    def fetch_bars(self, *, outputsize: int = 500) -> list[MarketBar]:
        if outputsize < 1 or outputsize > 5000:
            raise ValueError("outputsize must be between 1 and 5000")
        payload = self._request("time_series", {"symbol": self.SYMBOL, "interval": self.INTERVAL, "outputsize": str(outputsize), "timezone": "UTC"})
        meta = payload.get("meta", {})
        if meta.get("symbol") not in (None, self.SYMBOL):
            raise ProviderError("provider returned an unexpected symbol")
        values = payload.get("values")
        if not isinstance(values, list):
            raise ProviderError("time series response has no values")
        retrieved = datetime.now(timezone.utc)
        bars = []
        for item in values:
            try:
                timestamp = datetime.fromisoformat(str(item["datetime"]).replace("Z", "+00:00"))
                if timestamp.tzinfo is None:
                    timestamp = timestamp.replace(tzinfo=timezone.utc)
                bars.append(MarketBar(timestamp, "XAGUSD", "M15", float(item["open"]), float(item["high"]), float(item["low"]), float(item["close"]), "twelve_data", self.SYMBOL, str(item["datetime"]), retrieved, float(item["volume"]) if item.get("volume") is not None else None))
            except (KeyError, TypeError, ValueError, ContractError) as exc:
                raise ProviderError("invalid OHLC record in Twelve Data response") from exc
        return bars


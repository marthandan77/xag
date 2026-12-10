"""TickerLayer XAGUSD commodity adapter."""
from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from xagusd_intelligence.contracts import ContractError, MarketBar


class TickerLayerError(RuntimeError):
    pass


class TickerLayerClient:
    BASE_URL = "https://api.tickerlayer.com"
    SYMBOL = "XAGUSD"

    def __init__(self, api_key: str | None = None, timeout_seconds: float = 30.0):
        self.api_key = api_key or os.getenv("TICKERLAYER_API_KEY")
        self.timeout_seconds = timeout_seconds

    def fetch_bars(self, limit: int = 5000, lookback_days: int = 180) -> list[MarketBar]:
        if not self.api_key:
            raise TickerLayerError("TICKERLAYER_API_KEY is not configured")
        if lookback_days < 1 or lookback_days > 180:
            raise ValueError("TickerLayer 15-minute lookback_days must be between 1 and 180")
        end = datetime.now(timezone.utc).date()
        start = end - timedelta(days=lookback_days)
        url = f"{self.BASE_URL}/commodities/agg/{self.SYMBOL}/15/minute/{start.isoformat()}/{end.isoformat()}?sort=desc&limit={min(max(limit, 1), 5000)}"
        request = Request(url, headers={"x-api-key": self.api_key, "User-Agent": "xagusd-chronos/0.1"})
        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            detail = ""
            try:
                detail = exc.read().decode("utf-8", errors="replace")[:300]
            except Exception:
                pass
            raise TickerLayerError(f"TickerLayer HTTP {exc.code}: {detail or exc.reason}") from exc
        except URLError as exc:
            raise TickerLayerError(f"TickerLayer network error: {exc.reason}") from exc
        except (TimeoutError, OSError) as exc:
            raise TickerLayerError(f"TickerLayer connection error: {exc}") from exc
        if not isinstance(payload, dict) or payload.get("symbol") not in (None, self.SYMBOL):
            raise TickerLayerError("TickerLayer returned an unexpected symbol")
        rows = payload.get("results")
        if not isinstance(rows, list) or not rows:
            raise TickerLayerError(f"TickerLayer returned no data for exact symbol {self.SYMBOL}")
        retrieved = datetime.now(timezone.utc)
        bars = []
        for row in rows:
            try:
                timestamp = datetime.fromtimestamp(int(row["t"]) / 1000, timezone.utc)
                bars.append(MarketBar(timestamp, "XAGUSD", "M15", float(row["o"]), float(row["h"]), float(row["l"]), float(row["c"]), "tickerlayer", self.SYMBOL, str(row["t"]), retrieved, float(row["v"]) if row.get("v") is not None else None))
            except (KeyError, TypeError, ValueError, ContractError) as exc:
                raise TickerLayerError("TickerLayer returned an invalid OHLC record") from exc
        return bars

    def fetch_snapshot(self) -> dict:
        """Fetch the current indicative quote, last price, and previous close."""
        if not self.api_key:
            raise TickerLayerError("TICKERLAYER_API_KEY is not configured")
        request = Request(f"{self.BASE_URL}/commodities/snapshot/{self.SYMBOL}", headers={"x-api-key": self.api_key, "User-Agent": "xagusd-chronos/0.1"})
        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            raise TickerLayerError(f"TickerLayer snapshot HTTP {exc.code}: {exc.reason}") from exc
        except URLError as exc:
            raise TickerLayerError(f"TickerLayer snapshot network error: {exc.reason}") from exc
        if not isinstance(payload, dict) or payload.get("symbol") not in (None, self.SYMBOL):
            raise TickerLayerError("TickerLayer returned an unexpected snapshot symbol")
        if payload.get("last_price") is None and payload.get("bid") is None and payload.get("ask") is None:
            raise TickerLayerError("TickerLayer returned an empty XAGUSD snapshot")
        return payload


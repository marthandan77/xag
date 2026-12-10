"""Alpaca FX-rate adapter for the configured XAGUSD symbol.

Alpaca support for this exact precious-metal symbol must be validated by the
account. The adapter never substitutes another instrument.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from xagusd_intelligence.contracts import ContractError, MarketBar


class AlpacaProviderError(RuntimeError):
    pass


class AlpacaMarketDataClient:
    BASE_URL = "https://data.alpaca.markets/v1beta1/forex/rates"
    SYMBOL = "XAGUSD"

    def __init__(self, key: str | None = None, secret: str | None = None, timeout_seconds: float = 30.0):
        self.key = key or os.getenv("ALPACA_API_KEY")
        self.secret = secret or os.getenv("ALPACA_SECRET_KEY")
        self.timeout_seconds = timeout_seconds

    def fetch_bars(self, limit: int = 500) -> list[MarketBar]:
        if not self.key or not self.secret:
            raise AlpacaProviderError("ALPACA_API_KEY and ALPACA_SECRET_KEY are not configured")
        query = urlencode({"currency_pairs": self.SYMBOL, "timeframe": "1Min", "limit": str(min(max(limit * 15, 15), 10000)), "sort": "desc"})
        request = Request(f"{self.BASE_URL}?{query}", headers={"APCA-API-KEY-ID": self.key, "APCA-API-SECRET-KEY": self.secret, "User-Agent": "xagusd-chronos/0.1"})
        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                payload = json.loads(response.read().decode())
        except Exception as exc:
            raise AlpacaProviderError("Alpaca market-data request failed") from exc
        rows = payload.get("rates", {}).get(self.SYMBOL, payload.get("rates", [])) if isinstance(payload, dict) else []
        if not isinstance(rows, list) or not rows:
            raise AlpacaProviderError(f"Alpaca returned no data for exact symbol {self.SYMBOL}; no instrument substitution is permitted")
        bars = []
        for row in rows:
            try:
                timestamp = datetime.fromisoformat(str(row.get("t", row.get("timestamp"))).replace("Z", "+00:00"))
                if timestamp.tzinfo is None:
                    timestamp = timestamp.replace(tzinfo=timezone.utc)
                bars.append(MarketBar(timestamp, "XAGUSD", "M15", float(row["o"]), float(row["h"]), float(row["l"]), float(row["c"]), "alpaca", self.SYMBOL, str(row.get("t", row.get("timestamp"))), datetime.now(timezone.utc)))
            except (KeyError, TypeError, ValueError, ContractError) as exc:
                raise AlpacaProviderError("Alpaca returned an invalid market-data record") from exc
        return bars


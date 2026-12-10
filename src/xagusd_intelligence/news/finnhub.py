"""Finnhub company-news adapter; raw text is preserved and never interpreted by an LLM."""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from urllib.parse import urlencode
from urllib.request import Request, urlopen


class NewsProviderError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class NewsRecord:
    news_id: str
    headline: str
    summary: str
    source: str
    url: str
    published_at_utc: datetime
    retrieved_at_utc: datetime
    category: str = "other"
    symbols: tuple[str, ...] = ()
    content_hash: str = ""

    def __post_init__(self) -> None:
        if self.published_at_utc.tzinfo is None or self.retrieved_at_utc.tzinfo is None:
            raise ValueError("news timestamps must be timezone-aware")
        if not self.content_hash:
            normalized = " ".join((self.headline + " " + self.summary).lower().split())
            object.__setattr__(self, "content_hash", hashlib.sha256(normalized.encode()).hexdigest())


class FinnhubClient:
    BASE_URL = "https://finnhub.io/api/v1/company-news"

    def __init__(self, api_key: str | None = None, timeout_seconds: float = 30.0) -> None:
        self.api_key = api_key or os.getenv("FINNHUB_API_KEY")
        self.timeout_seconds = timeout_seconds

    def fetch(self, start_date: str, end_date: str, symbol: str = "XAGUSD") -> list[NewsRecord]:
        if not self.api_key:
            raise NewsProviderError("FINNHUB_API_KEY is not configured")
        query = urlencode({"symbol": symbol, "from": start_date, "to": end_date, "token": self.api_key})
        request = Request(f"{self.BASE_URL}?{query}", headers={"User-Agent": "xagusd-chronos/0.1"})
        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                payload = json.loads(response.read().decode())
        except Exception as exc:
            raise NewsProviderError("Finnhub request failed") from exc
        if not isinstance(payload, list):
            raise NewsProviderError("Finnhub returned an invalid news payload")
        retrieved = datetime.now(timezone.utc)
        records = []
        for item in payload:
            try:
                published = datetime.fromtimestamp(int(item["datetime"]), timezone.utc)
                records.append(NewsRecord(str(item.get("id", "")), str(item.get("headline", "")), str(item.get("summary", "")), str(item.get("source", "")), str(item.get("url", "")), published, retrieved, symbols=tuple(item.get("related", "").split(",")) if item.get("related") else ()))
            except (KeyError, TypeError, ValueError) as exc:
                raise NewsProviderError("invalid Finnhub news record") from exc
        return records


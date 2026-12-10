import json
from datetime import timezone

import pytest

from xagusd_intelligence.ingestion.twelve_data import ProviderError, TwelveDataClient


class FakeResponse:
    def __init__(self, value):
        self.value = json.dumps(value).encode()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def read(self):
        return self.value


def test_fetch_bars_uses_exact_symbol_and_normalizes_utc(monkeypatch):
    calls = []
    payload = {"meta": {"symbol": "XAG/USD"}, "values": [{"datetime": "2026-12-10 08:00:00", "open": "30", "high": "31", "low": "29", "close": "30.5"}]}
    monkeypatch.setattr("xagusd_intelligence.ingestion.twelve_data.urlopen", lambda request, timeout: (calls.append(request.full_url) or FakeResponse(payload)))
    bars = TwelveDataClient("secret").fetch_bars(outputsize=1)
    assert len(bars) == 1
    assert bars[0].timestamp_utc.tzinfo == timezone.utc
    assert "symbol=XAG%2FUSD" in calls[0]
    assert "apikey=secret" in calls[0]


def test_missing_key_fails_closed(monkeypatch):
    monkeypatch.delenv("TWELVEDATA_API_KEY", raising=False)
    with pytest.raises(ProviderError, match="not configured"):
        TwelveDataClient().fetch_bars()


def test_wrong_symbol_is_rejected(monkeypatch):
    monkeypatch.setattr("xagusd_intelligence.ingestion.twelve_data.urlopen", lambda *args, **kwargs: FakeResponse({"data": [{"symbol": "XAU/USD"}]}))
    with pytest.raises(ProviderError, match="exact provider symbol"):
        TwelveDataClient("secret").validate_symbol()


def test_provider_error_does_not_leak_key(monkeypatch):
    monkeypatch.setattr("xagusd_intelligence.ingestion.twelve_data.urlopen", lambda *args, **kwargs: FakeResponse({"status": "error", "message": "invalid api key"}))
    with pytest.raises(ProviderError, match="invalid api key") as error:
        TwelveDataClient("super-secret").fetch_bars()
    assert "super-secret" not in str(error.value)


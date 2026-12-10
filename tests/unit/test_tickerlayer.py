import json
import pytest

from xagusd_intelligence.ingestion.tickerlayer import TickerLayerClient, TickerLayerError


def test_missing_key_fails_closed(monkeypatch):
    monkeypatch.delenv("TICKERLAYER_API_KEY", raising=False)
    with pytest.raises(TickerLayerError, match="not configured"):
        TickerLayerClient().fetch_bars()


def test_exact_xagusd_15m_bars_are_parsed(monkeypatch):
    class Response:
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def read(self): return json.dumps({"symbol": "XAGUSD", "results": [{"o": 30, "h": 31, "l": 29, "c": 30.5, "t": 1790000000000, "v": None}]}).encode()
    calls = []
    monkeypatch.setattr("xagusd_intelligence.ingestion.tickerlayer.urlopen", lambda request, timeout: (calls.append(request), Response())[1])
    bars = TickerLayerClient("secret").fetch_bars(1)
    assert bars[0].provider_symbol == "XAGUSD"
    assert "15/minute" in calls[0].full_url
    assert bars[0].timestamp_utc.tzinfo is not None


def test_lookback_window_is_bounded():
    with pytest.raises(ValueError, match="between 1 and 180"):
        TickerLayerClient("secret").fetch_bars(lookback_days=181)


def test_snapshot_returns_live_quote_fields(monkeypatch):
    class Response:
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def read(self): return json.dumps({"symbol": "XAGUSD", "bid": 30.1, "ask": 30.2, "last_price": 30.15, "prev_close": 30.0, "change_percent": 0.5}).encode()
    calls = []
    monkeypatch.setattr("xagusd_intelligence.ingestion.tickerlayer.urlopen", lambda request, timeout: (calls.append(request), Response())[1])
    snapshot = TickerLayerClient("secret").fetch_snapshot()
    assert snapshot["last_price"] == 30.15
    assert calls[0].full_url.endswith("/commodities/snapshot/XAGUSD")


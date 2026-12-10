import pytest

from xagusd_intelligence.ingestion.alpaca import AlpacaMarketDataClient, AlpacaProviderError


def test_missing_alpaca_credentials_fails_closed(monkeypatch):
    monkeypatch.delenv("ALPACA_API_KEY", raising=False)
    monkeypatch.delenv("ALPACA_SECRET_KEY", raising=False)
    with pytest.raises(AlpacaProviderError, match="not configured"):
        AlpacaMarketDataClient().fetch_bars()


def test_no_data_never_substitutes_another_instrument(monkeypatch):
    class Response:
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def read(self): return b'{"rates": {}}'
    monkeypatch.setattr("xagusd_intelligence.ingestion.alpaca.urlopen", lambda *args, **kwargs: Response())
    with pytest.raises(AlpacaProviderError, match="no instrument substitution"):
        AlpacaMarketDataClient("key", "secret").fetch_bars()


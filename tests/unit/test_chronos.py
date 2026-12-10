import pytest

from xagusd_intelligence.forecasting.chronos import Chronos3Adapter, ChronosUnavailable, benchmark


class FakePredictor:
    def predict_quantiles(self, context, prediction_length, quantile_levels):
        return [[29.0] * prediction_length, [30.0] * prediction_length, [31.0] * prediction_length]


def test_adapter_returns_quantiles_on_cpu():
    adapter = Chronos3Adapter(predictor=FakePredictor())
    result = adapter.predict([29.0, 30.0], 4)
    assert result.device == "cpu"
    assert result.quantiles["P50"] == (30.0,) * 4
    assert benchmark(adapter, [29.0, 30.0], 2)["seconds_per_forecast"] >= 0


def test_non_cpu_is_rejected():
    with pytest.raises(ValueError):
        Chronos3Adapter(device="cuda")


def test_missing_official_package_fails_closed(monkeypatch):
    monkeypatch.setattr("xagusd_intelligence.forecasting.chronos.importlib.import_module", lambda _: (_ for _ in ()).throw(ImportError()))
    with pytest.raises(ChronosUnavailable):
        Chronos3Adapter().predict([1.0, 2.0], 1)


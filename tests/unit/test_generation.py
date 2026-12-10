from datetime import datetime, timezone

import pytest

from xagusd_intelligence.forecasting.chronos import Chronos3Adapter
from xagusd_intelligence.forecasting.generation import generate_standard_forecasts


class FakePredictor:
    def predict_quantiles(self, context, prediction_length, quantile_levels):
        return [[29.0] * prediction_length, [30.0] * prediction_length, [31.0] * prediction_length]


def test_standard_horizons_and_pending_aggregate_outputs():
    forecasts = generate_standard_forecasts(Chronos3Adapter(predictor=FakePredictor()), [29.0, 30.0], 30.0, datetime.now(timezone.utc), 7)
    assert [forecast.bars for forecast in forecasts] == [4, 16, 32, 7]
    assert forecasts[0].daily_high is None
    assert forecasts[0].upward_excursion is None


def test_remaining_day_requires_positive_bars():
    with pytest.raises(ValueError):
        generate_standard_forecasts(Chronos3Adapter(predictor=FakePredictor()), [29.0, 30.0], 30.0, datetime.now(timezone.utc), 0)


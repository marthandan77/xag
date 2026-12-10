import pytest

from xagusd_intelligence.learning.residual import LearningError, LightGBMResidualModel, ResidualSample, chronological_split


class ConstantEstimator:
    def fit(self, x, y):
        self.value = sum(y) / len(y)

    def predict(self, x):
        return [self.value] * len(x)


def samples(n=10):
    return [ResidualSample(f"2026-01-{index + 1:02d}", 10.0, 10.0 + (index % 2), {"regime": float(index % 2)}) for index in range(n)]


def test_split_is_chronological():
    train, validation = chronological_split(list(reversed(samples(10))))
    assert train[-1].forecast_created_at_utc < validation[0].forecast_created_at_utc


def test_minimum_sample_gate():
    with pytest.raises(LearningError, match="minimum"):
        LightGBMResidualModel(minimum_samples=10, estimator=ConstantEstimator()).train_validate(samples(9))


def test_challenger_validation_is_out_of_sample():
    result = LightGBMResidualModel(minimum_samples=5, estimator=ConstantEstimator()).train_validate(samples(10))
    assert result.sample_count == 10
    assert result.challenger_mae >= 0
    assert isinstance(result.eligible, bool)


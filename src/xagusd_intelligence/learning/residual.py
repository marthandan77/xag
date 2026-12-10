"""LightGBM residual challenger with chronological and sample gates."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


class LearningError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class ResidualSample:
    forecast_created_at_utc: str
    baseline_prediction: float
    actual_value: float
    features: dict[str, float]

    @property
    def residual(self) -> float:
        return self.actual_value - self.baseline_prediction


@dataclass(frozen=True, slots=True)
class ValidationResult:
    sample_count: int
    baseline_mae: float
    challenger_mae: float
    improvement: float
    eligible: bool


def chronological_split(samples: list[ResidualSample], validation_fraction: float = 0.2) -> tuple[list[ResidualSample], list[ResidualSample]]:
    if not 0 < validation_fraction < 1 or len(samples) < 2:
        raise ValueError("at least two samples and a valid validation fraction are required")
    ordered = sorted(samples, key=lambda sample: sample.forecast_created_at_utc)
    cut = max(1, min(len(ordered) - 1, int(len(ordered) * (1 - validation_fraction))))
    return ordered[:cut], ordered[cut:]


class LightGBMResidualModel:
    def __init__(self, minimum_samples: int = 30, estimator: Any | None = None):
        self.minimum_samples = minimum_samples
        self.estimator = estimator

    def _estimator(self):
        if self.estimator is not None:
            return self.estimator
        try:
            import lightgbm as lgb
        except ImportError as exc:
            raise LearningError("lightgbm is required to train residual challengers") from exc
        return lgb.LGBMRegressor(objective="regression", random_state=0, n_estimators=100, verbosity=-1)

    @staticmethod
    def _matrix(samples: list[ResidualSample]) -> tuple[list[list[float]], list[float]]:
        keys = sorted({key for sample in samples for key in sample.features})
        return [[sample.features.get(key, 0.0) for key in keys] for sample in samples], [sample.residual for sample in samples]

    def train_validate(self, samples: list[ResidualSample]) -> ValidationResult:
        if len(samples) < self.minimum_samples:
            raise LearningError(f"minimum residual samples not met: {len(samples)} < {self.minimum_samples}")
        train, validation = chronological_split(samples)
        model = self._estimator()
        x_train, y_train = self._matrix(train)
        x_valid, y_valid = self._matrix(validation)
        model.fit(x_train, y_train)
        predictions = model.predict(x_valid)
        baseline_errors = [abs(sample.residual) for sample in validation]
        challenger_errors = [abs(float(prediction) - sample.residual) for prediction, sample in zip(predictions, validation)]
        baseline_mae = sum(baseline_errors) / len(baseline_errors)
        challenger_mae = sum(challenger_errors) / len(challenger_errors)
        return ValidationResult(len(samples), baseline_mae, challenger_mae, baseline_mae - challenger_mae, challenger_mae < baseline_mae)


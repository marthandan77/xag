"""Metrics for mature forecast/actual pairs only."""

from __future__ import annotations

from dataclasses import dataclass
from math import sqrt
from typing import Iterable


@dataclass(frozen=True, slots=True)
class EvaluationMetrics:
    sample_count: int
    mae: float | None
    rmse: float | None
    bias: float | None
    pinball_loss: dict[str, float]
    interval_coverage: float | None
    interval_width: float | None
    directional_accuracy: float | None


def _finite_pairs(predictions: Iterable[float], actuals: Iterable[float]) -> list[tuple[float, float]]:
    pairs = []
    for prediction, actual in zip(predictions, actuals):
        if prediction == prediction and actual == actual and abs(prediction) != float("inf") and abs(actual) != float("inf"):
            pairs.append((float(prediction), float(actual)))
    return pairs


def evaluate(predictions: Iterable[float], actuals: Iterable[float], quantile_predictions: dict[str, Iterable[float]] | None = None, quantile_actuals: Iterable[float] | None = None, reference_prices: Iterable[float] | None = None) -> EvaluationMetrics:
    pairs = _finite_pairs(predictions, actuals)
    if not pairs:
        return EvaluationMetrics(0, None, None, None, {}, None, None, None)
    errors = [prediction - actual for prediction, actual in pairs]
    mae = sum(abs(error) for error in errors) / len(errors)
    rmse = sqrt(sum(error * error for error in errors) / len(errors))
    pinball: dict[str, float] = {}
    coverage = width = None
    if quantile_predictions and quantile_actuals is not None:
        actual_values = list(quantile_actuals)
        for name, values in quantile_predictions.items():
            q = int(name[1:]) / 100
            losses = []
            for index, value in enumerate(values):
                if index < len(actual_values) and value == value and actual_values[index] == actual_values[index]:
                    error = actual_values[index] - value
                    losses.append(max(q * error, (q - 1) * error))
            if losses:
                pinball[name] = sum(losses) / len(losses)
        if all(name in quantile_predictions for name in ("P10", "P90")):
            lows, highs = list(quantile_predictions["P10"]), list(quantile_predictions["P90"])
            valid = [(low, high, actual_values[i]) for i, (low, high) in enumerate(zip(lows, highs)) if i < len(actual_values) and low <= high]
            if valid:
                coverage = sum(low <= actual <= high for low, high, actual in valid) / len(valid)
                width = sum(high - low for low, high, _ in valid) / len(valid)
    directional = None
    if reference_prices is not None:
        refs = list(reference_prices)
        direction_pairs = [(prediction, actual, refs[i]) for i, (prediction, actual) in enumerate(pairs) if i < len(refs)]
        if direction_pairs:
            directional = sum((prediction - ref) * (actual - ref) >= 0 for prediction, actual, ref in direction_pairs) / len(direction_pairs)
    return EvaluationMetrics(len(pairs), mae, rmse, sum(errors) / len(errors), pinball, coverage, width, directional)


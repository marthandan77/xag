"""Chronos-3 adapter with explicit CPU and dependency guards."""

from __future__ import annotations

import importlib
import time
from dataclasses import dataclass
from typing import Any, Callable


class ChronosUnavailable(RuntimeError):
    """Raised when Chronos-3 cannot be used in the current environment."""


@dataclass(frozen=True, slots=True)
class QuantileForecast:
    horizon: int
    quantiles: dict[str, tuple[float, ...]]
    model_name: str
    device: str


class Chronos3Adapter:
    def __init__(self, model_name: str = "amazon/chronos-3-mini", device: str = "cpu", predictor: Callable[..., Any] | None = None):
        if device.lower() != "cpu":
            raise ValueError("Chronos-3 production inference must be CPU-only")
        self.model_name, self.device, self._predictor = model_name, "cpu", predictor

    def _load(self) -> Any:
        if self._predictor is not None:
            return self._predictor
        try:
            module = importlib.import_module("chronos")
        except ImportError as exc:
            raise ChronosUnavailable("install the official chronos-forecasting package before inference") from exc
        pipeline_type = getattr(module, "ChronosPipeline", None) or getattr(module, "Chronos3Pipeline", None)
        if pipeline_type is None:
            raise ChronosUnavailable("installed Chronos package does not expose a supported pipeline")
        try:
            return pipeline_type.from_pretrained(self.model_name, device_map="cpu")
        except Exception as exc:
            raise ChronosUnavailable("Chronos-3 weights could not be loaded on CPU") from exc

    def predict(self, context: list[float], horizon: int, quantiles: tuple[float, ...] = (0.1, 0.5, 0.9)) -> QuantileForecast:
        if len(context) < 2 or horizon < 1:
            raise ValueError("context must contain at least two points and horizon must be positive")
        if any(value != value or value in (float("inf"), float("-inf")) for value in context):
            raise ValueError("context contains non-finite values")
        if not all(0 < q < 1 for q in quantiles):
            raise ValueError("quantiles must be between zero and one")
        predictor = self._load()
        try:
            raw = predictor.predict_quantiles(context, prediction_length=horizon, quantile_levels=list(quantiles)) if self._predictor else predictor.predict_quantiles(context, prediction_length=horizon, quantile_levels=list(quantiles))
            values = raw.tolist() if hasattr(raw, "tolist") else raw
            if hasattr(values, "__len__") and len(values) == len(quantiles):
                quantile_values = values
            else:
                quantile_values = [values[i] for i in range(len(quantiles))]
            result = {f"P{int(q * 100):02d}": tuple(float(x) for x in row) for q, row in zip(quantiles, quantile_values)}
        except Exception as exc:
            raise ChronosUnavailable("Chronos-3 inference failed") from exc
        return QuantileForecast(horizon, result, self.model_name, self.device)


def benchmark(adapter: Chronos3Adapter, context: list[float], horizon: int, repeats: int = 1) -> dict[str, float | str]:
    if repeats < 1:
        raise ValueError("repeats must be positive")
    started = time.perf_counter()
    for _ in range(repeats):
        adapter.predict(context, horizon)
    elapsed = time.perf_counter() - started
    return {"model": adapter.model_name, "device": adapter.device, "repeats": repeats, "elapsed_seconds": elapsed, "seconds_per_forecast": elapsed / repeats}


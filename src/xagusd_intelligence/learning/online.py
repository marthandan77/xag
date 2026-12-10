"""Controlled River-compatible online learning updated only by mature outcomes."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


class OnlineLearningError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class LearningUpdate:
    accepted: bool
    sample_id: str
    prediction: float | None
    residual: float | None
    bounded_weight: float
    reason: str


class RiverOnlineResidual:
    def __init__(self, learning_rate: float = 0.01, max_update: float = 1.0, learner: Any | None = None):
        if not 0 < learning_rate <= 1 or max_update <= 0:
            raise ValueError("learning_rate must be in (0, 1] and max_update must be positive")
        self.learning_rate, self.max_update = learning_rate, max_update
        self.learner = learner
        self.seen_ids: set[str] = set()
        self.update_count = 0

    def _get_learner(self):
        if self.learner is not None:
            return self.learner
        try:
            from river import linear_model, optim
        except ImportError as exc:
            raise OnlineLearningError("river is required for online learning") from exc
        return linear_model.LinearRegression(optimizer=optim.SGD(learning_rate=self.learning_rate))

    def update(self, sample_id: str, features: dict[str, float], baseline_residual: float | None, matured: bool) -> LearningUpdate:
        if sample_id in self.seen_ids:
            return LearningUpdate(False, sample_id, None, None, 0.0, "duplicate sample")
        if not matured or baseline_residual is None:
            return LearningUpdate(False, sample_id, None, None, 0.0, "outcome is not matured")
        if baseline_residual != baseline_residual or abs(baseline_residual) == float("inf"):
            return LearningUpdate(False, sample_id, None, None, 0.0, "residual is not finite")
        self.seen_ids.add(sample_id)
        learner = self._get_learner()
        prediction = float(learner.predict_one(features)) if hasattr(learner, "predict_one") else float(learner.predict(features))
        bounded = max(-self.max_update, min(self.max_update, baseline_residual))
        if hasattr(learner, "learn_one"):
            learner.learn_one(features, bounded)
        else:
            learner.update(features, bounded)
        self.update_count += 1
        return LearningUpdate(True, sample_id, prediction, bounded, abs(bounded), "matured outcome accepted")


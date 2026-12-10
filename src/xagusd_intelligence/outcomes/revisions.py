"""Append-only outcome revision history."""

from __future__ import annotations

import json
from pathlib import Path

from .reconcile import OutcomeCalculation


class OutcomeRevisionStore:
    def __init__(self, path: str | Path):
        self.path = Path(path)

    def append(self, forecast_id: str, outcome: OutcomeCalculation) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        existing = self.all()
        revision = sum(1 for item in existing if item["forecast_id"] == forecast_id)
        payload = {"forecast_id": forecast_id, "revision": revision, "status": outcome.status.value, "actual_high": outcome.actual_high, "actual_low": outcome.actual_low, "actual_close": outcome.actual_close, "upward_excursion": outcome.upward_excursion, "downward_excursion": outcome.downward_excursion, "evaluated_at_utc": outcome.evaluated_at_utc.isoformat()}
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, sort_keys=True) + "\n")

    def all(self) -> list[dict]:
        if not self.path.exists():
            return []
        return [json.loads(line) for line in self.path.read_text(encoding="utf-8").splitlines()]


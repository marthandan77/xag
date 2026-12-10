"""Append-only JSONL journal for immutable forecast provenance."""

from __future__ import annotations

import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any, Iterable


class JournalError(RuntimeError):
    pass


REQUIRED_FIELDS = {
    "forecast_id", "forecast_created_at_utc", "forecast_date", "instrument", "timeframe", "forecast_horizon",
    "reference_price", "quantiles", "market_data_provider", "data_snapshot_id", "feature_snapshot_id",
    "news_cutoff_timestamp", "chronos3_version", "residual_model_version", "online_learning_version",
    "model_config_hash", "code_commit_sha", "market_regime",
}


class ForecastJournal:
    def __init__(self, path: str | Path):
        self.path = Path(path)

    def _read(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        records = []
        for line_number, line in enumerate(self.path.read_text(encoding="utf-8").splitlines(), 1):
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise JournalError(f"invalid journal JSON on line {line_number}") from exc
            if not isinstance(record, dict):
                raise JournalError(f"journal line {line_number} is not an object")
            records.append(record)
        return records

    def append(self, record: dict[str, Any]) -> None:
        missing = REQUIRED_FIELDS - record.keys()
        if missing:
            raise JournalError(f"forecast record missing fields: {sorted(missing)}")
        if not record["forecast_id"]:
            raise JournalError("forecast_id cannot be empty")
        existing = self._read()
        if any(item.get("forecast_id") == record["forecast_id"] for item in existing):
            raise JournalError(f"forecast_id already exists: {record['forecast_id']}")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        serialized = json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        with self.path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(serialized + "\n")

    def all(self) -> list[dict[str, Any]]:
        return self._read()

    def get(self, forecast_id: str) -> dict[str, Any]:
        for record in self._read():
            if record.get("forecast_id") == forecast_id:
                return record
        raise KeyError(forecast_id)


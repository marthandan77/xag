"""Atomic Parquet persistence for validated market bars."""

from __future__ import annotations

import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from xagusd_intelligence.contracts import MarketBar


class StorageError(RuntimeError):
    """Raised when persistence cannot be completed safely."""


def write_market_bars(path: str | Path, bars: list[MarketBar]) -> None:
    if not bars:
        raise StorageError("refusing to write an empty market-bar snapshot")
    try:
        import pyarrow as pa
        import pyarrow.parquet as pq
    except ImportError as exc:
        raise StorageError("pyarrow is required for Parquet persistence") from exc
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    table = pa.table({
        "timestamp_utc": [bar.timestamp_utc for bar in bars],
        "instrument": [bar.instrument for bar in bars],
        "timeframe": [bar.timeframe for bar in bars],
        "open": [bar.open for bar in bars], "high": [bar.high for bar in bars],
        "low": [bar.low for bar in bars], "close": [bar.close for bar in bars],
        "volume": [bar.volume for bar in bars], "provider": [bar.provider for bar in bars],
        "provider_symbol": [bar.provider_symbol for bar in bars],
        "source_timestamp": [bar.source_timestamp for bar in bars],
        "retrieved_at_utc": [bar.retrieved_at_utc for bar in bars],
        "quality_status": [bar.quality_status.value for bar in bars],
    })
    with NamedTemporaryFile(dir=destination.parent, suffix=".parquet", delete=False) as temporary:
        temporary_path = Path(temporary.name)
    try:
        pq.write_table(table, temporary_path)
        os.replace(temporary_path, destination)
    finally:
        temporary_path.unlink(missing_ok=True)


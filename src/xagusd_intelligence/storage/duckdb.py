"""DuckDB connection factory; dependency is installed for production workflows."""

from __future__ import annotations

from pathlib import Path


class StorageDependencyError(RuntimeError):
    pass


def connect(path: str | Path):
    try:
        import duckdb
    except ImportError as exc:
        raise StorageDependencyError("duckdb is required for database persistence") from exc
    database = Path(path)
    database.parent.mkdir(parents=True, exist_ok=True)
    return duckdb.connect(str(database))


# P08 audit — immutable forecast journal

## Result

Implemented and tested. Forecasts are append-only JSONL records with unique IDs and required provenance.

## Evidence

- Duplicate IDs are rejected without changing existing data.
- Required provider, data, feature, news, model, configuration, code, regime, and quantile fields are enforced.
- Historical retrieval preserves insertion order and exact record content.
- Malformed journal lines fail explicitly.

## Tests

`pytest -q` — 26 passed.

## Frozen-decision audit

Forecasts remain research-only, Chronos-3 provenance is preserved, downstream model identity is separate, and no trading execution or credential storage was added.

## Risks / next gate

The production journal needs DuckDB-backed indexing and concurrency locking when workflows are added. P09 should add maturity detection, actual outcome calculation, pending/invalid states, and revision history without altering forecast records.


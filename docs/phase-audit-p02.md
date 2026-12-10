# P02 audit — market-data ingestion

## Result

Implemented and unit-tested. The adapter is not operationally validated against a live Twelve Data account because no API key has been supplied.

## Evidence

- Exact symbol is fixed to `XAG/USD`; internal instrument remains `XAGUSD`.
- Time series requests use `15min` and request UTC timestamps.
- Missing credentials, transport errors, provider errors, unexpected symbols, malformed OHLC, and invalid values fail closed.
- API keys are read from `TWELVEDATA_API_KEY` and are not included in exception text.
- Live entitlement, historical depth, rate limits, and provider timestamp behavior remain an operational validation item.

## Tests

`pytest -q` — 11 passed.

## Frozen-decision audit

Instrument XAGUSD, M15 resolution, Twelve Data primary provider, UTC internal timestamps, CPU-only direction, no LLM, no trading execution, and secret-based credentials are preserved.

## Risks / next gate

The symbol-search response shape can vary by provider plan/version; the live validation workflow must be run once `TWELVEDATA_API_KEY` is configured. P03 adds persistent DuckDB/Parquet storage and should preserve raw provider payload metadata.


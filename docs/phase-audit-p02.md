# P02 audit — market-data ingestion

## Result

Implemented and unit-tested. The Twelve Data adapter is not operationally validated against a live account until the updated key is used in Actions.

## Evidence

- Exact symbol is fixed to `XAG/USD`; internal instrument remains `XAGUSD`.
- Twelve Data requests use the `15min` interval and UTC timestamps.
- Missing credentials, transport errors, provider errors, unexpected symbols, malformed OHLC, and invalid values fail closed.
- API keys are read from `TWELVEDATA_API_KEY`.
- Live entitlement, historical depth, rate limits, and provider timestamp behavior remain an operational validation item.

## Tests

`pytest -q` — 11 passed.

## Frozen-decision audit

Instrument XAGUSD, M15 resolution, Twelve Data market-data provider, UTC internal timestamps, CPU-only direction, no LLM, no trading execution, and secret-based credentials are preserved.

## Risks / next gate

The live validation workflow must confirm exact symbol availability, history depth, and plan limits. P03 adds persistent DuckDB/Parquet storage and should preserve raw provider payload metadata.


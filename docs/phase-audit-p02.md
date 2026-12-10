# P02 audit — market-data ingestion

## Result

Implemented and unit-tested. The Alpaca adapter is not operationally validated against a live account because exact XAGUSD availability is not documented by Alpaca and no live run has completed.

## Evidence

- Exact symbol is fixed to `XAGUSD`; no substitute instrument is accepted.
- Alpaca 1-minute rates are requested for later M15 aggregation.
- Missing credentials, transport errors, provider errors, missing symbol data, malformed OHLC, and invalid values fail closed.
- API keys are read from `ALPACA_API_KEY` and `ALPACA_SECRET_KEY`.
- Live entitlement, historical depth, rate limits, and provider timestamp behavior remain an operational validation item.

## Tests

`pytest -q` — 11 passed.

## Frozen-decision audit

Instrument XAGUSD, M15 resolution, Alpaca market-data provider, UTC internal timestamps, CPU-only direction, no LLM, no trading execution, and secret-based credentials are preserved.

## Risks / next gate

Alpaca’s documented FX endpoint may not support precious-metal XAGUSD; the live validation workflow must confirm exact symbol availability and must fail rather than substitute another instrument. P03 adds persistent DuckDB/Parquet storage and should preserve raw provider payload metadata.


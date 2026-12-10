# P04 audit — features and regimes

## Result

Implemented and tested with deterministic synthetic M15 data.

## Evidence

- Price structure, returns, EMA trend, ATR/realised volatility, RSI, momentum, and UTC session features are implemented.
- Features use rolling/expanding historical calculations only; no future rows are referenced.
- Warm-up periods remain null rather than fabricated.
- Feature version is persisted in every feature row.
- Regimes are deterministic and return `UNKNOWN` until required history exists.

## Tests

`pytest -q` — 15 passed.

## Frozen-decision audit

XAGUSD/M15, UTC, evidence-driven features, deterministic regimes, no LLM, no trading, and CPU-compatible architecture are preserved.

## Risks / next gate

ADX, MACD, cross-market context, and configurable regime persistence can be added after validation needs are demonstrated. P05 should add raw news ingestion and deterministic taxonomy/deduplication without treating sentiment as a direct trading signal.


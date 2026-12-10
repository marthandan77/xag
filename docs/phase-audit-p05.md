# P05 audit — news intelligence

## Result

Implemented and tested. Live Finnhub entitlement and historical coverage remain pending until `FINNHUB_API_KEY` is supplied.

## Evidence

- Raw headline, summary, source, URL, timestamps, IDs, related symbols, and content hashes are preserved.
- Taxonomy uses deterministic keyword rules and supports multiple categories.
- Duplicate headlines are collapsed by normalized-content hash.
- Sentiment is a transparent lexical feature and is not a direct trading signal.
- Missing credentials and malformed provider responses fail closed.

## Tests

`pytest -q` — 18 passed.

## Frozen-decision audit

Finnhub remains the primary news provider, conventional NLP is used, no LLM/generative AI is used, and no trading execution was added.

## Risks / next gate

Finnhub's symbol coverage for spot silver and plan-specific historical limits must be verified operationally. P06 should add the Chronos adapter and benchmark harness, with a safe fallback that never labels a placeholder forecast as a real model output.


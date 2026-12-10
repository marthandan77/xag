# P07 audit — forecast generation

## Result

Implemented and tested. Standard M15 horizons resolve to 4, 16, and 32 bars; remaining-day uses an explicit caller-provided count.

## Evidence

- Forecast reference price and creation timestamp are preserved.
- Upward/downward excursions are calculated only from available aggregate high/low distributions.
- Aggregate high/low outputs remain unavailable when the model adapter cannot provide them; no max/min of median paths is mislabeled as a distribution.
- Invalid remaining-day bar counts fail closed.

## Tests

`pytest -q` — 23 passed.

## Frozen-decision audit

Chronos-3 remains primary, XAGUSD/M15 horizons are preserved, uncertainty remains explicit, and no trading execution or generative AI was added.

## Risks / next gate

The installed Chronos-3 API must expose and be wired to supported aggregate maximum/minimum forecasting semantics before daily high/low forecasts become operational. P08 should implement immutable journal persistence and complete provenance records.


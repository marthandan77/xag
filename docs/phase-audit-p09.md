# P09 audit — outcome reconciliation

## Result

Implemented and tested. Forecast maturity is horizon-based; incomplete or invalid observations remain explicitly distinguishable from matured outcomes.

## Evidence

- M15 horizon duration is calculated from configured bar counts.
- Matured outcomes calculate actual high, low, close, and both excursions.
- Pending, pending-data, and invalid-data statuses do not become matured samples.
- Outcome revisions append new records with incrementing revision numbers and preserve prior values.

## Tests

`pytest -q` — 30 passed.

## Frozen-decision audit

Forecasts remain immutable, only mature outcomes are eligible for later learning, UTC timestamps are retained, and no trading execution was added.

## Risks / next gate

Production reconciliation must select eligible bars using the same market-day boundary and provider-quality rules as ingestion. P10 should implement signed/absolute errors, MAE/RMSE, bias, pinball loss, coverage, and pending-aware evaluation.


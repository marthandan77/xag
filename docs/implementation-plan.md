# Implementation plan

## P00 — Repository foundation (current)

- Inspect the empty GitHub repository and local tooling.
- Establish the constitution, boundaries, coding/test conventions, risk register, and phase plan.
- Confirm no secrets or existing implementation are being overwritten.

## P01 — Configuration and data contracts

Create validated typed contracts for settings, provider data, features, forecasts, outcomes, model versions, and quality statuses. Add schema/version tests before integrations.

## P02–P05 — Data, storage, features, and news

Verify the exact provider symbols and API capabilities before ingestion. Implement quality checks, DuckDB/Parquet persistence, no-lookahead features/regimes, and conventional news processing.

## P06–P10 — Forecasts, journal, outcomes, evaluation

Benchmark Chronos-3 Mini and Small on CPU, implement the adapter, preserve quantiles and provenance, reconcile mature outcomes, and produce walk-forward metrics.

## P11–P13 — Learning and governance

Add matured-outcome-gated LightGBM residuals, River updates, chronological validation, drift checks, promotion gates, rollback, and audit trails. Chronos-3 weights remain frozen.

## P14–P16 — Automation, dashboard, release

Add manually initiated GitHub Actions workflows, persistent artifact handling, static Pages dashboard, integrity checks, security review, regression tests, and release evidence.

## Phase gate

No phase is marked complete without files changed, tests run with exact results, known limitations, and confirmation that frozen decisions remain intact.


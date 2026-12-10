# Architecture and project constitution

## Mission

Maintain an immutable, evidence-based XAGUSD M15 forecasting journal: preserve each forecast and its provenance, reconcile it with eligible future observations, evaluate uncertainty and error, and allow only validated downstream learning to improve the system.

## Boundaries

The system is a research and market-intelligence platform. It never places or manages trades. Chronos-3 remains the frozen pretrained foundation; LightGBM and River may adapt downstream residuals and relationships only after outcomes mature.

## Planned layers

1. Ingestion and provider validation.
2. Quality validation and UTC-normalized contracts.
3. DuckDB/Parquet persistence with immutable snapshots.
4. Feature and deterministic regime engines.
5. Conventional news processing.
6. Chronos-3 CPU inference.
7. Forecast journaling and outcome reconciliation.
8. Evaluation, learning, and champion/challenger governance.
9. GitHub Actions orchestration and static dashboard publication.

Each layer must expose typed interfaces, avoid look-ahead leakage, and be independently testable. Configuration, schemas, model versions, feature versions, and data snapshots are part of provenance.

## Operational constraints

- All internal timestamps are UTC and source timestamps are retained.
- Missing market observations are never fabricated or silently forward-filled across closures.
- Incomplete outcomes remain pending and cannot enter training.
- Time-series validation is chronological, with suitable purging/embargo.
- API keys are environment variables/GitHub Secrets only.
- Workflows are idempotent, recoverable, and protected against concurrent writes.

## Current phase boundary

P00 establishes documentation, conventions, repository hygiene, and the implementation plan. It deliberately does not implement P01 contracts, integrations, models, workflows, or frontend code.


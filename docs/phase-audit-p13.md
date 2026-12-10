# P13 audit — model governance

## Result

Implemented and tested. Registered artifacts carry validation sample counts, metrics, versions, hashes, and creation timestamps. Promotion and rollback decisions are persisted.

## Evidence

- Candidates cannot be promoted without a validation improvement gate against the current champion.
- Artifact hashes are deterministic and persisted.
- Rejected and promoted decisions are retained in the registry audit trail.
- Rollback restores a prior registered champion.

## Tests

`pytest -q` — 40 passed.

## Frozen-decision audit

Chronos-3 remains separately governed and frozen; downstream challengers cannot replace baseline results invisibly. No trading execution was added.

## Risks / next gate

Production governance should add drift thresholds, atomic registry writes, signed artifacts, and automatic rollback triggers. P14 should add GitHub Actions orchestration, concurrency protection, secret wiring, and persistent artifacts.


# Development conventions

- Python package code will live under `src/xagusd_intelligence/`; scripts are thin orchestration entry points.
- Use Python type hints, small modules, explicit exceptions, structured logging, and deterministic pure functions where possible.
- Use UTC-aware datetimes only. Never use naive timestamps for persisted data.
- Every persisted forecast is append-only. Corrections are represented by revisions, never destructive updates.
- New behavior requires deterministic synthetic-data tests. Network tests must be isolated and opt-in.
- Secrets must be read from environment variables and must never appear in logs, fixtures, frontend assets, or committed files.
- Dependency versions must be pinned or bounded deliberately and reviewed for CPU compatibility.
- A phase is complete only when its tests and documented evidence pass.

## Local checks

```powershell
python --version
pytest
```

The local environment currently has Python 3.12.10 and pytest 8.4.2. Dependency installation is intentionally deferred to P01/P02 after contracts and provider requirements are specified.


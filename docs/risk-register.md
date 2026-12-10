# P00 risk register

| Risk | Impact | Mitigation / gate |
|---|---|---|
| Exact XAGUSD M15 availability differs by provider or plan | High | Verify symbol, history, timestamps, limits, and subscription before P02; never silently substitute. |
| Chronos-3 package/API or CPU footprint is unsuitable | High | Benchmark Mini and Small in P06; record runtime, memory, and quality before selection. |
| GitHub Actions storage is ephemeral | High | Design explicit artifact/state persistence and recovery before P14. |
| Time-series leakage or immature outcomes enter learning | High | Typed maturity/status gates, chronological validation, purging/embargo, and tests. |
| Provider revisions or inconsistent price bases | High | Preserve source metadata, quality statuses, revisions, and explicit reconciliation. |
| API secrets leak into logs or Pages artifacts | High | GitHub Secrets, redaction, secret-handling tests, and frontend review. |
| Scope expands into trading automation | Critical | Enforce the non-execution boundary in architecture, workflows, and code review. |


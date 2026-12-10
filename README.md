# XAGUSD Chronos Intelligence

CPU-only, research-oriented XAGUSD (silver/USD) market forecasting and intelligence platform.

This repository follows the project constitution in [`docs/architecture.md`](docs/architecture.md). It is strictly non-executing: it does not place orders, manage accounts, or provide automated investment decisions.

## Status

Implementation phases P00–P16 are complete as a release-candidate foundation. External provider entitlements, API credentials, Chronos-3 weights, live GitHub Actions runs, and browser deployment still require operational validation. API credentials must be supplied through GitHub Actions secrets.

## Frozen decisions

- Instrument: XAGUSD; primary resolution: M15; timestamps: UTC.
- Primary model: Chronos-3 with frozen pretrained weights, CPU-only.
- Storage: DuckDB and Parquet.
- Providers: TickerLayer primary market data, Finnhub news.
- Interactive frontend: Streamlit (`streamlit_app.py`); GitHub Pages remains a static fallback.
- Learning: LightGBM residual correction and River online learning, gated by matured outcomes.
- Hosting: GitHub Actions workflows and a static GitHub Pages dashboard.
- No LLMs, generative AI, broker execution, or API credentials in source control.

## Development

See [`docs/development.md`](docs/development.md), [`docs/implementation-plan.md`](docs/implementation-plan.md), [`docs/operations.md`](docs/operations.md), and [`docs/release-report.md`](docs/release-report.md). The project is research-only and does not place trades.


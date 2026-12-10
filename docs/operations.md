# Operations runbook

## GitHub Secrets

Add `TWELVEDATA_API_KEY` and `FINNHUB_API_KEY` under repository Actions secrets. `ALPACA_API_KEY` and `ALPACA_SECRET_KEY` are optional and unused until a supplementary instrument is separately validated.

In **Settings → Pages**, set **Source** to **GitHub Actions** once. GitHub does not allow the default Actions token to create/enable the Pages site automatically.

Never put secret values in YAML, `.env` files, committed data, dashboard JSON, logs, or frontend JavaScript.

## First validation run

1. Run **Integrity check** manually.
2. Run **XAGUSD intelligence pipeline** manually and inspect provider entitlement, exact-symbol validation, and generated Parquet/dashboard artifacts.
3. Confirm exact `XAG/USD` and UTC timestamps.
4. Inspect uploaded artifacts before enabling schedules.
5. Reconcile outcomes only after forecast horizons mature.
6. Enable learning only after enough matured samples and walk-forward validation.
7. Deploy Pages after reviewing generated static JSON.

The project has no broker integration or order-management code. Successful workflows create research artifacts only. Use the authenticated Actions page linked by the dashboard; never add a personal access token to frontend code.

Live providers, Chronos-3 weights, Actions execution, and Pages deployment remain operational validation steps requiring external credentials and runner access.


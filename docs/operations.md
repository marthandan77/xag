# Operations runbook

## GitHub Secrets

Add `TICKERLAYER_API_KEY` and `FINNHUB_API_KEY` under repository Actions secrets. TickerLayer is the only market-data provider used by the pipeline.

In **Settings → Pages**, set **Source** to **GitHub Actions** once. GitHub does not allow the default Actions token to create/enable the Pages site automatically.

Never put secret values in YAML, `.env` files, committed data, dashboard JSON, logs, or frontend JavaScript.

## First validation run

1. Run **Integrity check** manually.
2. Run **XAGUSD intelligence pipeline** manually and inspect exact TickerLayer XAGUSD validation, Chronos-3 Mini CPU inference, and generated Parquet/dashboard artifacts.

The forecast context policy requests up to 180 days of TickerLayer 15-minute history, then uses the latest contiguous market session. It requires 32 valid M15 bars for the 4-bar/1-hour forecast and never fills closures with synthetic prices.
3. Confirm exact `XAG/USD` and UTC timestamps.
4. Inspect uploaded artifacts before enabling schedules.
5. Reconcile outcomes only after forecast horizons mature.
6. Enable learning only after enough matured samples and walk-forward validation.
7. Deploy Pages after reviewing generated static JSON.

The project has no broker integration or order-management code. The interactive Streamlit app retrieves data server-side and runs an on-demand scan using Streamlit secrets. GitHub Actions continues scheduled forecast publication to the static Pages fallback. Neither frontend contains a GitHub token or broker credentials.

Live providers, Chronos-3 weights, Actions execution, and Pages deployment remain operational validation steps requiring external credentials and runner access.


# Streamlit deployment

1. Open Streamlit Community Cloud and choose `marthandan77/xag` on the `main` branch.
2. Set the entrypoint to `streamlit_app.py`.
3. In the app settings, add this secret:

```toml
TICKERLAYER_API_KEY = "your_tickerlayer_key"
```

4. Deploy. The app fetches XAGUSD M15 data server-side and generates the 1h, 4h, 8h, and daily forecasts when `Scan XAGUSD` is pressed.

Finnhub is not required for the forecast screen. Add `FINNHUB_API_KEY` later when news cards are connected.

"""Fetch and persist a validated TickerLayer XAGUSD M15 snapshot."""
import json
from pathlib import Path
import pandas as pd

from xagusd_intelligence.ingestion.tickerlayer import TickerLayerClient
from xagusd_intelligence.storage.parquet import write_market_bars

MIN_CONTEXT_BARS = 32
FORECAST_BARS = 4


def run_chronos(bars):
    try:
        from chronos import Chronos3Pipeline
    except ImportError as exc:
        raise RuntimeError("Chronos-3 is unavailable; install the chronos optional dependency") from exc
    frame = pd.DataFrame({"id": ["XAGUSD"] * len(bars), "timestamp": [bar.timestamp_utc for bar in bars], "target": [bar.close for bar in bars]})
    # Chronos expects a native pandas datetime64 column, not timezone-aware
    # Python datetime objects with object dtype.
    frame["timestamp"] = pd.to_datetime(frame["timestamp"], utc=True).dt.tz_localize(None)
    frame["target"] = pd.to_numeric(frame["target"], errors="raise").astype("float64")
    # Chronos requires a regular series. Keep only the latest contiguous M15
    # run; market closures remain missing and are never forward-filled.
    frame = frame.sort_values("timestamp").reset_index(drop=True)
    gaps = frame["timestamp"].diff().eq(pd.Timedelta(minutes=15))
    starts = frame.index[~gaps].tolist()
    frame = frame.iloc[starts[-1]:].reset_index(drop=True)
    if len(frame) < MIN_CONTEXT_BARS:
        raise RuntimeError(f"DATA_INSUFFICIENT_CONTEXT: latest contiguous M15 session has {len(frame)} bars; minimum is {MIN_CONTEXT_BARS}")
    frame = frame.sort_values("timestamp")
    try:
        pipeline = Chronos3Pipeline.from_pretrained("amazon/chronos-3-mini", device_map="cpu")
        prediction = pipeline.predict_df(frame, prediction_length=FORECAST_BARS, quantile_levels=[0.1, 0.5, 0.9], id_column="id", timestamp_column="timestamp", target="target")
    except Exception as exc:
        raise RuntimeError(f"Chronos-3 CPU inference failed: {exc}") from exc
    quantiles = {}
    for level in ("0.1", "0.5", "0.9"):
        if level in prediction.columns:
            quantiles[f"P{int(float(level) * 100):02d}"] = [float(value) for value in prediction[level].tail(4)]
    if set(quantiles) != {"P10", "P50", "P90"}:
        raise RuntimeError(f"Chronos-3 returned unexpected quantile columns: {list(prediction.columns)}")
    return quantiles


def main() -> None:
    bars = TickerLayerClient().fetch_bars(limit=5000, lookback_days=180)
    if not bars:
        raise SystemExit("TickerLayer returned no XAGUSD M15 bars")
    write_market_bars("data/raw/xagusd_m15_latest.parquet", bars)
    latest = bars[0]
    quantiles = run_chronos(bars)
    dashboard = {
        "summary": {"latest_price": latest.close, "latest_timestamp": latest.timestamp_utc.isoformat(), "regime": "UNKNOWN", "quality": "VALID", "forecast_timestamp": None},
        "forecast": {"status": "GENERATED", "model": "Chronos-3 Mini CPU", "reference_price": latest.close, "horizon": "1h", "quantiles": quantiles},
        "journal": [], "performance": [], "learning": [],
    }
    output = Path("frontend/data/dashboard.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(dashboard, indent=2) + "\n", encoding="utf-8")
    print(f"Fetched {len(bars)} validated TickerLayer XAGUSD M15 bars; latest close={latest.close}")


if __name__ == "__main__":
    main()


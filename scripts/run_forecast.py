"""Fetch XAGUSD data and generate multi-horizon Chronos forecasts."""
import json
from pathlib import Path
from datetime import datetime, timezone
import pandas as pd

from xagusd_intelligence.ingestion.tickerlayer import TickerLayerClient
from xagusd_intelligence.storage.parquet import write_market_bars

MIN_CONTEXT_BARS = 32
HORIZONS = {"15m": 1, "30m": 2, "1h": 4, "4h": 16, "8h": 32, "24h": 96}


def _context(bars):
    frame = pd.DataFrame({"id": ["XAGUSD"] * len(bars), "timestamp": [bar.timestamp_utc for bar in bars], "target": [bar.close for bar in bars]})
    frame["timestamp"] = pd.to_datetime(frame["timestamp"], utc=True).dt.tz_localize(None)
    frame["target"] = pd.to_numeric(frame["target"], errors="raise").astype("float64")
    frame = frame.sort_values("timestamp").reset_index(drop=True)
    gaps = frame["timestamp"].diff().eq(pd.Timedelta(minutes=15))
    starts = frame.index[~gaps].tolist()
    frame = frame.iloc[starts[-1]:].reset_index(drop=True)
    if len(frame) < MIN_CONTEXT_BARS:
        raise RuntimeError(f"DATA_INSUFFICIENT_CONTEXT: latest contiguous M15 session has {len(frame)} bars; minimum is {MIN_CONTEXT_BARS}")
    return frame


def _quantiles(prediction):
    result = {}
    for level in ("0.1", "0.5", "0.9"):
        column = level if level in prediction.columns else float(level) if float(level) in prediction.columns else None
        if column is not None:
            result[f"P{int(float(level) * 100):02d}"] = [float(value) for value in prediction[column].tail(1)]
    if set(result) != {"P10", "P50", "P90"}:
        raise RuntimeError(f"Chronos-3 returned unexpected quantile columns: {list(prediction.columns)}")
    return result


def _aggregate(prediction, label):
    candidates = [column for column in prediction.columns if column not in {"id", "timestamp"}]
    if not candidates:
        raise RuntimeError(f"Chronos-3 returned no {label} aggregation column")
    return {"P90" if label == "high" else "P10": [float(prediction[candidates[0]].iloc[-1])]}


def _native_quantiles(pipeline, values, prediction_length):
    """Use Chronos' numeric API and avoid DataFrame target-column coercion."""
    import torch

    quantiles, _mean = pipeline.predict_quantiles(
        inputs=[torch.tensor(values, dtype=torch.float32)],
        prediction_length=prediction_length,
        quantile_levels=[0.1, 0.5, 0.9],
        limit_prediction_length=False,
    )
    import numpy as np

    if isinstance(quantiles, (list, tuple)):
        quantiles = quantiles[0]
    if hasattr(quantiles, "detach"):
        quantiles = quantiles.detach().cpu().numpy()
    values = np.asarray(quantiles).squeeze()
    if values.ndim == 1 and values.size == 3:
        values = values.reshape(1, 3)
    elif values.ndim == 2 and values.shape[1] != 3 and values.shape[0] == 3:
        values = values.T
    if values.ndim != 2 or values.shape[1] != 3:
        raise RuntimeError(f"Chronos returned unsupported quantile shape: {values.shape}")
    return {"P10": values[:, 0].astype(float).tolist(), "P50": values[:, 1].astype(float).tolist(), "P90": values[:, 2].astype(float).tolist()}


def run_chronos(bars):
    try:
        from chronos import Chronos3Pipeline
    except ImportError as exc:
        raise RuntimeError("Chronos-3 is unavailable; install the chronos optional dependency") from exc
    frame = _context(bars)
    try:
        pipeline = Chronos3Pipeline.from_pretrained("amazon/chronos-3-mini", device_map="cpu")
        values = frame["target"].to_numpy(dtype="float32")
        forecasts = {name: {"bars": length, "quantiles": _native_quantiles(pipeline, values, length)} for name, length in HORIZONS.items()}
        daily = forecasts["24h"]["quantiles"]
        forecasts["24h"]["daily_high"] = {"P90": [max(daily["P90"])]}
        forecasts["24h"]["daily_low"] = {"P10": [min(daily["P10"])]}
        return forecasts
    except Exception as exc:
        raise RuntimeError(f"Chronos-3 CPU inference failed: {exc}") from exc


def main() -> None:
    bars = TickerLayerClient().fetch_bars(limit=5000, lookback_days=179)
    if not bars:
        raise SystemExit("TickerLayer returned no XAGUSD M15 bars")
    write_market_bars("data/raw/xagusd_m15_latest.parquet", bars)
    latest = bars[0]
    horizons = run_chronos(bars)
    generated_at = datetime.now(timezone.utc).isoformat()
    dashboard = {"schema_version": 2, "summary": {"latest_price": latest.close, "latest_timestamp": latest.timestamp_utc.isoformat(), "regime": "UNKNOWN", "quality": "VALID", "forecast_timestamp": generated_at}, "forecast": {"status": "GENERATED", "model": "Chronos-3 Mini CPU", "reference_price": latest.close, "horizon": "1h", "quantiles": horizons["1h"]["quantiles"]}, "horizons": horizons, "journal": [], "performance": [], "learning": []}
    output = Path("frontend/data/dashboard.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(dashboard, indent=2) + "\n", encoding="utf-8")
    print(f"Generated Chronos forecasts for {', '.join(HORIZONS)}")


if __name__ == "__main__":
    main()

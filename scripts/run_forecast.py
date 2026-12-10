"""Fetch and persist a validated TickerLayer XAGUSD M15 snapshot."""
import json
from pathlib import Path

from xagusd_intelligence.ingestion.tickerlayer import TickerLayerClient
from xagusd_intelligence.storage.parquet import write_market_bars


def main() -> None:
    bars = TickerLayerClient().fetch_bars(limit=500)
    if not bars:
        raise SystemExit("TickerLayer returned no XAGUSD M15 bars")
    write_market_bars("data/raw/xagusd_m15_latest.parquet", bars)
    latest = bars[0]
    dashboard = {
        "summary": {"latest_price": latest.close, "latest_timestamp": latest.timestamp_utc.isoformat(), "regime": "UNKNOWN", "quality": "VALID", "forecast_timestamp": None},
        "forecast": {"status": "PENDING_MODEL", "model": "Chronos-3", "reference_price": latest.close},
        "journal": [], "performance": [], "learning": [],
    }
    output = Path("frontend/data/dashboard.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(dashboard, indent=2) + "\n", encoding="utf-8")
    print(f"Fetched {len(bars)} validated TickerLayer XAGUSD M15 bars; latest close={latest.close}")


if __name__ == "__main__":
    main()


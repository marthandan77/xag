"""Fetch and persist a validated Twelve Data XAG/USD M15 snapshot."""
import json
from pathlib import Path

from xagusd_intelligence.ingestion.twelve_data import TwelveDataClient
from xagusd_intelligence.storage.parquet import write_market_bars


def main() -> None:
    bars = TwelveDataClient().fetch_bars(outputsize=500)
    if not bars:
        raise SystemExit("Twelve Data returned no XAG/USD M15 bars")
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
    print(f"Fetched {len(bars)} validated Twelve Data XAG/USD M15 bars; latest close={latest.close}")


if __name__ == "__main__":
    main()


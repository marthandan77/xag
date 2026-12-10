"""Interactive XAGUSD Chronos dashboard for Streamlit deployment."""
from __future__ import annotations

import os
from pathlib import Path
from datetime import datetime, timezone

import streamlit as st

from scripts.run_forecast import HORIZONS, run_chronos
from xagusd_intelligence.ingestion.tickerlayer import TickerLayerClient, TickerLayerError


st.set_page_config(page_title="XAGUSD Chronos Intelligence", page_icon="📈", layout="wide")
st.title("XAGUSD Chronos Intelligence")
st.caption("Silver price outlook · updated on demand · research only")

with st.expander("How to read these forecasts", expanded=True):
    st.write("The model produces a range of possible prices, not a guaranteed target.")
    st.markdown("**Lower (P10):** a cautious downside scenario. **Central (P50):** the middle estimate. **Upper (P90):** a stronger upside scenario.")
    st.caption("The range is uncertainty: a wider gap between Lower and Upper means the model has less confidence. These figures are not trading signals or investment advice.")


def secret(name: str) -> str | None:
    try:
        value = st.secrets.get(name)
    except Exception:
        value = None
    return value or os.getenv(name)


def scan() -> dict:
    api_key = secret("TICKERLAYER_API_KEY")
    if not api_key:
        raise RuntimeError("TICKERLAYER_API_KEY is not configured in Streamlit secrets or environment variables.")
    client = TickerLayerClient(api_key=api_key)
    snapshot = client.fetch_snapshot()
    bars = client.fetch_bars(limit=5000, lookback_days=179)
    if not bars:
        raise RuntimeError("TickerLayer returned no XAGUSD bars.")
    with st.status("Running Chronos-3 CPU inference…", expanded=True) as status:
        st.write(f"Loaded {len(bars):,} M15 bars through {bars[0].timestamp_utc.isoformat()}.")
        horizons = run_chronos(bars)
        status.update(label="Forecast complete", state="complete")
    return {"bars": bars, "snapshot": snapshot, "horizons": horizons, "generated_at": datetime.now(timezone.utc)}


def last_value(value: object) -> float:
    """Normalize Chronos scalar/list/array output for Streamlit rendering."""
    if hasattr(value, "tolist"):
        value = value.tolist()
    while isinstance(value, (list, tuple)):
        value = value[-1]
    return float(value)


if "scan_result" not in st.session_state:
    st.info("Press Scan to retrieve current market data and generate all forecast ranges.")

if st.button("Scan XAGUSD", type="primary", use_container_width=True):
    try:
        with st.spinner("Fetching market data…"):
            st.session_state.scan_result = scan()
    except (TickerLayerError, RuntimeError, ValueError) as exc:
        st.error(str(exc))

result = st.session_state.get("scan_result")
if result:
    bars = result["bars"]
    snapshot = result["snapshot"]
    horizons = result["horizons"]
    reference = bars[0].close
    live_price = float(snapshot.get("last_price") or reference)
    change = snapshot.get("change_percent")
    st.success(f"Scan complete · latest XAGUSD price: {live_price:.4f} · {result['generated_at'].strftime('%Y-%m-%d %H:%M UTC')}")
    market = st.columns(5)
    market[0].metric("Latest price", f"{live_price:.4f}", None if change is None else f"{float(change):+.2f}%")
    market[1].metric("Bid", f"{float(snapshot['bid']):.4f}" if snapshot.get("bid") is not None else "—")
    market[2].metric("Ask", f"{float(snapshot['ask']):.4f}" if snapshot.get("ask") is not None else "—")
    market[3].metric("Previous close", f"{float(snapshot['prev_close']):.4f}" if snapshot.get("prev_close") is not None else "—")
    spread = float(snapshot["ask"]) - float(snapshot["bid"]) if snapshot.get("bid") is not None and snapshot.get("ask") is not None else None
    market[4].metric("Indicative spread", f"{spread:.4f}" if spread is not None else "—")
    st.caption("TickerLayer commodity prices are consolidated indicative reference prices, not an official exchange feed.")
    columns = st.columns(4)
    for column, (name, length) in zip(columns, HORIZONS.items()):
        forecast = horizons[name]
        q = forecast["quantiles"]
        with column:
            st.subheader({"1h": "Next 1 hour", "4h": "Next 4 hours", "8h": "Next 8 hours", "daily": "Next day"}[name])
            p10, p50, p90 = (last_value(q[level]) for level in ("P10", "P50", "P90"))
            st.metric("Central estimate", f"{p50:.4f}", f"{p50 - reference:+.4f}")
            st.write(f"Lower scenario: **{p10:.4f}**")
            st.write(f"Upper scenario: **{p90:.4f}**")
            st.caption(f"Model range: {p90 - p10:.4f} price points")
            if name == "daily":
                st.write(f"High P90: **{last_value(forecast['daily_high']['P90']):.4f}**")
                st.write(f"Low P10: **{last_value(forecast['daily_low']['P10']):.4f}**")

    import pandas as pd

    rows = []
    for name, forecast in horizons.items():
        q = forecast["quantiles"]
        rows.append({"Horizon": {"1h": "1 hour", "4h": "4 hours", "8h": "8 hours", "daily": "Daily"}[name], "Lower (P10)": last_value(q["P10"]), "Central (P50)": last_value(q["P50"]), "Upper (P90)": last_value(q["P90"]), "Range width": last_value(q["P90"]) - last_value(q["P10"])})
    st.subheader("Forecast summary")
    st.dataframe(pd.DataFrame(rows).set_index("Horizon").style.format("{:.4f}"), use_container_width=True)

    st.subheader("Chronos and learning status")
    status = st.columns(4)
    status[0].metric("Chronos foundation", "Ready", "CPU · frozen weights")
    status[1].metric("Forecast status", "Generated", "4 horizons")
    model_files = list(Path("data/models").glob("*") if Path("data/models").exists() else [])
    status[2].metric("Downstream learning", "Governed", "mature outcomes only")
    status[3].metric("Model artifacts", "Available" if model_files else "Not published", f"{len(model_files)} files")
    st.info("Chronos-3 is the frozen baseline. LightGBM/River learning is allowed to update only after forecast outcomes mature and pass validation; it does not silently replace the baseline.")

st.divider()
st.caption("Forecasts are research outputs, not investment advice. No trading or broker connection is included.")

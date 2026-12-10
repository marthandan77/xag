"""Interactive XAGUSD Chronos dashboard for Streamlit deployment."""
from __future__ import annotations

import os
from datetime import datetime, timezone

import streamlit as st

from scripts.run_forecast import HORIZONS, run_chronos
from xagusd_intelligence.ingestion.tickerlayer import TickerLayerClient, TickerLayerError


st.set_page_config(page_title="XAGUSD Chronos Intelligence", page_icon="📈", layout="wide")
st.title("XAGUSD Chronos Intelligence")
st.caption("Interactive CPU forecast · TickerLayer XAGUSD M15 data · research only")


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
    bars = TickerLayerClient(api_key=api_key).fetch_bars(limit=5000, lookback_days=179)
    if not bars:
        raise RuntimeError("TickerLayer returned no XAGUSD bars.")
    with st.status("Running Chronos-3 CPU inference…", expanded=True) as status:
        st.write(f"Loaded {len(bars):,} M15 bars through {bars[0].timestamp_utc.isoformat()}.")
        horizons = run_chronos(bars)
        status.update(label="Forecast complete", state="complete")
    return {"bars": bars, "horizons": horizons, "generated_at": datetime.now(timezone.utc)}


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
    horizons = result["horizons"]
    reference = bars[0].close
    st.success(f"Published locally at {result['generated_at'].isoformat()} · reference {reference:.4f}")
    columns = st.columns(4)
    for column, (name, length) in zip(columns, HORIZONS.items()):
        forecast = horizons[name]
        q = forecast["quantiles"]
        with column:
            st.subheader(name.upper())
            p10, p50, p90 = (last_value(q[level]) for level in ("P10", "P50", "P90"))
            st.metric("P50", f"{p50:.4f}", f"{p50 - reference:+.4f}")
            st.write(f"P10: **{p10:.4f}**")
            st.write(f"P90: **{p90:.4f}**")
            if name == "daily":
                st.write(f"High P90: **{last_value(forecast['daily_high']['P90']):.4f}**")
                st.write(f"Low P10: **{last_value(forecast['daily_low']['P10']):.4f}**")

    chart = {"Reference": [reference], **{name: [last_value(forecast["quantiles"]["P50"])] for name, forecast in horizons.items()}}
    st.subheader("Forecast median comparison")
    st.line_chart(chart, height=280)

st.divider()
st.caption("Forecasts are research outputs, not investment advice. No trading or broker connection is included.")

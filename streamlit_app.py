"""Interactive XAGUSD Chronos dashboard for Streamlit deployment."""
from __future__ import annotations

import os
from pathlib import Path
from datetime import datetime, timezone

import streamlit as st

from scripts.run_forecast import HORIZONS, run_chronos
from xagusd_intelligence.ingestion.tickerlayer import TickerLayerClient, TickerLayerError
from xagusd_intelligence.news.finnhub import FinnhubClient, NewsProviderError
from xagusd_intelligence.news.processing import classify, sentiment_score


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
    news = []
    news_error = None
    news_key = secret("FINNHUB_API_KEY")
    if news_key:
        try:
            news = FinnhubClient(api_key=news_key).fetch(category="forex")[:10]
        except NewsProviderError as exc:
            news_error = str(exc)
    else:
        news_error = "FINNHUB_API_KEY is not configured in Streamlit secrets."
    return {"bars": bars, "snapshot": snapshot, "horizons": horizons, "news": news, "news_error": news_error, "generated_at": datetime.now(timezone.utc)}


def last_value(value: object) -> float:
    """Normalize Chronos scalar/list/array output for Streamlit rendering."""
    if hasattr(value, "tolist"):
        value = value.tolist()
    while isinstance(value, (list, tuple)):
        value = value[-1]
    return float(value)


def indicators(bars: list) -> dict[str, float | str]:
    closes = [float(bar.close) for bar in reversed(bars)]
    highs = [float(bar.high) for bar in reversed(bars)]
    lows = [float(bar.low) for bar in reversed(bars)]

    def ema(period: int) -> float:
        value = closes[0]
        multiplier = 2 / (period + 1)
        for close in closes[1:]:
            value = (close - value) * multiplier + value
        return value

    gains, losses = [], []
    for previous, current in zip(closes[-15:-1], closes[-14:]):
        change = current - previous
        gains.append(max(change, 0.0))
        losses.append(max(-change, 0.0))
    average_gain, average_loss = sum(gains) / 14, sum(losses) / 14
    rsi = 100.0 if average_loss == 0 else 100 - (100 / (1 + average_gain / average_loss))
    true_ranges = [max(high - low, abs(high - previous), abs(low - previous)) for high, low, previous in zip(highs[-14:], lows[-14:], closes[-15:-1])]
    atr = sum(true_ranges) / len(true_ranges)
    return {"ema21": ema(21), "ema50": ema(50), "rsi": rsi, "atr": atr, "support": min(lows[-32:]), "resistance": max(highs[-32:])}


def decision(indicator: dict, forecast: dict, price: float) -> dict:
    p50 = last_value(forecast["quantiles"]["P50"])
    scores = {
        "EMA trend": indicator["ema21"] > indicator["ema50"],
        "RSI momentum": indicator["rsi"] > 55,
        "Chronos forecast": p50 > price,
        "Price structure": price > indicator["support"],
    }
    bullish = sum(scores.values())
    bearish = sum(not value for value in scores.values())
    if bullish >= 3 and bullish > bearish:
        bias, score = "BULLISH", bullish
    elif bearish >= 3 and bearish > bullish:
        bias, score = "BEARISH", bearish
    else:
        bias, score = "NEUTRAL", max(bullish, bearish)
    return {"bias": bias, "score": score, "signals": scores, "p50": p50}


if "scan_result" not in st.session_state:
    st.info("Press Scan to retrieve current market data and generate all forecast ranges.")

if st.button("Scan XAGUSD", type="primary", use_container_width=True):
    try:
        with st.spinner("Fetching market data…"):
            st.session_state.scan_result = scan()
    except (TickerLayerError, RuntimeError, ValueError, IndexError) as exc:
        st.error(str(exc))

result = st.session_state.get("scan_result")
if result:
    bars = result["bars"]
    snapshot = result["snapshot"]
    horizons = result["horizons"]
    news = result.get("news", [])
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
    stats = indicators(bars)
    view = decision(stats, horizons["4h"], live_price)
    title = {"BULLISH": "BULLISH — confirmation required", "BEARISH": "BEARISH — confirmation required", "NEUTRAL": "NEUTRAL — wait for confirmation"}[view["bias"]]
    st.header(title)
    st.caption(f"Signal score: {view['score']}/4 · This is conditional research guidance, not an automatic order.")
    indicator_columns = st.columns(4)
    indicator_columns[0].metric("EMA trend", "Bullish" if stats["ema21"] > stats["ema50"] else "Bearish", f"21: {stats['ema21']:.4f}")
    indicator_columns[1].metric("RSI momentum", f"{stats['rsi']:.1f}", "Bullish" if stats["rsi"] > 55 else "Bearish" if stats["rsi"] < 45 else "Neutral")
    indicator_columns[2].metric("ATR volatility", f"{stats['atr']:.4f}", "M15 average range")
    indicator_columns[3].metric("4h central forecast", f"{view['p50']:.4f}", f"{view['p50'] - live_price:+.4f}")
    with st.expander("Why this view?", expanded=True):
        for label, bullish in view["signals"].items():
            st.write(f"{'✓' if bullish else '⚠'} {label}: {'supports bullish bias' if bullish else 'does not support bullish bias'}")
        if view["bias"] == "NEUTRAL":
            st.warning("Signals are mixed. The system advises waiting rather than forcing a direction.")

    st.subheader("Conditional research plans")
    plans = st.columns(2)
    with plans[0]:
        st.markdown("### Bullish scenario")
        st.write(f"**Confirmation:** above {stats['resistance']:.4f}")
        st.write(f"**Potential targets:** {last_value(horizons['4h']['quantiles']['P50']):.4f}–{last_value(horizons['24h']['quantiles']['P90']):.4f}")
        st.write(f"**Invalidation:** below {stats['support']:.4f}")
    with plans[1]:
        st.markdown("### Bearish scenario")
        st.write(f"**Confirmation:** below {stats['support']:.4f}")
        st.write(f"**Potential targets:** {last_value(horizons['24h']['quantiles']['P10']):.4f}–{last_value(horizons['4h']['quantiles']['P50']):.4f}")
        st.write(f"**Invalidation:** above {stats['resistance']:.4f}")
    st.caption("These are scenario levels derived from recent structure and Chronos ranges. They are not guaranteed entries, targets, or investment advice.")

    st.subheader("Finnhub market news")
    if result.get("news_error"):
        st.warning(result["news_error"])
    elif news:
        news_score = sum(sentiment_score(item) for item in news) / len(news)
        st.caption(f"Forex headlines: {len(news)} · deterministic headline score: {news_score:+.3f}")
        for item in news[:5]:
            topics = ", ".join(classify(item)[:3])
            st.markdown(f"**{item.headline}**  \n`{item.source}` · {item.published_at_utc.strftime('%Y-%m-%d %H:%M UTC')} · {topics}")
    else:
        st.info("No current Finnhub forex headlines returned.")
    columns = st.columns(len(HORIZONS))
    for column, (name, length) in zip(columns, HORIZONS.items()):
        forecast = horizons[name]
        q = forecast["quantiles"]
        with column:
            st.subheader({"15m": "Next 15 min", "30m": "Next 30 min", "1h": "Next 1 hour", "4h": "Next 4 hours", "8h": "Next 8 hours", "24h": "Next 24 hours"}[name])
            p10, p50, p90 = (last_value(q[level]) for level in ("P10", "P50", "P90"))
            st.write(f"Lower scenario: **{p10:.4f}**")
            st.write(f"Upper scenario: **{p90:.4f}**")
            st.caption(f"Model range: {p90 - p10:.4f} price points")
            if name == "24h":
                st.write(f"High P90: **{last_value(forecast['daily_high']['P90']):.4f}**")
                st.write(f"Low P10: **{last_value(forecast['daily_low']['P10']):.4f}**")

    import pandas as pd

    rows = []
    for name, forecast in horizons.items():
        q = forecast["quantiles"]
        rows.append({"Horizon": {"15m": "15 minutes", "30m": "30 minutes", "1h": "1 hour", "4h": "4 hours", "8h": "8 hours", "24h": "24 hours"}[name], "Lower (P10)": last_value(q["P10"]), "Upper (P90)": last_value(q["P90"]), "Range width": last_value(q["P90"]) - last_value(q["P10"])})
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

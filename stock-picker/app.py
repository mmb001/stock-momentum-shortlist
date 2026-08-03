"""Streamlit dashboard: shortlist Nifty 50 stocks for a Monday-buy / Wednesday-sell trade."""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from data_fetcher import fetch_price_history, get_nifty50_tickers
from momentum import compute_metrics, score_candidates

st.set_page_config(page_title="Momentum Shortlist (Mon Buy / Wed Sell)", layout="wide")

st.title("Momentum Shortlist: Buy Monday, Sell Wednesday")
st.warning(
    "**Not financial advice.** This ranks stocks using ~4 weeks of price history and a "
    "handful of Monday-to-Wednesday samples per stock — a small, noisy sample. Momentum "
    "patterns can reverse without warning. Use this as one input among many, size "
    "positions carefully, and do your own research before trading."
)

with st.sidebar:
    st.header("Settings")
    lookback = st.selectbox("Lookback period", ["1mo", "2mo", "3mo"], index=1)
    min_samples = st.slider("Min Mon→Wed samples required", 1, 8, 2)
    shortlist_size = st.slider("Shortlist size", 1, 10, 4)
    run = st.button("Fetch data & rank", type="primary")

if "ranked" not in st.session_state:
    st.session_state.ranked = None

if run:
    with st.spinner("Fetching Nifty 50 tickers..."):
        tickers = get_nifty50_tickers()

    with st.spinner(f"Downloading {lookback} of price history for {len(tickers)} stocks..."):
        history = fetch_price_history(tickers, period=lookback)

    if not history:
        st.error("Could not fetch price data. Check your internet connection and try again.")
    else:
        metrics = []
        for ticker, df in history.items():
            m = compute_metrics(ticker, df)
            if m:
                metrics.append(m)

        ranked = score_candidates(metrics, min_samples=min_samples)
        st.session_state.ranked = ranked
        st.session_state.history = history

ranked = st.session_state.ranked

if ranked is None:
    st.info("Click **Fetch data & rank** in the sidebar to run the analysis.")
elif ranked.empty:
    st.error(
        "No stocks had enough Monday/Wednesday samples in this lookback window. "
        "Try lowering the sample requirement or using a longer lookback period."
    )
else:
    top = ranked.head(shortlist_size)

    st.subheader(f"Shortlist: Top {len(top)} candidates")
    cols = st.columns(len(top))
    for col, (_, row) in zip(cols, top.iterrows()):
        with col:
            st.metric(
                row["ticker"].replace(".NS", ""),
                f"₹{row['last_close']:.2f}",
                f"{row['mon_wed_avg_return'] * 100:+.2f}% avg Mon→Wed",
            )
            st.caption(
                f"Win rate: {row['mon_wed_win_rate'] * 100:.0f}% "
                f"({row['mon_wed_samples']} weeks) · "
                f"4wk momentum: {row['momentum_20d'] * 100:+.1f}% · "
                f"RSI: {row['rsi_14']:.0f}"
            )

    st.subheader("Full ranking")
    display_df = ranked.copy()
    display_df["ticker"] = display_df["ticker"].str.replace(".NS", "", regex=False)
    for pct_col in ["momentum_20d", "momentum_5d", "volume_trend", "mon_wed_avg_return", "mon_wed_win_rate"]:
        display_df[pct_col] = (display_df[pct_col] * 100).round(2)
    display_df = display_df.rename(columns={
        "ticker": "Ticker", "last_close": "Last Close", "momentum_20d": "4wk Return %",
        "momentum_5d": "1wk Return %", "rsi_14": "RSI(14)", "volume_trend": "Volume Trend %",
        "mon_wed_avg_return": "Avg Mon→Wed %", "mon_wed_win_rate": "Mon→Wed Win Rate %",
        "mon_wed_samples": "Samples", "score": "Score",
    })
    st.dataframe(display_df.round(3), use_container_width=True, hide_index=True)

    st.subheader("Price history — shortlisted stocks")
    history = st.session_state.history
    for _, row in top.iterrows():
        ticker = row["ticker"]
        df = history.get(ticker)
        if df is None:
            continue
        fig = go.Figure(
            data=[go.Candlestick(
                x=df.index, open=df["Open"], high=df["High"],
                low=df["Low"], close=df["Close"], name=ticker,
            )]
        )
        fig.update_layout(
            title=ticker.replace(".NS", ""), height=300,
            margin=dict(l=10, r=10, t=40, b=10), xaxis_rangeslider_visible=False,
        )
        st.plotly_chart(fig, use_container_width=True)

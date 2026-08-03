# Momentum Shortlist (Buy Monday / Sell Wednesday)

A local Streamlit dashboard that scans the Nifty 50, pulls ~4 weeks of daily
price history from Yahoo Finance, and ranks stocks for a Monday-buy /
Wednesday-sell trade based on:

- **Historical Monday→Wednesday return** (avg return and win rate across
  available weeks in the lookback window) — the core signal, since it's the
  literal strategy being traded.
- **4-week and 1-week momentum** — trend confirmation.
- **RSI(14) overbought penalty** — flags stocks that may be due for a
  pullback rather than continuation.

## Setup

```bash
cd stock-picker
pip install -r requirements.txt
streamlit run app.py
```

Then open the local URL Streamlit prints (usually http://localhost:8501),
and click **Fetch data & rank** in the sidebar.

## Important caveats

- **Not financial advice.** This is a screening heuristic, not a validated
  trading system.
- A 4-week lookback gives roughly 3-4 Monday→Wednesday samples per stock.
  That is a very small sample — a stock "winning" 3/4 weeks can easily be
  noise, not a real edge. Increase the lookback (`2mo`/`3mo`) and the
  minimum-samples slider for a sturdier (if less recent) signal.
- No transaction costs, slippage, liquidity, or gap-risk (e.g. weekend news)
  are modeled.
- The Nifty 50 constituent list is fetched live from NSE where possible,
  falling back to a hardcoded list if that request is blocked or rate-limited.
- Data comes from Yahoo Finance (`yfinance`) and may be delayed or contain
  gaps around holidays.

## Files

- `data_fetcher.py` — Nifty 50 ticker list + price history via yfinance.
- `momentum.py` — Monday→Wednesday return calculation and composite scoring.
- `app.py` — Streamlit UI.

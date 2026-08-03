"""Fetches the Nifty 50 constituent list and recent daily price history."""

import io

import pandas as pd
import requests
import yfinance as yf

NIFTY50_CSV_URL = "https://archives.nseindia.com/content/indices/ind_nifty50list.csv"

# Fallback used if the NSE endpoint is unreachable (blocked, rate-limited, etc).
FALLBACK_NIFTY50 = [
    "RELIANCE", "TCS", "HDFCBANK", "ICICIBANK", "INFY", "HINDUNILVR", "ITC",
    "SBIN", "BHARTIARTL", "KOTAKBANK", "LT", "AXISBANK", "BAJFINANCE",
    "ASIANPAINT", "MARUTI", "SUNPHARMA", "TITAN", "ULTRACEMCO", "NESTLEIND",
    "WIPRO", "HCLTECH", "ADANIENT", "ADANIPORTS", "ONGC", "NTPC", "POWERGRID",
    "M&M", "TATAMOTORS", "TATASTEEL", "JSWSTEEL", "COALINDIA", "BAJAJFINSV",
    "TECHM", "HDFCLIFE", "SBILIFE", "GRASIM", "DRREDDY", "CIPLA", "EICHERMOT",
    "BRITANNIA", "DIVISLAB", "APOLLOHOSP", "HEROMOTOCO", "BAJAJ-AUTO",
    "INDUSINDBK", "BPCL", "HINDALCO", "UPL", "LTIM", "TATACONSUM",
]


def get_nifty50_tickers() -> list[str]:
    """Returns Nifty 50 symbols as Yahoo Finance tickers (SYMBOL.NS)."""
    symbols = FALLBACK_NIFTY50
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        resp = requests.get(NIFTY50_CSV_URL, headers=headers, timeout=10)
        resp.raise_for_status()
        df = pd.read_csv(io.StringIO(resp.text))
        fetched = df["Symbol"].dropna().str.strip().tolist()
        if fetched:
            symbols = fetched
    except Exception:
        pass  # keep fallback list

    return [f"{s.replace('&', '%26')}.NS" if "&" in s else f"{s}.NS" for s in symbols]


def fetch_price_history(tickers: list[str], period: str = "2mo") -> dict[str, pd.DataFrame]:
    """Downloads daily OHLCV history per ticker over the given yfinance period.

    Returns a dict of ticker -> DataFrame, skipping tickers with no data.
    """
    data = yf.download(
        tickers,
        period=period,
        interval="1d",
        group_by="ticker",
        auto_adjust=False,
        threads=True,
        progress=False,
    )

    result = {}
    for ticker in tickers:
        try:
            if len(tickers) == 1:
                df = data
            else:
                df = data[ticker]
            df = df.dropna(how="all")
            if not df.empty and "Close" in df.columns and df["Close"].notna().sum() >= 10:
                result[ticker] = df
        except (KeyError, IndexError):
            continue

    return result

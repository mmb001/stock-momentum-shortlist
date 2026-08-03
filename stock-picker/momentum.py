"""Momentum scoring focused on a buy-Monday / sell-Wednesday holding period."""

import numpy as np
import pandas as pd


def rsi(series: pd.Series, period: int = 14) -> pd.Series:
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.rolling(period).mean()
    avg_loss = loss.rolling(period).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))


def monday_to_wednesday_returns(df: pd.DataFrame) -> list[float]:
    """Return per-week (Monday open -> Wednesday close) pct returns found in df."""
    idx = df.index
    iso = idx.isocalendar()
    dow = idx.dayofweek  # Monday=0, Wednesday=2

    mondays = df[dow == 0].copy()
    wednesdays = df[dow == 2].copy()
    mondays["_yw"] = list(zip(iso.year[dow == 0], iso.week[dow == 0]))
    wednesdays["_yw"] = list(zip(iso.year[dow == 2], iso.week[dow == 2]))

    returns = []
    for _, mon_row in mondays.iterrows():
        match = wednesdays[wednesdays["_yw"] == mon_row["_yw"]]
        if not match.empty and pd.notna(mon_row["Open"]):
            wed_close = match.iloc[0]["Close"]
            mon_open = mon_row["Open"]
            if mon_open:
                returns.append((wed_close - mon_open) / mon_open)
    return returns


def compute_metrics(ticker: str, df: pd.DataFrame) -> dict | None:
    if df.empty or "Close" not in df:
        return None

    close = df["Close"].dropna()
    if len(close) < 10:
        return None

    mw_returns = monday_to_wednesday_returns(df)
    n_weeks = len(mw_returns)
    avg_mw_return = float(np.mean(mw_returns)) if mw_returns else np.nan
    mw_win_rate = float(np.mean([r > 0 for r in mw_returns])) if mw_returns else np.nan

    lookback = min(20, len(close) - 1)
    momentum_20d = float(close.iloc[-1] / close.iloc[-1 - lookback] - 1) if lookback > 0 else np.nan

    week5 = min(5, len(close) - 1)
    momentum_5d = float(close.iloc[-1] / close.iloc[-1 - week5] - 1) if week5 > 0 else np.nan

    rsi_series = rsi(close)
    latest_rsi = float(rsi_series.iloc[-1]) if not rsi_series.empty else np.nan

    avg_vol_recent = float(df["Volume"].tail(5).mean()) if "Volume" in df else np.nan
    avg_vol_prior = float(df["Volume"].iloc[:-5].mean()) if "Volume" in df and len(df) > 5 else np.nan
    volume_trend = (
        (avg_vol_recent / avg_vol_prior - 1)
        if avg_vol_prior and not np.isnan(avg_vol_prior)
        else np.nan
    )

    return {
        "ticker": ticker,
        "last_close": float(close.iloc[-1]),
        "momentum_20d": momentum_20d,
        "momentum_5d": momentum_5d,
        "rsi_14": latest_rsi,
        "volume_trend": volume_trend,
        "mon_wed_avg_return": avg_mw_return,
        "mon_wed_win_rate": mw_win_rate,
        "mon_wed_samples": n_weeks,
    }


def score_candidates(metrics: list[dict], min_samples: int = 2) -> pd.DataFrame:
    """Ranks candidates for a Monday-buy / Wednesday-sell trade.

    Composite score weights the historical Monday->Wednesday edge most heavily
    (that's the actual strategy being traded), with overall 4-week momentum as
    a trend-confirmation term and an RSI overbought penalty as a reversal-risk
    check. Stocks with too few Monday/Wednesday samples in the lookback window
    are excluded — there isn't enough evidence to trust the pattern.
    """
    df = pd.DataFrame(metrics).dropna(subset=["momentum_20d"])
    df = df[df["mon_wed_samples"] >= min_samples]
    if df.empty:
        return df

    def norm(s: pd.Series) -> pd.Series:
        rng = s.max() - s.min()
        return (s - s.min()) / rng if rng else pd.Series(0.5, index=s.index)

    mw_return_n = norm(df["mon_wed_avg_return"])
    mw_win_n = norm(df["mon_wed_win_rate"])
    mom_n = norm(df["momentum_20d"])
    overbought_penalty = ((df["rsi_14"] - 70).clip(lower=0) / 30).clip(upper=1)

    df["score"] = (
        0.45 * mw_return_n
        + 0.25 * mw_win_n
        + 0.20 * mom_n
        - 0.10 * overbought_penalty
    )

    return df.sort_values("score", ascending=False).reset_index(drop=True)

from __future__ import annotations
import pandas as pd
import yfinance as yf

_TF_MAP = {"1d": ("2y", "1d"), "1h": ("60d", "1h"), "15m": ("30d", "15m")}


def fetch_ohlcv(symbol: str, timeframe: str = "1d") -> pd.DataFrame:
    period, interval = _TF_MAP.get(timeframe, ("2y", "1d"))
    df = yf.download(symbol, period=period, interval=interval, progress=False, auto_adjust=False)
    if df.empty:
        return df
    df = df.rename(columns=str.lower)[["open", "high", "low", "close", "volume"]]
    df.index = pd.to_datetime(df.index, utc=True)
    return df

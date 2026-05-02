from __future__ import annotations
import ccxt
import pandas as pd

from projekt1.config import get_settings


def _exchange():
    s = get_settings()
    klass = getattr(ccxt, s.ccxt_exchange)
    ex = klass({"enableRateLimit": True})
    if s.ccxt_sandbox and hasattr(ex, "set_sandbox_mode"):
        try:
            ex.set_sandbox_mode(True)
        except Exception:
            pass
    return ex


def fetch_ohlcv(symbol: str, timeframe: str = "1h", limit: int = 500) -> pd.DataFrame:
    ex = _exchange()
    bars = ex.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)
    df = pd.DataFrame(bars, columns=["ts", "open", "high", "low", "close", "volume"])
    df["ts"] = pd.to_datetime(df["ts"], unit="ms", utc=True)
    return df.set_index("ts")

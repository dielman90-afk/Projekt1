from __future__ import annotations
import datetime as dt
import httpx
import pandas as pd

from projekt1.config import get_settings

# Mapping unserer internen Symbole auf Provider-Codes
_METAL_MAP = {"XAU": "XAU", "XAG": "XAG", "XPT": "XPT", "XPD": "XPD"}


def fetch_ohlcv(symbol: str, timeframe: str = "1d", days: int = 365) -> pd.DataFrame:
    """Lädt tägliche Spotpreise für Edelmetalle.

    Provider: metals.dev (free tier liefert nur Spot, keine echten OHLC-Bars).
    Wir bauen pseudo-OHLC aus täglichen Spots, was für Breakout-Indikatoren ausreicht.
    """
    s = get_settings()
    code = _METAL_MAP.get(symbol.upper(), symbol.upper())
    end = dt.date.today()
    start = end - dt.timedelta(days=days)

    if s.metals_provider == "metals_dev" and s.metals_api_key:
        url = "https://api.metals.dev/v1/timeseries"
        params = {
            "api_key": s.metals_api_key,
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
            "currency": "USD",
            "unit": "toz",
        }
        r = httpx.get(url, params=params, timeout=30)
        r.raise_for_status()
        data = r.json().get("rates", {})
        rows = []
        for date_str, payload in sorted(data.items()):
            metals = payload.get("metals", {})
            price = metals.get(code.lower())
            if price is None:
                continue
            rows.append((pd.to_datetime(date_str, utc=True), price))
        if not rows:
            return pd.DataFrame()
        df = pd.DataFrame(rows, columns=["ts", "close"]).set_index("ts")
        df["open"] = df["close"].shift(1).fillna(df["close"])
        df["high"] = df[["open", "close"]].max(axis=1)
        df["low"] = df[["open", "close"]].min(axis=1)
        df["volume"] = 0.0
        return df[["open", "high", "low", "close", "volume"]]

    # Fallback: leerer Frame
    return pd.DataFrame()

from __future__ import annotations
import pandas as pd


def ema(s: pd.Series, length: int) -> pd.Series:
    return s.ewm(span=length, adjust=False).mean()


def rsi(s: pd.Series, length: int = 14) -> pd.Series:
    delta = s.diff()
    gain = delta.clip(lower=0).rolling(length).mean()
    loss = (-delta.clip(upper=0)).rolling(length).mean()
    rs = gain / loss.replace(0, 1e-12)
    return 100 - (100 / (1 + rs))


def atr(df: pd.DataFrame, length: int = 14) -> pd.Series:
    h, l, c = df["high"], df["low"], df["close"]
    tr = pd.concat([(h - l), (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    return tr.rolling(length).mean()


def donchian_high(s: pd.Series, length: int = 20) -> pd.Series:
    return s.rolling(length).max()


def donchian_low(s: pd.Series, length: int = 20) -> pd.Series:
    return s.rolling(length).min()


def compute(df: pd.DataFrame, spec: dict) -> pd.DataFrame:
    """Berechnet die in `spec` angeforderten Indikatoren und liefert df mit Zusatzspalten."""
    out = df.copy()
    for name, cfg in spec.items():
        kind = cfg["kind"]
        length = int(cfg.get("length", 14))
        if kind == "ema":
            out[name] = ema(out["close"], length)
        elif kind == "rsi":
            out[name] = rsi(out["close"], length)
        elif kind == "atr":
            out[name] = atr(out, length)
        elif kind == "donchian_high":
            out[name] = donchian_high(out["high"], length)
        elif kind == "donchian_low":
            out[name] = donchian_low(out["low"], length)
        else:
            raise ValueError(f"Unbekannter Indikator: {kind}")
    return out

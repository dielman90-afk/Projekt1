import numpy as np
import pandas as pd

from projekt1.signals import indicators


def _df(n=100, seed=0):
    rng = np.random.default_rng(seed)
    close = 100 + np.cumsum(rng.normal(0, 1, n))
    return pd.DataFrame({
        "open": close,
        "high": close + 1,
        "low": close - 1,
        "close": close,
        "volume": 1000,
    }, index=pd.date_range("2024-01-01", periods=n, freq="D"))


def test_ema_length():
    df = _df()
    out = indicators.ema(df["close"], 20)
    assert len(out) == len(df)
    assert not out.isna().all()


def test_rsi_bounds():
    df = _df()
    r = indicators.rsi(df["close"], 14).dropna()
    assert ((r >= 0) & (r <= 100)).all()


def test_compute_multiple():
    df = _df()
    spec = {
        "ema_fast": {"kind": "ema", "length": 10},
        "ema_slow": {"kind": "ema", "length": 20},
        "atr14": {"kind": "atr", "length": 14},
        "donch_high": {"kind": "donchian_high", "length": 20},
    }
    out = indicators.compute(df, spec)
    for col in spec:
        assert col in out.columns

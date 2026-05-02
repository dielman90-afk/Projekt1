import numpy as np
import pandas as pd

from projekt1.signals.engine import evaluate


STRAT = {
    "indicators": {
        "ema_fast": {"kind": "ema", "length": 5},
        "ema_slow": {"kind": "ema", "length": 20},
        "atr14": {"kind": "atr", "length": 14},
    },
    "rules": {
        "long_entry": "ema_fast > ema_slow and ema_fast_prev <= ema_slow_prev",
        "long_exit": "ema_fast < ema_slow",
    },
    "risk": {"stop_atr_mult": 2.0, "take_atr_mult": 4.0, "size_pct_nav": 1.0},
}


def _trending_df(n=120):
    # Lange flach, dann Sprung am letzten Bar → Goldcross genau am Ende
    idx = pd.date_range("2024-01-01", periods=n, freq="D")
    close = np.concatenate([np.full(n - 1, 100.0), [120.0]])
    return pd.DataFrame({
        "open": close, "high": close + 1, "low": close - 1, "close": close, "volume": 1000
    }, index=idx)


def test_engine_emits_long_entry_on_goldcross():
    df = _trending_df()
    events = evaluate(df, symbol="TEST", asset_class="stock", timeframe="1d",
                      strategy_name="ema_cross", strategy=STRAT)
    sides = {e.side for e in events}
    assert "long_entry" in sides
    e = next(x for x in events if x.side == "long_entry")
    assert e.stop is not None and e.stop < e.price
    assert e.take is not None and e.take > e.price


def test_engine_no_signal_on_short_data():
    df = _trending_df(n=30)
    events = evaluate(df, symbol="TEST", asset_class="stock", timeframe="1d",
                      strategy_name="ema_cross", strategy=STRAT)
    assert events == []

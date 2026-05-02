"""Einfacher Backtest-Runner über die YAML-Strategien.

Hinweis: vectorbt ist optional und wird lazy importiert. Fällt der Import,
nutzen wir einen Pandas-Backtest mit gleichen Long/Flat-Signalen.
Aufruf:
    python -m projekt1.backtest.vbt_runner --symbol AAPL --strategy ema_cross --asset-class stock --timeframe 1d
"""
from __future__ import annotations
import argparse

import numpy as np
import pandas as pd

from projekt1.feeds import stocks as stocks_feed, crypto as crypto_feed, metals as metals_feed
from projekt1.signals import indicators
from projekt1.signals.engine import _safe_eval
from projekt1.signals.rules import load_strategies


def _fetch(asset_class: str, symbol: str, timeframe: str):
    if asset_class == "stock":
        return stocks_feed.fetch_ohlcv(symbol, timeframe)
    if asset_class == "crypto":
        return crypto_feed.fetch_ohlcv(symbol, timeframe)
    return metals_feed.fetch_ohlcv(symbol, timeframe)


def _signals(df: pd.DataFrame, strat: dict) -> tuple[pd.Series, pd.Series]:
    e = indicators.compute(df, strat["indicators"]).dropna()
    long_entry = pd.Series(False, index=e.index)
    long_exit = pd.Series(False, index=e.index)
    rules = strat["rules"]
    base_cols = {"open", "high", "low", "close", "volume"}
    ind_cols = [c for c in e.columns if c not in base_cols]
    for i in range(1, len(e)):
        last = e.iloc[i]
        prev = e.iloc[i - 1]
        ctx = {"close": float(last["close"]), "high": float(last["high"]), "low": float(last["low"])}
        for col in ind_cols:
            ctx[col] = float(last[col])
            ctx[f"{col}_prev"] = float(prev[col])
        long_entry.iat[i] = _safe_eval(rules.get("long_entry", "False"), ctx)
        long_exit.iat[i] = _safe_eval(rules.get("long_exit", "False"), ctx)
    return long_entry, long_exit


def _stats(close: pd.Series, entries: pd.Series, exits: pd.Series) -> dict:
    pos = pd.Series(0, index=close.index)
    state = 0
    for i in range(len(close)):
        if state == 0 and entries.iat[i]:
            state = 1
        elif state == 1 and exits.iat[i]:
            state = 0
        pos.iat[i] = state
    rets = close.pct_change().fillna(0) * pos.shift(1).fillna(0)
    equity = (1 + rets).cumprod()
    cagr = equity.iat[-1] ** (252 / max(len(equity), 1)) - 1 if len(equity) > 1 else 0.0
    sharpe = (rets.mean() / (rets.std() + 1e-12)) * np.sqrt(252)
    dd = (equity / equity.cummax() - 1).min()
    return {"cagr": float(cagr), "sharpe": float(sharpe), "max_dd": float(dd), "bars": int(len(close))}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--symbol", required=True)
    p.add_argument("--strategy", required=True)
    p.add_argument("--asset-class", default="stock", choices=["stock", "crypto", "metal"])
    p.add_argument("--timeframe", default="1d")
    args = p.parse_args()

    strat = load_strategies()[args.strategy]
    df = _fetch(args.asset_class, args.symbol, args.timeframe)
    if df is None or df.empty:
        print("Keine Daten.")
        return
    entries, exits = _signals(df, strat)
    res = _stats(df["close"].loc[entries.index], entries, exits)
    print(f"{args.symbol} / {args.strategy} ({args.timeframe}): {res}")


if __name__ == "__main__":
    main()

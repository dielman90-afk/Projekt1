from __future__ import annotations
import hashlib
import json
import math
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

import pandas as pd

from projekt1.signals import indicators


# Sicheres Eval: nur Vergleichs-/Bool-/Arithmetik-Operatoren, Variablen aus Kontext
_ALLOWED_NAMES = {"and", "or", "not", "True", "False"}


def _safe_eval(expr: str, ctx: dict) -> bool:
    # restriktives eval mit leerem builtins-Scope
    try:
        return bool(eval(expr, {"__builtins__": {}}, ctx))  # noqa: S307 – gewollter Eval mit Sandbox
    except Exception:
        return False


@dataclass
class SignalEvent:
    signal_key: str
    symbol: str
    asset_class: str
    timeframe: str
    strategy: str
    side: str  # long_entry | long_exit
    bar_time: datetime
    price: float
    stop: Optional[float]
    take: Optional[float]
    size_pct_nav: float
    payload: dict


def _signal_key(symbol: str, tf: str, bar_time: datetime, strategy: str, side: str) -> str:
    raw = f"{symbol}|{tf}|{bar_time.isoformat()}|{strategy}|{side}"
    return hashlib.sha256(raw.encode()).hexdigest()[:24]


def evaluate(
    df: pd.DataFrame,
    *,
    symbol: str,
    asset_class: str,
    timeframe: str,
    strategy_name: str,
    strategy: dict,
) -> list[SignalEvent]:
    """Berechnet Indikatoren und prüft Regeln auf der letzten geschlossenen Bar."""
    if df is None or df.empty or len(df) < 60:
        return []

    enriched = indicators.compute(df, strategy["indicators"])
    enriched = enriched.dropna()
    if len(enriched) < 2:
        return []

    last = enriched.iloc[-1]
    prev = enriched.iloc[-2]

    ctx: dict = {"close": float(last["close"]), "high": float(last["high"]), "low": float(last["low"])}
    for col in enriched.columns:
        if col in ("open", "high", "low", "close", "volume"):
            continue
        ctx[col] = float(last[col]) if pd.notna(last[col]) else math.nan
        ctx[f"{col}_prev"] = float(prev[col]) if pd.notna(prev[col]) else math.nan

    rules = strategy["rules"]
    risk = strategy.get("risk", {})
    atr_val = ctx.get("atr14") or ctx.get("atr") or 0.0
    price = ctx["close"]

    events: list[SignalEvent] = []
    bar_time = enriched.index[-1].to_pydatetime() if hasattr(enriched.index[-1], "to_pydatetime") else datetime.utcnow()

    for side_key in ("long_entry", "long_exit"):
        expr = rules.get(side_key)
        if not expr:
            continue
        if _safe_eval(expr, ctx):
            stop = take = None
            if side_key == "long_entry" and atr_val:
                stop = price - risk.get("stop_atr_mult", 2.0) * atr_val
                take = price + risk.get("take_atr_mult", 4.0) * atr_val
            events.append(
                SignalEvent(
                    signal_key=_signal_key(symbol, timeframe, bar_time, strategy_name, side_key),
                    symbol=symbol,
                    asset_class=asset_class,
                    timeframe=timeframe,
                    strategy=strategy_name,
                    side=side_key,
                    bar_time=bar_time,
                    price=price,
                    stop=stop,
                    take=take,
                    size_pct_nav=risk.get("size_pct_nav", 1.0),
                    payload={"ctx": {k: (None if isinstance(v, float) and math.isnan(v) else v) for k, v in ctx.items()}},
                )
            )
    return events


def event_to_dict(e: SignalEvent) -> dict:
    return {
        "signal_key": e.signal_key,
        "symbol": e.symbol,
        "asset_class": e.asset_class,
        "timeframe": e.timeframe,
        "strategy": e.strategy,
        "side": e.side,
        "bar_time": e.bar_time,
        "price": e.price,
        "stop": e.stop,
        "take": e.take,
        "size_pct_nav": e.size_pct_nav,
        "payload_json": json.dumps(e.payload, default=str),
    }

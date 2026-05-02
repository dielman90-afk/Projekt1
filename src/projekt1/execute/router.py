from __future__ import annotations
from datetime import datetime, timedelta
from sqlmodel import select, func

from projekt1.config import get_settings
from projekt1.storage.models import Signal, Order, get_session


def _orders_today() -> int:
    cutoff = datetime.utcnow() - timedelta(hours=24)
    with get_session() as ses:
        return ses.exec(select(func.count(Order.id)).where(Order.submitted_at >= cutoff)).one()


def _qty_from_pct(nav: float, price: float, pct: float, asset_class: str) -> float:
    cap = get_settings().max_order_pct_nav
    pct = min(pct, cap)
    notional = nav * (pct / 100.0)
    if notional <= 0 or price <= 0:
        return 0.0
    qty = notional / price
    return float(round(qty, 6 if asset_class == "crypto" else 2))


async def execute_signal(sig: Signal) -> dict:
    s = get_settings()

    # Risiko-Guards
    if _orders_today() >= s.max_orders_per_day:
        raise RuntimeError("Tageslimit für Orders erreicht")

    if sig.asset_class == "metal":
        return {"skipped": "metal-info-only"}

    side = "buy" if sig.side == "long_entry" else "sell"

    if sig.asset_class == "stock":
        from projekt1.execute import alpaca as broker
    elif sig.asset_class == "crypto":
        from projekt1.execute import ccxt_exec as broker
    else:
        raise ValueError(f"Unbekannte Asset-Klasse: {sig.asset_class}")

    nav = broker.get_nav() or 10000.0  # Fallback bei leerem Paper-Account
    qty = _qty_from_pct(nav, sig.price, sig.size_pct_nav, sig.asset_class)
    if qty <= 0:
        raise RuntimeError("Berechnete Order-Menge ist 0")

    return await broker.submit_market_order(
        signal_id=sig.id, symbol=sig.symbol, side=side, qty=qty
    )

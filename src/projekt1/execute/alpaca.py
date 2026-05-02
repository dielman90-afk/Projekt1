from __future__ import annotations
import json
import uuid
from datetime import datetime

from projekt1.config import get_settings
from projekt1.storage.models import Order, Fill, get_session


def _client():
    from alpaca.trading.client import TradingClient

    s = get_settings()
    return TradingClient(s.alpaca_api_key, s.alpaca_api_secret, paper=s.alpaca_paper)


def get_nav() -> float:
    try:
        acc = _client().get_account()
        return float(acc.equity)
    except Exception:
        return 0.0


async def submit_market_order(*, signal_id: int, symbol: str, side: str, qty: float) -> dict:
    from alpaca.trading.requests import MarketOrderRequest
    from alpaca.trading.enums import OrderSide, TimeInForce

    client = _client()
    coid = f"prj1-{uuid.uuid4().hex[:12]}"
    req = MarketOrderRequest(
        symbol=symbol,
        qty=qty,
        side=OrderSide.BUY if side == "buy" else OrderSide.SELL,
        time_in_force=TimeInForce.DAY,
        client_order_id=coid,
    )
    resp = client.submit_order(req)
    raw = resp.model_dump() if hasattr(resp, "model_dump") else dict(resp)

    with get_session() as ses:
        order = Order(
            signal_id=signal_id,
            venue="alpaca",
            client_order_id=coid,
            symbol=symbol,
            side=side,
            qty=qty,
            status="submitted",
            raw_response=json.dumps(raw, default=str),
        )
        ses.add(order); ses.commit(); ses.refresh(order)
        filled_qty = float(getattr(resp, "filled_qty", 0) or 0)
        filled_avg = float(getattr(resp, "filled_avg_price", 0) or 0)
        if filled_qty > 0:
            ses.add(Fill(order_id=order.id, qty=filled_qty, price=filled_avg, filled_at=datetime.utcnow()))
            order.status = "filled"
            ses.add(order); ses.commit()
    return {"venue": "alpaca", "client_order_id": coid, "qty": qty}

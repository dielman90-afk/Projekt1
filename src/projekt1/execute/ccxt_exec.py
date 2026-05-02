from __future__ import annotations
import json
import uuid
from datetime import datetime

import ccxt

from projekt1.config import get_settings
from projekt1.storage.models import Order, Fill, get_session


def _exchange():
    s = get_settings()
    klass = getattr(ccxt, s.ccxt_exchange)
    ex = klass({
        "apiKey": s.ccxt_api_key,
        "secret": s.ccxt_api_secret,
        "enableRateLimit": True,
    })
    if s.ccxt_sandbox and hasattr(ex, "set_sandbox_mode"):
        try:
            ex.set_sandbox_mode(True)
        except Exception:
            pass
    return ex


def get_nav() -> float:
    try:
        bal = _exchange().fetch_balance()
        return float(bal.get("total", {}).get("USDT", 0.0))
    except Exception:
        return 0.0


async def submit_market_order(*, signal_id: int, symbol: str, side: str, qty: float) -> dict:
    ex = _exchange()
    coid = f"prj1-{uuid.uuid4().hex[:12]}"
    resp = ex.create_order(symbol, "market", side, qty, params={"clientOrderId": coid})
    with get_session() as ses:
        order = Order(
            signal_id=signal_id,
            venue=f"ccxt:{get_settings().ccxt_exchange}",
            client_order_id=coid,
            symbol=symbol,
            side=side,
            qty=qty,
            status="submitted",
            raw_response=json.dumps(resp, default=str),
        )
        ses.add(order); ses.commit(); ses.refresh(order)
        filled = float(resp.get("filled", 0) or 0)
        avg = float(resp.get("average", 0) or 0)
        if filled > 0:
            ses.add(Fill(order_id=order.id, qty=filled, price=avg, fee=float((resp.get("fee") or {}).get("cost", 0)), filled_at=datetime.utcnow()))
            order.status = "filled"
            ses.add(order); ses.commit()
    return {"venue": f"ccxt:{get_settings().ccxt_exchange}", "client_order_id": coid, "qty": qty}

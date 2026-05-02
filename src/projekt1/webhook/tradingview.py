from __future__ import annotations
import hashlib
import hmac
import json
from datetime import datetime

from fastapi import APIRouter, Header, HTTPException, Request
from sqlmodel import select

from projekt1.config import get_settings
from projekt1.signals.engine import SignalEvent, _signal_key
from projekt1.storage.models import Signal, get_session

router = APIRouter()


def _verify(body: bytes, signature: str | None) -> None:
    s = get_settings()
    if not signature:
        raise HTTPException(401, "missing signature")
    mac = hmac.new(s.tv_webhook_secret.encode(), body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(mac, signature):
        raise HTTPException(401, "bad signature")


@router.post("/tv/alert")
async def tv_alert(request: Request, x_signature: str | None = Header(default=None)):
    """Erwartet JSON wie:
    {"symbol":"AAPL","asset_class":"stock","timeframe":"1d","strategy":"tv_alert",
     "side":"long_entry","price":231.5,"stop":225.0,"take":245.0,"size_pct_nav":1.0}
    Header `X-Signature` = HMAC-SHA256(secret, raw_body).
    """
    body = await request.body()
    _verify(body, x_signature)
    data = json.loads(body)

    bar_time = datetime.utcnow()
    e = SignalEvent(
        signal_key=_signal_key(data["symbol"], data["timeframe"], bar_time, data.get("strategy", "tv_alert"), data["side"]),
        symbol=data["symbol"],
        asset_class=data["asset_class"],
        timeframe=data["timeframe"],
        strategy=data.get("strategy", "tv_alert"),
        side=data["side"],
        bar_time=bar_time,
        price=float(data["price"]),
        stop=float(data["stop"]) if data.get("stop") is not None else None,
        take=float(data["take"]) if data.get("take") is not None else None,
        size_pct_nav=float(data.get("size_pct_nav", 1.0)),
        payload={"source": "tradingview", "raw": data},
    )

    # Persistieren + benachrichtigen
    from projekt1.signals.engine import event_to_dict
    from projekt1.notify.telegram import send_signal

    with get_session() as ses:
        existing = ses.exec(select(Signal).where(Signal.signal_key == e.signal_key)).first()
        if existing:
            return {"status": "duplicate", "signal_key": e.signal_key}
        d = event_to_dict(e)
        sig = Signal(**{k: v for k, v in d.items() if k != "payload"})
        ses.add(sig); ses.commit()

    await send_signal(e)
    return {"status": "ok", "signal_key": e.signal_key}

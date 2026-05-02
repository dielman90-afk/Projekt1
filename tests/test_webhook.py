import hashlib
import hmac
import json

from fastapi.testclient import TestClient


def _sign(secret: str, body: bytes) -> str:
    return hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def test_tv_webhook_requires_signature(monkeypatch, tmp_path):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/t.db")
    monkeypatch.setenv("TV_WEBHOOK_SECRET", "topsecret")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "")
    from projekt1.config import get_settings
    get_settings.cache_clear()
    from projekt1.storage.models import init_db
    init_db()
    from projekt1.main import app

    client = TestClient(app)
    payload = {
        "symbol": "AAPL", "asset_class": "stock", "timeframe": "1d",
        "side": "long_entry", "price": 200.0, "size_pct_nav": 1.0
    }
    body = json.dumps(payload).encode()
    # ohne signatur → 401
    r = client.post("/tv/alert", content=body, headers={"content-type": "application/json"})
    assert r.status_code == 401
    # mit korrekter Signatur → 200
    sig = _sign("topsecret", body)
    r = client.post("/tv/alert", content=body, headers={"content-type": "application/json", "X-Signature": sig})
    assert r.status_code == 200
    assert r.json()["status"] in ("ok", "duplicate")

from projekt1.execute.router import _qty_from_pct


def test_qty_respects_cap(monkeypatch):
    # Cap kommt aus Settings; default 2.0 %.
    qty = _qty_from_pct(nav=10000, price=100, pct=5.0, asset_class="stock")
    # gecappt auf 2 % → 200 / 100 = 2
    assert qty == 2.0


def test_qty_crypto_precision():
    qty = _qty_from_pct(nav=10000, price=30000, pct=2.0, asset_class="crypto")
    assert qty > 0 and qty < 0.01


def test_qty_zero_on_invalid():
    assert _qty_from_pct(0, 100, 1.0, "stock") == 0.0
    assert _qty_from_pct(10000, 0, 1.0, "stock") == 0.0

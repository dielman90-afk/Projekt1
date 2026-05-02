# Projekt1 – Halbautomatische Signal- & Alert-Engine

Eine Python-Engine, die für Aktien/ETFs (Alpaca), Krypto (CCXT) und Edelmetalle
(metals.dev) Signale auf Basis konfigurierbarer Strategien berechnet, per
Telegram pusht und Order auf Klick-Bestätigung über Broker-APIs ausführt.
TradingView-Alerts werden via signiertem Webhook in den gleichen Flow eingespeist.

## Features

- **Multi-Asset-Watchlist** in `config/watchlist.yaml`, Strategien in `config/strategies.yaml`
- **Indikatoren** (EMA, RSI, ATR, Donchian) als reine Pandas-Implementierung
- **Halbautomatik:** Telegram-Karte mit Inline-Buttons → Order via Alpaca/CCXT
- **TradingView-Webhook** (`POST /tv/alert`) mit HMAC-Signatur
- **Risiko-Guards:** Positionsgrößen-Cap, Tageslimit, Idempotenz per Signal-Hash
- **Backtest-CLI** über die gleichen YAML-Strategien
- **SQLite-Storage** für Signals, Orders, Fills, Positionen

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env   # Tokens/Keys eintragen
uvicorn projekt1.main:app --reload
```

Manuell einen Zyklus auslösen:

```bash
curl -X POST http://localhost:8000/debug/run-cycle
```

## TradingView-Webhook

In TradingView den Alert-Webhook-URL auf `https://<host>/tv/alert` setzen und im
Alert-Body z. B.:

```json
{"symbol":"AAPL","asset_class":"stock","timeframe":"1d",
 "side":"long_entry","price":231.5,"stop":225.0,"take":245.0,"size_pct_nav":1.0}
```

Vor dem Senden HMAC-SHA256 mit `TV_WEBHOOK_SECRET` über den Raw-Body bilden und
als Header `X-Signature` mitschicken (z. B. via Reverse-Proxy/Edge-Worker, da
TradingView selbst keine Header-Manipulation erlaubt; alternativ den Secret in
den Body einbetten und Endpoint anpassen).

## Backtest

```bash
python -m projekt1.backtest.vbt_runner \
  --symbol AAPL --strategy ema_cross --asset-class stock --timeframe 1d
```

## Tests

```bash
pytest -q
```

## Sicherheits-Hinweise

- Default ist **Paper-Trading** (Alpaca Paper, CCXT Sandbox). Live nur mit
  `LIVE_TRADING=true` und PIN-Bestätigung in Telegram.
- Keys ausschließlich in `.env`, niemals committen.
- Edelmetall-Signale werden nur als Info gepusht (kein Order-Pfad im MVP).

from __future__ import annotations
import logging
from contextlib import asynccontextmanager

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import FastAPI
from sqlmodel import select

from projekt1.feeds import stocks as stocks_feed, crypto as crypto_feed, metals as metals_feed
from projekt1.notify.telegram import send_signal
from projekt1.signals.engine import evaluate, event_to_dict
from projekt1.signals.rules import load_strategies, load_watchlist
from projekt1.storage.models import Signal, init_db, get_session
from projekt1.webhook.tradingview import router as tv_router

log = logging.getLogger("projekt1")
logging.basicConfig(level=logging.INFO)

scheduler = AsyncIOScheduler()


def _fetch(item: dict):
    ac, sym, tf = item["asset_class"], item["symbol"], item["timeframe"]
    if ac == "stock":
        return stocks_feed.fetch_ohlcv(sym, tf)
    if ac == "crypto":
        return crypto_feed.fetch_ohlcv(sym, tf)
    if ac == "metal":
        return metals_feed.fetch_ohlcv(sym, tf)
    raise ValueError(ac)


async def run_cycle() -> dict:
    """Lädt Watchlist, evaluiert Strategien, persistiert neue Signale, benachrichtigt."""
    strategies = load_strategies()
    watchlist = load_watchlist()
    new = 0
    for item in watchlist:
        try:
            df = _fetch(item)
        except Exception as e:
            log.warning("Feed-Fehler %s: %s", item, e)
            continue
        strat_name = item["strategy"]
        strat = strategies.get(strat_name)
        if not strat:
            log.warning("Strategie %s unbekannt", strat_name)
            continue
        events = evaluate(
            df,
            symbol=item["symbol"],
            asset_class=item["asset_class"],
            timeframe=item["timeframe"],
            strategy_name=strat_name,
            strategy=strat,
        )
        for e in events:
            with get_session() as ses:
                if ses.exec(select(Signal).where(Signal.signal_key == e.signal_key)).first():
                    continue
                d = event_to_dict(e)
                ses.add(Signal(**{k: v for k, v in d.items() if k != "payload"}))
                ses.commit()
            try:
                await send_signal(e)
            except Exception as ex:
                log.warning("Notify-Fehler: %s", ex)
            new += 1
    return {"new_signals": new}


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    scheduler.add_job(run_cycle, "cron", minute=5)         # jede Stunde @:05 für 1h-TF
    scheduler.add_job(run_cycle, "cron", hour=22, minute=10)  # nach US-Close für 1d-TF
    scheduler.start()
    log.info("Scheduler gestartet")
    yield
    scheduler.shutdown(wait=False)


app = FastAPI(title="Projekt1 Signal-Engine", lifespan=lifespan)
app.include_router(tv_router)


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/debug/run-cycle")
async def debug_run_cycle():
    return await run_cycle()

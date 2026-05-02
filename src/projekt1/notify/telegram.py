from __future__ import annotations
import asyncio
import logging
from typing import Optional

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import Application, CallbackQueryHandler, ContextTypes

from projekt1.config import get_settings
from projekt1.signals.engine import SignalEvent
from projekt1.storage.models import Signal, get_session
from sqlmodel import select

log = logging.getLogger(__name__)
_app: Optional[Application] = None


def _format_card(e: SignalEvent) -> str:
    lines = [
        f"*{e.symbol}* · `{e.asset_class}` · TF `{e.timeframe}`",
        f"Strategie: *{e.strategy}*",
        f"Signal: *{e.side}*",
        f"Preis: `{e.price:.4f}`",
    ]
    if e.stop is not None:
        lines.append(f"Stop: `{e.stop:.4f}`  Take: `{e.take:.4f}`")
        rr = (e.take - e.price) / max(e.price - e.stop, 1e-9) if e.stop and e.take else 0
        lines.append(f"R/R: `{rr:.2f}`  Größe: `{e.size_pct_nav:.2f}% NAV`")
    return "\n".join(lines)


def _keyboard(signal_key: str, asset_class: str) -> InlineKeyboardMarkup:
    if asset_class == "metal":
        return InlineKeyboardMarkup([[InlineKeyboardButton("OK (nur Info)", callback_data=f"ack:{signal_key}")]])
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("✅ Bestätigen", callback_data=f"confirm:{signal_key}"),
                InlineKeyboardButton("❌ Ablehnen", callback_data=f"reject:{signal_key}"),
            ]
        ]
    )


async def _on_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    from projekt1.execute.router import execute_signal  # lazy

    q = update.callback_query
    await q.answer()
    action, _, signal_key = q.data.partition(":")

    with get_session() as ses:
        sig = ses.exec(select(Signal).where(Signal.signal_key == signal_key)).first()
        if not sig:
            await q.edit_message_text("Signal unbekannt.")
            return
        if action == "reject":
            sig.status = "rejected"
            ses.add(sig); ses.commit()
            await q.edit_message_text(f"Abgelehnt: {sig.symbol} {sig.side}")
            return
        if action == "ack":
            sig.status = "notified"
            ses.add(sig); ses.commit()
            await q.edit_message_text(f"Quittiert: {sig.symbol}")
            return
        if action == "confirm":
            try:
                result = await execute_signal(sig)
                sig.status = "executed"
                ses.add(sig); ses.commit()
                await q.edit_message_text(f"Ausgeführt: {sig.symbol} – {result}")
            except Exception as ex:
                log.exception("Order failed")
                sig.status = "failed"
                ses.add(sig); ses.commit()
                await q.edit_message_text(f"Fehler: {ex}")


async def get_app() -> Application:
    global _app
    if _app is None:
        s = get_settings()
        _app = Application.builder().token(s.telegram_bot_token).build()
        _app.add_handler(CallbackQueryHandler(_on_callback))
        await _app.initialize()
        await _app.start()
    return _app


async def send_signal(e: SignalEvent) -> None:
    s = get_settings()
    if not s.telegram_bot_token or not s.telegram_chat_id:
        log.warning("Telegram not configured – skipping notification")
        return
    app = await get_app()
    await app.bot.send_message(
        chat_id=s.telegram_chat_id,
        text=_format_card(e),
        parse_mode="Markdown",
        reply_markup=_keyboard(e.signal_key, e.asset_class),
    )


def send_signal_sync(e: SignalEvent) -> None:
    asyncio.get_event_loop().run_until_complete(send_signal(e))

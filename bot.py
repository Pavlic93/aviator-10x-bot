import asyncio
import os
import logging
from typing import Dict, List
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes
from data_source import build_data_source

load_dotenv()

logging.basicConfig(
    format="%(asctime)s %(levelname)s %(name)s :: %(message)s",
    level=logging.INFO
)
log = logging.getLogger("aviator-10x-bot")

TOKEN = os.getenv("BOT_TOKEN", "").strip()
if not TOKEN:
    raise SystemExit("Lipsește BOT_TOKEN în .env")

FETCH_INTERVAL_SEC = float(os.getenv("FETCH_INTERVAL_SEC", "2.0"))
MIN_MULTIPLIER_DEFAULT = float(os.getenv("MIN_MULTIPLIER", "10"))

source = build_data_source()

subscribers: set[int] = set()
user_min: Dict[int, float] = {}  # prag per utilizator

# stocăm ultima fereastră pentru a detecta valorile noi
_prev_series: List[float] | None = None

def _longest_overlap_prefix(prev: List[float], curr: List[float], max_check: int = 200) -> int:
    """
    Găsește cel mai mare L astfel încât prev[-L:] == curr[:L].
    Folosim asta când citim ferestre glisante.
    """
    if not prev or not curr:
        return 0
    max_L = min(len(prev), len(curr), max_check)
    for L in range(max_L, 0, -1):
        if prev[-L:] == curr[:L]:
            return L
    return 0

def _extract_new(prev: List[float] | None, curr: List[float]) -> List[float]:
    if prev is None:
        # prima lectură: nu trimitem spam, dar putem trata totul ca „istoric”
        return []
    L = _longest_overlap_prefix(prev, curr)
    return curr[L:]

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    msg = (
        "👋 Salut! Botul îți trimite alerte pentru fiecare rezultat ≥ MIN_X.\n\n"
        "Comenzi:\n"
        "/subscribe — primești alerte\n"
        "/unsubscribe — oprești alertele\n"
        "/status — vezi pragul tău și sursa curentă\n"
        "/set_min 10 — setează pragul minim pentru alerte\n"
        "/source — descriere sursă\n"
        "/ping — test\n\n"
        "⚠️ Nu există garanții. Joacă responsabil."
    )
    await context.bot.send_message(chat_id, msg)

async def subscribe(update: Update, context: ContextTypes.DEFAULT_TYPE):
    subscribers.add(update.effective_chat.id)
    await update.message.reply_text("✅ Te-am abonat la alerte (≥ pragul setat).")

async def unsubscribe(update: Update, context: ContextTypes.DEFAULT_TYPE):
    subscribers.discard(update.effective_chat.id)
    await update.message.reply_text("🛑 Alertele au fost oprite.")

async def ping(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("pong")

async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    min_x = user_min.get(chat_id, MIN_MULTIPLIER_DEFAULT)
    await update.message.reply_text(
        f"📊 Pragul tău: {min_x}x\nSursa: {source.describe()}\nInterval fetch: {FETCH_INTERVAL_SEC}s"
    )

async def set_min(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    try:
        val = float(context.args[0])
        if val < 1:
            raise ValueError()
    except Exception:
        await update.message.reply_text("Folosește: /set_min 10 (minim 1)")
        return
    user_min[chat_id] = val
    await update.message.reply_text(f"✅ Prag setat la {val}x.")

async def source_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(source.describe())

async def fetch_loop(app):
    global _prev_series
    while True:
        try:
            series = await source.fetch_latest()
            if series:
                new_vals = _extract_new(_prev_series, series)
                _prev_series = series

                if new_vals:
                    # trimite alertă pentru fiecare >= min_x, per abonat
                    for v in new_vals:
                        for chat_id in list(subscribers):
                            min_x = user_min.get(chat_id, MIN_MULTIPLIER_DEFAULT)
                            if v >= min_x:
                                try:
                                    await app.bot.send_message(
                                        chat_id,
                                        f"🚨 {v:.2f}x (≥ {min_x}x)"
                                    )
                                except Exception as e:
                                    log.warning("send failed to %s: %s", chat_id, e)
        except Exception as e:
            log.error("fetch error: %s", e)

        await asyncio.sleep(FETCH_INTERVAL_SEC)

def main():
    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("subscribe", subscribe))
    app.add_handler(CommandHandler("unsubscribe", unsubscribe))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(CommandHandler("set_min", set_min))
    app.add_handler(CommandHandler("source", source_cmd))
    app.add_handler(CommandHandler("ping", ping))

    loop = asyncio.get_event_loop()
    loop.create_task(fetch_loop(app))

    app.run_polling(close_loop=False)

if __name__ == "__main__":
    main()

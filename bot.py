import os
import asyncio
from aiohttp import web
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

TOKEN = os.getenv("8847802325:AAH-ukH6o6rxklnDD45_jVByE6Gk6latv-w")

waiting = None
partners = {}


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    keyboard = [
        ["🔎 Suhbatdosh izlash"],
        ["⏭️ Keyingi", "🛑 Suhbatni tugatish"],
    ]

    await update.message.reply_text(
        "👋 Anonim suhbat botiga xush kelibsiz!\n\n"
        "Bu yerda suhbatdoshlar bir-birining "
        "ismi va username'ini ko'rmaydi.",
        reply_markup=ReplyKeyboardMarkup(
            keyboard, resize_keyboard=True
        ),
    )


async def search(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global waiting

    user_id = update.effective_user.id

    if user_id in partners:
        await update.message.reply_text(
            "💬 Siz hozir suhbatdasiz."
        )
        return

    if waiting == user_id:
        await update.message.reply_text(
            "🔎 Hali ham suhbatdosh qidirilmoqda..."
        )
        return

    if waiting is None:
        waiting = user_id
        await update.message.reply_text(
            "🔎 Suhbatdosh qidirilmoqda...\n"
            "Biroz kuting..."
        )
    else:
        partner = waiting
        waiting = None

        partners[user_id] = partner
        partners[partner] = user_id

        await context.bot.send_message(
            partner,
            "💬 Suhbatdosh topildi!\n"
            "Endi anonim suhbatni boshlashingiz mumkin."
        )

        await update.message.reply_text(
            "💬 Suhbatdosh topildi!\n"
            "Endi yozishingiz mumkin."
        )


async def stop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global waiting

    user_id = update.effective_user.id

    if waiting == user_id:
        waiting = None
        await update.message.reply_text(
            "🛑 Qidiruv bekor qilindi."
        )
        return

    partner = partners.pop(user_id, None)

    if partner:
        partners.pop(partner, None)

        await context.bot.send_message(
            partner,
            "🛑 Suhbatdosh suhbatni tugatdi."
        )

        await update.message.reply_text(
            "🛑 Suhbat tugatildi."
        )
    else:
        await update.message.reply_text(
            "Siz hozir hech kim bilan suhbatlashmayapsiz."
        )


async def next_chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await stop(update, context)
    await search(update, context)


async def message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    partner = partners.get(user_id)

    if not partner:
        await update.message.reply_text(
            "Avval 🔎 Suhbatdosh izlash tugmasini bosing."
        )
        return

    try:
        await context.bot.copy_message(
            chat_id=partner,
            from_chat_id=update.effective_chat.id,
            message_id=update.message.message_id,
        )
    except Exception:
        await update.message.reply_text(
            "⚠️ Xabarni yuborishda xatolik yuz berdi."
        )


async def health(request):
    return web.Response(text="OK")


async def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN mavjud emas")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("stop", stop))
    app.add_handler(CommandHandler("next", next_chat))

    app.add_handler(
        MessageHandler(
            filters.Regex("^🔎 Suhbatdosh izlash$"),
            search,
        )
    )

    app.add_handler(
        MessageHandler(
            filters.Regex("^🛑 Suhbatni tugatish$"),
            stop,
        )
    )

    app.add_handler(
        MessageHandler(
            filters.Regex("^⏭️ Keyingi$"),
            next_chat,
        )
    )

    app.add_handler(
        MessageHandler(
            filters.ALL & ~filters.COMMAND,
            message_handler,
        )
    )

    await app.initialize()
    await app.start()

    port = int(os.environ.get("PORT", 10000))

    web_app = web.Application()
    web_app.router.add_get("/", health)

    runner = web.AppRunner(web_app)
    await runner.setup()

    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()

    await app.updater.start_polling()

    while True:
        await asyncio.sleep(3600)


if __name__ == "__main__":
    asyncio.run(main())

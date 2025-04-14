#! /srv/tg_diary/tg_diary_venv/bin/python

import os
from pprint import pprint as pp
from dotenv import load_dotenv
from datetime import datetime
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, ApplicationBuilder, MessageHandler, filters
from aiohttp import web
import signal

from db.models import async_session, Message


# Загружаем .env
load_dotenv(dotenv_path="/srv/tg_diary/.env")

TOKEN = os.getenv("BOT_TOKEN")
WEBHOOK_HOST = os.getenv("WEBHOOK_HOST")
WEBHOOK_PATH = os.getenv("WEBHOOK_PATH")
WEBHOOK_URL = f"{WEBHOOK_HOST}{WEBHOOK_PATH}"

aio_app = web.Application()
tg_app = ApplicationBuilder().token(TOKEN).build()

async def hello(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    print("Hello handler")
    await update.message.reply_text(f'Hello {update.effective_user.first_name}')

tg_app.add_handler(CommandHandler("hello", hello))

# Хендлер для любых текстовых сообщений (не команд)
async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    username = update.effective_user.username
    text = update.message.text
    timestamp = datetime.utcnow()

    async with async_session() as session:
        msg = Message(user_id=user_id, username=username, text=text, timestamp=timestamp)
        session.add(msg)
        await session.commit()

    await update.message.reply_text("Принято и сохранено 💾")

# Добавляем хендлер
tg_app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

# Функция запуска сервера с aiohttp
async def webhook_handler(request):
    data = await request.json()
    update = Update.de_json(data, tg_app.bot)
    await tg_app.update_queue.put(update)
    return web.Response()

async def on_startup(app):
    await tg_app.initialize()
    await tg_app.start()
    await tg_app.bot.set_webhook(WEBHOOK_URL)
    print(f"Webhook установлен на {WEBHOOK_URL}")

async def on_shutdown(app):
    print("Завершаем работу...")
    await aio_app.cleanup()
    await tg_app.bot.delete_webhook()
    await tg_app.stop()

async def healthcheck(request):
    print("healthcheck")
    return web.Response(text="OK")

def main():
    aio_app.router.add_get(f"{WEBHOOK_PATH}/healthcheck", healthcheck)
    aio_app.router.add_post(WEBHOOK_PATH, webhook_handler)
    aio_app.on_startup.append(on_startup)
    aio_app.on_shutdown.append(on_shutdown)

    # Запускаем aiohttp сервер
    web.run_app(aio_app, host="0.0.0.0", port=8443)

if __name__ == '__main__':

    main()

#! /srv/tg_diary/tg_diary_venv/bin/python

import os
import logging
from logging.handlers import RotatingFileHandler
import signal
import importlib
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import ApplicationBuilder
from aiohttp import web

import handlers
# from mqtt_listener import mqtt_to_telegram_loop


# Загружаем .env
load_dotenv(dotenv_path="/srv/tg_diary/.env")

# Logger
LOG_FILE = os.getenv("LOG_FILE")
rotating_handler = RotatingFileHandler(
    LOG_FILE,
    maxBytes=1 * 1024 * 100,
    backupCount=5,
    encoding='utf-8'
)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        rotating_handler,
        # logging.StreamHandler()  # Если хочешь видеть логи и в консоли
    ]
)
logger = logging.getLogger(__name__)

TOKEN = os.getenv("BOT_TOKEN")
WEBHOOK_HOST = os.getenv("WEBHOOK_HOST")
WEBHOOK_PATH = os.getenv("WEBHOOK_PATH")
WEBHOOK_URL = f"{WEBHOOK_HOST}{WEBHOOK_PATH}"

aio_app = web.Application()
tg_app = ApplicationBuilder().token(TOKEN).build()

handlers.setup_handlers(tg_app)


def reload_handlers():
    importlib.reload(handlers)
    tg_app.handlers.clear()  # очищаем текущие хендлеры
    handlers.setup_handlers(tg_app)
    logger.info("✅ Handlers reloaded.")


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
    logger.info(f"Webhook установлен на {WEBHOOK_URL}")
    # aio_app['mqtt_task'] = asyncio.create_task(mqtt_to_telegram_loop(tg_app))


async def on_shutdown(app):
    logger.info("Завершаем работу...")
    # await aio_app['mqtt_task'].cancel()
    await aio_app.cleanup()
    await tg_app.bot.delete_webhook()
    await tg_app.stop()


async def healthcheck(request):
    logger.info("healthcheck")
    return web.Response(text="OK")


def main():
    aio_app.router.add_get(f"{WEBHOOK_PATH}/healthcheck", healthcheck)
    aio_app.router.add_post(WEBHOOK_PATH, webhook_handler)
    aio_app.on_startup.append(on_startup)
    aio_app.on_shutdown.append(on_shutdown)

    # Обработка сигнала SIGUSR1
    signal.signal(signal.SIGUSR1, lambda s, f: reload_handlers())

    # Запускаем aiohttp сервер
    web.run_app(aio_app, host="0.0.0.0", port=8443)


if __name__ == '__main__':

    main()

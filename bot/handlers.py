from datetime import datetime
from telegram import Update
from telegram.ext import ContextTypes, CommandHandler, MessageHandler, filters
from db.models import async_session, Message
import logging


logger = logging.getLogger(__name__)


async def hello(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.info("Hello handler")
    await update.message.reply_text(
        f'Hello {update.effective_user.first_name}'
    )


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    username = update.effective_user.username
    text = update.message.text
    timestamp = datetime.utcnow()

    async with async_session() as session:
        msg = Message(
            user_id=user_id,
            username=username,
            text=text,
            timestamp=timestamp
        )
        session.add(msg)
        await session.commit()

    await update.message.reply_text("Saved 💾")


def setup_handlers(tg_app):
    tg_app.add_handler(CommandHandler("hello", hello))
    tg_app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text)
    )

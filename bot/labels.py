import logging
from datetime import datetime

from db.models import Message, async_session
from telegram import Update
from telegram.ext import CommandHandler, ContextTypes, MessageHandler, filters

from PIL import Image, ImageDraw, ImageFont
import qrcode
import io
import tempfile
import subprocess
import os
from dotenv import load_dotenv


logger = logging.getLogger(__name__)

load_dotenv(dotenv_path="/srv/tg_diary/.env")

ALLOWED_USERS = {int(x) for x in os.getenv("ALLOWED_USERS").split(",") if x}
logger.info(f"Allowed users: {ALLOWED_USERS}")

# Размер этикетки в мм
label_w_mm = 58
label_h_mm = 30

# DPI принтера
dpi = 203
px_per_mm = dpi / 25.4  # ≈ 8 px/mm

# Размер этикетки в пикселях
label_w = int(label_w_mm * dpi / 25.4)
label_h = int(label_h_mm * dpi / 25.4)


async def date_barcode(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id

    # Создаём белый фон
    label = Image.new("1", (label_w, label_h), 1)  # 1 = монохром, 1=белый
    draw = ImageDraw.Draw(label)

    # Текст
    label_id = 4
    id_number = f"ID {label_id:04}"
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    font = ImageFont.truetype(
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 42
    )
    draw.text((20, 15), now, font=font, fill=0)

    font = ImageFont.truetype(
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 60
    )
    draw.text((20, 80), id_number, font=font, fill=0)

    qr_text = f"ID:{label_id} {now}"
    qr_text = qr_text[0:26]

    qr = qrcode.QRCode(
        version=2,  # 25x25 модулей
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=5,  # 5 пикселей на модуль
        border=4,  # 4 модуля вокруг
    )

    qr.add_data(qr_text)
    qr.make(fit=False)

    img = qr.make_image(fill_color="black", back_color="white").convert("1")

    label.paste(img, (label_w - img.size[0] - 5, label_h - img.size[1] - 5))
    logger.info(f"Date: {now}")

    buffer = io.BytesIO()
    label.save(buffer, format="PNG")
    buffer.seek(0)

    await update.message.reply_photo(photo=buffer)
    # await update.message.reply_text(f"Data:"{qr_text} Len:{len(qr_text)} Размер: {img.size}")

    if user_id in ALLOWED_USERS:
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmpfile:
            label.save(tmpfile.name, format="PNG")
            try:
                result = subprocess.run(
                    [
                        "lp",
                        "-d",
                        "Xprinter_XP-365B",
                        "-o",
                        "media=Custom.58x40mm",
                        tmpfile.name,
                    ],
                    check=True,
                    capture_output=True,
                    text=True,
                )
                job_id = result.stdout.strip()
                logger.info(f"CUPS: {job_id}")
                await update.message.reply_text(f"{job_id}")
            except subprocess.CalledProcessError as e:
                logger.error(f"Ошибка печати: {e.stderr.strip()}")
                await update.message.reply_text(f"❌ Ошибка печати: {e.stderr.strip()}")
            finally:
                os.unlink(tmpfile.name)
    else:
        logger.error(f"Unatorized print try: {user_id}")


def setup_handlers(tg_app):
    tg_app.add_handler(CommandHandler("p", date_barcode))

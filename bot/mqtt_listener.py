import logging
import os

from asyncio_mqtt import Client, MqttError

logger = logging.getLogger(__name__)

MQTT_BROKER = os.getenv("MQTT_BROKER")
MQTT_PORT = int(os.getenv("MQTT_PORT"))
MQTT_TOPIC = os.getenv("MQTT_TOPIC")
MQTT_CHAT_ID = int(os.getenv("MQTT_CHAT_ID"))


async def mqtt_to_telegram_loop(application):
    try:
        async with Client(MQTT_BROKER, MQTT_PORT) as client:
            async with client.filtered_messages(MQTT_TOPIC) as messages:
                await client.subscribe(MQTT_TOPIC)
                logger.info(f"Подписались на MQTT-топик: {MQTT_TOPIC}")
                async for message in messages:
                    text = message.payload.decode()
                    logger.info(f"Получено сообщение из MQTT: {text}")
                    await application.bot.send_message(
                        chat_id=MQTT_CHAT_ID,
                        text=text,
                    )
    except MqttError as e:
        logger.error(f"Ошибка MQTT: {e}")

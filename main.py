# main.py
import os
import certifi

os.environ["SSL_CERT_FILE"] = certifi.where()
os.environ["REQUESTS_CA_BUNDLE"] = certifi.where()
import sys
import asyncio
from vkbottle.bot import Bot
from config import VK_TOKEN, logger

bot = Bot(token=VK_TOKEN)


async def main():
    # Регистрируем все хендлеры
    from admin_handlers import setup_handlers as setup_admin
    from user_handlers import setup_handlers as setup_user
    
    setup_admin(bot)
    setup_user(bot)

    logger.info("=" * 50)
    logger.info("Бот EBSH_STORE запускается...")
    logger.info(f"Токен: {VK_TOKEN[:20]}...")
    logger.info("=" * 50)

    try:
        await bot.run_polling()
    except Exception as e:
        logger.critical(f"Критическая ошибка: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())

# config.py
import logging

# ==================== ТОКЕН ====================
# Токен сообщества ВК: Управление → Работа с API → Ключи доступа
import os

VK_TOKEN = os.getenv("VK_TOKEN")

if not VK_TOKEN:
    raise RuntimeError("Не задан VK_TOKEN. Добавь переменную окружения VK_TOKEN.")

# ==================== ГРУППА ====================
# ID сообщества (число без минуса, можно взять из адреса группы)
GROUP_ID = 227748327  # например: 123456789

# ==================== АДМИНИСТРАТОРЫ ====================
# VK ID администраторов (можно узнать на vk.com/id123456)
ADMIN_IDS = [
    335154098,  # замени на свой VK ID
    339353046,  # второй админ если нужен
]

# ==================== БАЗЫ ДАННЫХ ====================
USERS_DB  = "users.db"
PROMO_DB  = "promo.db"
GIFTS_DB  = "gifts.db"
UTM_DB    = "utm.db"

# ==================== ЛОГИРОВАНИЕ ====================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    datefmt="%d.%m.%Y %H:%M:%S",
)
logger = logging.getLogger("ebsh_bot")

# keyboards.py
from vkbottle import Keyboard, KeyboardButtonColor, Callback, OpenLink
from config import ADMIN_IDS


# ==================== ГЛАВНОЕ МЕНЮ ====================

def get_start_keyboard(has_giveaway=False, is_admin=False):
    """Главное меню пользователя."""
    keyboard = Keyboard(one_time=False, inline=False)

    keyboard.add(
        OpenLink("https://ebsh.taplink.ws/?", label="🛍 Коллекция"),
        color=KeyboardButtonColor.PRIMARY
    )
    keyboard.add(
        Callback("🎁 Подарок", payload={"cmd": "promo"}),
        color=KeyboardButtonColor.POSITIVE
    )

    keyboard.row()

    keyboard.add(
        Callback("💬 Поддержка", payload={"cmd": "support"}),
        color=KeyboardButtonColor.SECONDARY
    )
    # keyboard.add(
    #     Callback("👤 Профиль", payload={"cmd": "profile"}),
    #     color=KeyboardButtonColor.SECONDARY
    # )

    if has_giveaway:
        keyboard.row()
        keyboard.add(
            Callback("🎲 Розыгрыши", payload={"cmd": "giveaway"}),
            color=KeyboardButtonColor.POSITIVE
        )

    if is_admin:
        keyboard.row()
        keyboard.add(
            Callback("⚙️ Админка", payload={"cmd": "admin"}),
            color=KeyboardButtonColor.NEGATIVE
        )

    return keyboard


def get_back_to_main_keyboard():
    """Одна кнопка 'Назад в меню'."""
    keyboard = Keyboard(one_time=False, inline=False)
    keyboard.add(
        Callback("🔙 Главное меню", payload={"cmd": "start"}),
        color=KeyboardButtonColor.SECONDARY
    )
    return keyboard


# ==================== ПРОМОКОДЫ ====================

def get_promo_keyboard():
    """Меню выбора маркетплейса для промокода."""
    keyboard = Keyboard(one_time=False, inline=False)

    keyboard.add(
        Callback("🟣 Wildberries", payload={"cmd": "promo_wb"}),
        color=KeyboardButtonColor.PRIMARY
    )
    keyboard.add(
        Callback("🔵 OZON", payload={"cmd": "promo_ozon"}),
        color=KeyboardButtonColor.PRIMARY
    )

    keyboard.row()

    keyboard.add(
        Callback("🛒 Яндекс Маркет", payload={"cmd": "promo_yandex"}),
        color=KeyboardButtonColor.SECONDARY
    )
    # keyboard.add(
    #     Callback("📦 Авито", payload={"cmd": "promo_avito"}),
    #     color=KeyboardButtonColor.SECONDARY
    # )

    keyboard.row()

    keyboard.add(
        Callback("👗 Lamoda", payload={"cmd": "promo_lamoda"}),
        color=KeyboardButtonColor.SECONDARY
    )
    keyboard.add(
        Callback("📋 Все сразу", payload={"cmd": "promo_all"}),
        color=KeyboardButtonColor.SECONDARY
    )

    keyboard.row()
    keyboard.add(
        Callback("🔙 Назад", payload={"cmd": "start"}),
        color=KeyboardButtonColor.SECONDARY
    )

    return keyboard


def get_back_keyboard(back_cmd="start"):
    """Универсальная кнопка назад."""
    keyboard = Keyboard(one_time=False, inline=False)
    keyboard.add(
        Callback("🔙 Назад", payload={"cmd": back_cmd}),
        color=KeyboardButtonColor.SECONDARY
    )
    return keyboard


# ==================== ПОДДЕРЖКА ====================

def get_support_keyboard():
    """Клавиатура после отправки сообщения в поддержку."""
    keyboard = Keyboard(one_time=False, inline=False)
    keyboard.add(
        Callback("✍️ Написать ещё", payload={"cmd": "support"}),
        color=KeyboardButtonColor.SECONDARY
    )
    keyboard.add(
        Callback("🔙 Главное меню", payload={"cmd": "start"}),
        color=KeyboardButtonColor.SECONDARY
    )
    return keyboard


# ==================== РОЗЫГРЫШИ ====================

def get_giveaway_list_keyboard(giveaways):
    """Клавиатура со списком активных розыгрышей."""
    keyboard = Keyboard(one_time=False, inline=False)

    for g in giveaways:
        giveaway_id, name, *_ = g
        short_name = name if len(name) < 28 else name[:25] + "..."
        keyboard.add(
            Callback(f"🎁 {short_name}", payload={"cmd": "giveaway_view", "id": giveaway_id}),
            color=KeyboardButtonColor.POSITIVE
        )
        keyboard.row()

    keyboard.add(
        Callback("🔙 Назад", payload={"cmd": "start"}),
        color=KeyboardButtonColor.SECONDARY
    )
    return keyboard


def get_giveaway_detail_keyboard(giveaway_id, is_participating=False):
    """Клавиатура для конкретного розыгрыша."""
    keyboard = Keyboard(one_time=False, inline=False)

    if is_participating:
        keyboard.add(
            Callback("✅ Я участвую", payload={"cmd": "already_participating"}),
            color=KeyboardButtonColor.POSITIVE
        )
    else:
        keyboard.add(
            Callback("🎯 Участвовать!", payload={"cmd": "participate", "id": giveaway_id}),
            color=KeyboardButtonColor.POSITIVE
        )

    keyboard.row()
    keyboard.add(
        Callback("🔙 К списку", payload={"cmd": "giveaway"}),
        color=KeyboardButtonColor.SECONDARY
    )
    return keyboard


# ==================== АДМИН-ПАНЕЛЬ ====================

def get_admin_keyboard():
    """Главное меню администратора."""
    keyboard = Keyboard(one_time=False, inline=False)

    keyboard.add(
        Callback("🔗 UTM", payload={"admin": "utm_menu"}),
        color=KeyboardButtonColor.PRIMARY
    )
    keyboard.add(
        Callback("🎁 Промокоды", payload={"admin": "promo_menu"}),
        color=KeyboardButtonColor.PRIMARY
    )

    keyboard.row()

    keyboard.add(
        Callback("🎲 Розыгрыши", payload={"admin": "giveaway_menu"}),
        color=KeyboardButtonColor.SECONDARY
    )
    keyboard.add(
        Callback("📢 Рассылка", payload={"admin": "mailing_menu"}),
        color=KeyboardButtonColor.SECONDARY
    )

    keyboard.row()

    keyboard.add(
        Callback("📊 Выгрузка БД", payload={"admin": "export_menu"}),
        color=KeyboardButtonColor.SECONDARY
    )

    keyboard.row()
    keyboard.add(
        Callback("🔙 Выход", payload={"cmd": "start"}),
        color=KeyboardButtonColor.SECONDARY
    )

    return keyboard


def get_utm_menu_keyboard():
    """Меню UTM."""
    keyboard = Keyboard(one_time=False, inline=False)
    keyboard.add(
        Callback("➕ Создать UTM", payload={"admin": "create_utm"}),
        color=KeyboardButtonColor.POSITIVE
    )
    keyboard.add(
        Callback("📊 Статистика", payload={"admin": "utm_stats"}),
        color=KeyboardButtonColor.PRIMARY
    )
    keyboard.row()
    keyboard.add(
        Callback("📋 Все ссылки", payload={"admin": "utm_list"}),
        color=KeyboardButtonColor.SECONDARY
    )
    keyboard.add(
        Callback("🔙 Назад", payload={"cmd": "admin"}),
        color=KeyboardButtonColor.SECONDARY
    )
    return keyboard


def get_utm_source_keyboard():
    """Выбор источника UTM."""
    keyboard = Keyboard(one_time=False, inline=False)
    keyboard.add(
        Callback("📱 Telegram", payload={"admin": "utm_source", "source": "tg"}),
        color=KeyboardButtonColor.PRIMARY
    )
    keyboard.add(
        Callback("👥 VK", payload={"admin": "utm_source", "source": "vk"}),
        color=KeyboardButtonColor.PRIMARY
    )
    keyboard.row()
    keyboard.add(
        Callback("📸 Instagram", payload={"admin": "utm_source", "source": "inst"}),
        color=KeyboardButtonColor.SECONDARY
    )
    keyboard.add(
        Callback("📦 Авито", payload={"admin": "utm_source", "source": "avito"}),
        color=KeyboardButtonColor.SECONDARY
    )
    keyboard.row()
    keyboard.add(
        Callback("🔙 Назад", payload={"admin": "utm_menu"}),
        color=KeyboardButtonColor.SECONDARY
    )
    return keyboard


def get_promo_admin_keyboard():
    """Меню управления промокодами (админ)."""
    keyboard = Keyboard(one_time=False, inline=False)
    keyboard.add(
        Callback("➕ Добавить промокод", payload={"admin": "add_promo"}),
        color=KeyboardButtonColor.POSITIVE
    )
    keyboard.row()
    keyboard.add(
        Callback("📋 Все промокоды", payload={"admin": "list_promos"}),
        color=KeyboardButtonColor.SECONDARY
    )
    keyboard.add(
        Callback("🔙 Назад", payload={"cmd": "admin"}),
        color=KeyboardButtonColor.SECONDARY
    )
    return keyboard


def get_promo_marketplace_keyboard():
    """Выбор маркетплейса при добавлении промокода."""
    keyboard = Keyboard(one_time=False, inline=False)
    keyboard.add(
        Callback("🟣 WB", payload={"admin": "promo_market", "market": "WB"}),
        color=KeyboardButtonColor.PRIMARY
    )
    keyboard.add(
        Callback("🔵 OZON", payload={"admin": "promo_market", "market": "OZON"}),
        color=KeyboardButtonColor.PRIMARY
    )
    keyboard.row()
    keyboard.add(
        Callback("🛒 Яндекс", payload={"admin": "promo_market", "market": "Яндекс"}),
        color=KeyboardButtonColor.SECONDARY
    )
    keyboard.add(
        Callback("📦 Авито", payload={"admin": "promo_market", "market": "Авито"}),
        color=KeyboardButtonColor.SECONDARY
    )
    keyboard.row()
    keyboard.add(
        Callback("👗 Lamoda", payload={"admin": "promo_market", "market": "Lamoda"}),
        color=KeyboardButtonColor.SECONDARY
    )
    keyboard.add(
        Callback("🔙 Назад", payload={"admin": "promo_menu"}),
        color=KeyboardButtonColor.SECONDARY
    )
    return keyboard


def get_giveaway_admin_keyboard():
    """Меню управления розыгрышами (админ)."""
    keyboard = Keyboard(one_time=False, inline=False)
    keyboard.add(
        Callback("➕ Создать розыгрыш", payload={"admin": "create_giveaway"}),
        color=KeyboardButtonColor.POSITIVE
    )
    keyboard.row()
    keyboard.add(
        Callback("📋 Активные", payload={"admin": "active_giveaways"}),
        color=KeyboardButtonColor.SECONDARY
    )
    keyboard.add(
        Callback("🔙 Назад", payload={"cmd": "admin"}),
        color=KeyboardButtonColor.SECONDARY
    )
    return keyboard


def get_skip_keyboard(skip_payload):
    """Кнопка 'Пропустить' для опциональных шагов FSM."""
    keyboard = Keyboard(one_time=False, inline=False)
    keyboard.add(
        Callback("⏭ Пропустить", payload=skip_payload),
        color=KeyboardButtonColor.SECONDARY
    )
    return keyboard


def get_mailing_confirm_keyboard():
    """Подтверждение рассылки."""
    keyboard = Keyboard(one_time=False, inline=False)
    keyboard.add(
        Callback("✅ Отправить всем", payload={"admin": "mailing_confirm"}),
        color=KeyboardButtonColor.POSITIVE
    )
    keyboard.add(
        Callback("❌ Отмена", payload={"admin": "mailing_menu"}),
        color=KeyboardButtonColor.NEGATIVE
    )
    return keyboard


def get_cancel_keyboard(back_payload):
    """Кнопка отмены для FSM-состояний."""
    keyboard = Keyboard(one_time=False, inline=False)
    keyboard.add(
        Callback("❌ Отмена", payload=back_payload),
        color=KeyboardButtonColor.NEGATIVE
    )
    return keyboard

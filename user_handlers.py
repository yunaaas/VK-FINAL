# user_handlers.py
from datetime import datetime

from vkbottle.bot import BotLabeler, Message, MessageEvent, rules
from vkbottle import BaseStateGroup, GroupEventType

from keyboards import (
    get_start_keyboard, get_back_keyboard,
    get_promo_keyboard, get_support_keyboard,
    get_giveaway_list_keyboard, get_giveaway_detail_keyboard,
)
from users import UserDB
from promo import PromoDB
from gifts import GiftDB
from config import ADMIN_IDS, logger

router = BotLabeler()


def callback_cmd(cmd: str):
    return router.raw_event(
        GroupEventType.MESSAGE_EVENT,
        MessageEvent,
        rules.PayloadContainsRule({"cmd": cmd}),
    )


# ==================== СОСТОЯНИЯ ====================

class UserStates(BaseStateGroup):
    waiting_for_support = 1
    in_dialog_with_admin = 2


# ==================== БД ====================

db = UserDB()
promo_db = PromoDB()
gift_db = GiftDB()
support_users = set()

# ==================== ВСПОМОГАТЕЛЬНЫЕ ====================

async def get_user_info(api, user_id: int) -> dict:
    try:
        response = await api.users.get(user_ids=user_id)
        if response:
            u = response[0]
            return {
                "first_name": u.first_name,
                "last_name": u.last_name or "",
                "username": f"id{user_id}",
            }
    except Exception as e:
        logger.error(f"Ошибка получения VK-инфо {user_id}: {e}")

    return {
        "first_name": f"User{user_id}",
        "last_name": "",
        "username": f"id{user_id}",
    }


async def register_user(api, user_id: int, utm_source: str = None) -> bool:
    info = await get_user_info(api, user_id)
    return db.add_user_if_not_exists(
        user_id=user_id,
        first_name=info["first_name"],
        last_name=info["last_name"],
        username=info["username"],
        utm_source=utm_source,
    )


# ==================== /START (текст) ====================

@router.message(text=["/start", "начать", "Начать"])
async def cmd_start(message: Message):
    user_id = message.from_id
    api = message.ctx_api

    utm_source = None

    if message.payload:
        utm_source = message.payload.get("utm_source") or message.payload.get("ref")

    if not utm_source and message.text:
        parts = message.text.split()
        if len(parts) > 1 and parts[1].startswith("utm_"):
            utm_source = parts[1]

    is_new = await register_user(api, user_id, utm_source)
    user = db.get_user(user_id)

    first_name = user[1] if user and user[1] else "пользователь"
    is_admin = user_id in ADMIN_IDS
    has_giveaway = len(gift_db.get_active_giveaways()) > 0

    if is_new:
        text = (
            f"👋 Привет, {first_name}!\n\n"
            f"Рады видеть тебя в EBSH! 🎉\n"
            f"Мужская одежда на каждый день. Стиль, который говорит за тебя.\n\n"
            f"Выбирай раздел ниже 👇"
        )
    else:
        text = f"👋 С возвращением, {first_name}!\n\nВыбирай раздел 👇"

    await message.answer(
        text,
        keyboard=get_start_keyboard(
            has_giveaway=has_giveaway,
            is_admin=is_admin,
        ),
    )


# ==================== CALLBACK-КНОПКИ (MessageEvent) ====================

@callback_cmd("start")
async def back_to_menu(event: MessageEvent):
    await event.show_snackbar(" ")

    support_users.discard(event.user_id)

    is_admin = event.user_id in ADMIN_IDS
    has_giveaway = len(gift_db.get_active_giveaways()) > 0

    await event.ctx_api.messages.send(
        user_id=event.user_id,
        message="Выбирай раздел 👇",
        keyboard=get_start_keyboard(
            has_giveaway=has_giveaway,
            is_admin=is_admin,
        ).get_json(),
        random_id=0,
    )


# ==================== ПРОФИЛЬ ====================

@callback_cmd("profile")
async def profile_handler(event: MessageEvent):
    await event.show_snackbar(" ")

    user_id = event.user_id
    user = db.get_user(user_id)

    if user:
        text = (
            f"👤 Профиль\n\n"
            f"🆔 ID: {user_id}\n"
            f"📛 Имя: {user[1] or ''} {user[2] or ''}\n"
            f"📱 Телефон: {user[4] or 'Не указан'}\n"
            f"🔖 Источник: {user[5] or 'organic'}\n"
            f"📅 Регистрация: {user[6] or 'Неизвестно'}"
        )
    else:
        text = "❌ Профиль не найден. Напишите /start для регистрации."

    await event.ctx_api.messages.send(
        user_id=user_id,
        message=text,
        keyboard=get_back_keyboard("start").get_json(),
        random_id=0,
    )


# ==================== ПРОМОКОДЫ ====================

@callback_cmd("promo")
async def promo_menu(event: MessageEvent):
    await event.show_snackbar(" ")

    await event.ctx_api.messages.send(
        user_id=event.user_id,
        message="🎁 Промокоды\n\nВыбери маркетплейс:",
        keyboard=get_promo_keyboard().get_json(),
        random_id=0,
    )


async def _send_promo_event(event: MessageEvent, marketplace: str, label: str):
    await event.show_snackbar(" ")

    promo = promo_db.get_promo_by_marketplace(marketplace)

    if promo:
        text = f"🛍 {label}\n\n{promo[0]}"
    else:
        text = f"😢 Пока нет промокодов для {label}"

    await event.ctx_api.messages.send(
        user_id=event.user_id,
        message=text,
        keyboard=get_back_keyboard("promo").get_json(),
        random_id=0,
    )


@callback_cmd("promo_wb")
async def promo_wb(event: MessageEvent):
    await _send_promo_event(event, "WB", "Wildberries")


@callback_cmd("promo_ozon")
async def promo_ozon(event: MessageEvent):
    await _send_promo_event(event, "OZON", "OZON")


@callback_cmd("promo_yandex")
async def promo_yandex(event: MessageEvent):
    await _send_promo_event(event, "Яндекс", "Яндекс Маркет")


@callback_cmd("promo_avito")
async def promo_avito(event: MessageEvent):
    await _send_promo_event(event, "Авито", "Авито")


@callback_cmd("promo_lamoda")
async def promo_lamoda(event: MessageEvent):
    await _send_promo_event(event, "Lamoda", "Lamoda")


@callback_cmd("promo_all")
async def promo_all(event: MessageEvent):
    await event.show_snackbar(" ")

    promos = promo_db.get_all_promos()

    if promos:
        text = "🎁 Все актуальные промокоды:\n\n"
        for promo_text, marketplace, _ in promos[:5]:
            text += f"• {marketplace}: {promo_text}\n"
    else:
        text = "😢 Пока нет активных промокодов"

    await event.ctx_api.messages.send(
        user_id=event.user_id,
        message=text,
        keyboard=get_back_keyboard("promo").get_json(),
        random_id=0,
    )


# ==================== ПОДДЕРЖКА ====================

@callback_cmd("support")
async def support_start(event: MessageEvent):
    await event.show_snackbar(" ")

    support_users.add(event.user_id)

    await event.ctx_api.messages.send(
        user_id=event.user_id,
        message=(
            "💬 Служба поддержки\n\n"
            "Напишите ваш вопрос или опишите проблему.\n"
            "Можно прикрепить фото.\n\n"
            "Мы ответим в ближайшее время!"
        ),
        keyboard=get_back_keyboard("start").get_json(),
        random_id=0,
    )


@router.message()
async def handle_support_message(message: Message):
    if message.from_id not in support_users:
        return
    user_id = message.from_id
    api = message.ctx_api

    user = db.get_user(user_id)
    first_name = user[1] if user else f"User{user_id}"

    now = datetime.now().strftime("%d.%m.%Y %H:%M")

    header = (
        f"📬 Обращение в поддержку\n"
        f"👤 От: {first_name}\n"
        f"🆔 ID: {user_id} (vk.com/id{user_id})\n"
        f"📅 Время: {now}\n\n"
        f"Сообщение:"
    )

    from vkbottle import Keyboard, KeyboardButtonColor, Callback

    reply_kb = Keyboard(one_time=False, inline=False)
    reply_kb.add(
        Callback(
            f"✍️ Ответить {first_name[:15]}",
            payload={"admin": "reply_to", "user_id": user_id},
        ),
        color=KeyboardButtonColor.PRIMARY,
    )

    for admin_id in ADMIN_IDS:
        try:
            attach_str = None

            if message.attachments:
                parts = [
                    f"photo{a.photo.owner_id}_{a.photo.id}"
                    for a in message.attachments
                    if a.photo
                ]
                attach_str = ",".join(parts) or None

            await api.messages.send(
                user_id=admin_id,
                message=f"{header}\n{message.text or ''}",
                attachment=attach_str,
                keyboard=reply_kb.get_json(),
                random_id=0,
            )

        except Exception as e:
            logger.error(f"Не удалось отправить админу {admin_id}: {e}")

    support_users.add(message.from_id)

    await message.answer(
        "✅ Сообщение отправлено!\n\n"
        "Мы ответим вам в ближайшее время.\n"
        "Можете написать ещё если нужно.",
        keyboard=get_support_keyboard(),
    )


# ==================== РОЗЫГРЫШИ ====================

@callback_cmd("giveaway")
async def giveaway_menu(event: MessageEvent):
    await event.show_snackbar(" ")

    giveaways = gift_db.get_active_giveaways()

    if not giveaways:
        await event.ctx_api.messages.send(
            user_id=event.user_id,
            message=(
                "🎁 Розыгрыши\n\n"
                "На данный момент нет активных розыгрышей.\n"
                "Загляни позже! 👀"
            ),
            keyboard=get_back_keyboard("start").get_json(),
            random_id=0,
        )
        return

    await event.ctx_api.messages.send(
        user_id=event.user_id,
        message="🎁 Активные розыгрыши\n\nВыбери розыгрыш, чтобы принять участие:",
        keyboard=get_giveaway_list_keyboard(giveaways).get_json(),
        random_id=0,
    )


@callback_cmd("giveaway_view")
async def giveaway_detail(event: MessageEvent):
    await event.show_snackbar(" ")

    giveaway_id = event.payload.get("id")
    if not giveaway_id:
        return

    giveaway = gift_db.get_giveaway_by_id(giveaway_id)

    if not giveaway:
        await event.ctx_api.messages.send(
            user_id=event.user_id,
            message="❌ Розыгрыш не найден.",
            keyboard=get_back_keyboard("giveaway").get_json(),
            random_id=0,
        )
        return

    _, name, desc, prize, winners_count, _, end, is_active = giveaway

    if not is_active:
        await event.ctx_api.messages.send(
            user_id=event.user_id,
            message="⏰ Этот розыгрыш уже завершён.",
            keyboard=get_back_keyboard("giveaway").get_json(),
            random_id=0,
        )
        return

    end_show = datetime.strptime(
        end,
        "%Y-%m-%d %H:%M:%S",
    ).strftime("%d.%m.%Y в %H:%M")

    user_id = event.user_id
    is_participating = gift_db.check_user_participation(giveaway_id, user_id)
    participants_count = gift_db.get_participants_count(giveaway_id)

    text = f"🎁 {name}\n\n"

    if desc:
        text += f"{desc}\n\n"

    text += (
        f"🏆 Приз: {prize}\n"
        f"👥 Победителей: {winners_count}\n"
        f"📅 Окончание: {end_show} МСК\n"
        f"👤 Участников: {participants_count}\n\n"
    )

    if is_participating:
        text += "✅ Вы уже участвуете!"
    else:
        text += "👇 Нажми кнопку, чтобы принять участие!"

    await event.ctx_api.messages.send(
        user_id=user_id,
        message=text,
        keyboard=get_giveaway_detail_keyboard(
            giveaway_id,
            is_participating=is_participating,
        ).get_json(),
        random_id=0,
    )


@callback_cmd("participate")
async def participate(event: MessageEvent):
    await event.show_snackbar(" ")

    giveaway_id = event.payload.get("id")
    if not giveaway_id:
        return

    user_id = event.user_id
    api = event.ctx_api

    giveaway = gift_db.get_giveaway_by_id(giveaway_id)

    if not giveaway or not giveaway[7]:
        await api.messages.send(
            user_id=user_id,
            message="⏰ Этот розыгрыш уже завершён.",
            random_id=0,
        )
        return

    user = db.get_user(user_id)

    first_name = user[1] if user else f"User{user_id}"
    username = user[3] if user else f"id{user_id}"

    success = gift_db.add_participant(
        giveaway_id=giveaway_id,
        user_id=user_id,
        username=username,
        first_name=first_name,
    )

    if success:
        count = gift_db.get_participants_count(giveaway_id)

        await api.messages.send(
            user_id=user_id,
            message=(
                f"🎯 Вы участвуете в розыгрыше!\n\n"
                f"Всего участников: {count}\n"
                f"Удачи! 🍀"
            ),
            keyboard=get_giveaway_detail_keyboard(
                giveaway_id,
                is_participating=True,
            ).get_json(),
            random_id=0,
        )

        for admin_id in ADMIN_IDS:
            try:
                await api.messages.send(
                    user_id=admin_id,
                    message=(
                        f"🎯 Новый участник розыгрыша!\n\n"
                        f"👤 {first_name} (vk.com/id{user_id})\n"
                        f"🎁 {giveaway[1]}\n"
                        f"👥 Всего участников: {count}"
                    ),
                    random_id=0,
                )
            except Exception:
                pass

    else:
        await api.messages.send(
            user_id=user_id,
            message="❌ Вы уже участвуете в этом розыгрыше.",
            keyboard=get_giveaway_detail_keyboard(
                giveaway_id,
                is_participating=True,
            ).get_json(),
            random_id=0,
        )


@callback_cmd("already_participating")
async def already_participating(event: MessageEvent):
    await event.show_snackbar("✅ Вы уже в списке. Удачи! 🍀")


# ==================== ФОЛЛБЭК ====================

@router.message()
async def fallback(message: Message):
    user_id = message.from_id

    is_admin = user_id in ADMIN_IDS
    has_giveaway = len(gift_db.get_active_giveaways()) > 0

    await message.answer(
        "Используй кнопки меню для навигации 👇",
        keyboard=get_start_keyboard(
            has_giveaway=has_giveaway,
            is_admin=is_admin,
        ),
    )


# ==================== ПОДКЛЮЧЕНИЕ LABELER ====================

def setup_handlers(bot):
    bot.labeler.load(router)
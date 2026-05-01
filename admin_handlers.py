# admin_handlers.py
import os
from pathlib import Path
from datetime import datetime

from vkbottle.bot import BotLabeler, Message, MessageEvent, rules
from vkbottle import BaseStateGroup, Keyboard, KeyboardButtonColor, Callback, GroupEventType

from keyboards import (
    get_admin_keyboard, get_utm_menu_keyboard, get_utm_source_keyboard,
    get_promo_admin_keyboard, get_promo_marketplace_keyboard,
    get_giveaway_admin_keyboard, get_mailing_confirm_keyboard,
    get_cancel_keyboard, get_skip_keyboard,
)
from users import UserDB
from promo import PromoDB
from gifts import GiftDB
from utm import UtmDB
from config import ADMIN_IDS, logger

router = BotLabeler()


def callback_payload(payload: dict):
    return router.raw_event(
        GroupEventType.MESSAGE_EVENT,
        MessageEvent,
        rules.PayloadContainsRule(payload),
    )


db = UserDB()
promo_db = PromoDB()
gift_db = GiftDB()
utm_db = UtmDB()

_utm_temp = {}
_promo_temp = {}
_giveaway_temp = {}
_mailing_temp = {}
_reply_temp = {}
_admin_mode = {}


def set_admin_mode(user_id: int, mode: str):
    _admin_mode[user_id] = mode


def clear_admin_mode(user_id: int):
    _admin_mode.pop(user_id, None)

class AdminStates(BaseStateGroup):
    utm_enter_content = 10
    promo_enter_text = 20
    giveaway_enter_name = 30
    giveaway_enter_desc = 31
    giveaway_enter_prize = 32
    giveaway_enter_winners = 33
    giveaway_enter_date = 34
    mailing_enter_text = 40
    mailing_confirm_wait = 41
    reply_to_user = 50


def is_admin(user_id):
    return user_id in ADMIN_IDS


@callback_payload({"cmd": "admin"})
async def admin_menu(event: MessageEvent):
    if not is_admin(event.user_id):
        return await event.show_snackbar("⛔ Нет доступа.")

    clear_admin_mode(event.user_id)

    await event.show_snackbar(" ")

    await event.ctx_api.messages.send(
        user_id=event.user_id,
        message="⚙️ Панель администратора\n\nВыбери раздел:",
        keyboard=get_admin_keyboard().get_json(),
        random_id=0,
    )


# ==================== UTM ====================

@callback_payload({"admin": "utm_menu"})
async def utm_menu(event: MessageEvent):
    if not is_admin(event.user_id):
        return await event.show_snackbar("⛔")

    clear_admin_mode(event.user_id)

    await event.show_snackbar(" ")

    await event.ctx_api.messages.send(
        user_id=event.user_id,
        message="🔗 UTM-ссылки\n\nВыбери действие:",
        keyboard=get_utm_menu_keyboard().get_json(),
        random_id=0,
    )


@callback_payload({"admin": "utm_stats"})
async def utm_stats(event: MessageEvent):
    if not is_admin(event.user_id):
        return await event.show_snackbar("⛔")

    await event.show_snackbar(" ")

    stats = utm_db.get_utm_stats()
    text = "📊 Статистика UTM:\n\n" if stats else "📊 Статистика пуста."

    for source, links_count, total_clicks in stats:
        text += f"• {source}: {links_count} ссылок, {total_clicks or 0} кликов\n"

    await event.ctx_api.messages.send(
        user_id=event.user_id,
        message=text,
        keyboard=get_utm_menu_keyboard().get_json(),
        random_id=0,
    )


@callback_payload({"admin": "utm_list"})
async def utm_list(event: MessageEvent):
    if not is_admin(event.user_id):
        return await event.show_snackbar("⛔")

    await event.show_snackbar(" ")

    links = utm_db.get_all_utm_links()
    text = "📋 Все UTM-ссылки:\n\n" if links else "📋 Ссылок нет."

    for _, source, content, full_url, clicks, _ in links[:10]:
        text += f"[{source}] {content}\n🔗 {full_url}\n👆 {clicks} кликов\n\n"

    await event.ctx_api.messages.send(
        user_id=event.user_id,
        message=text,
        keyboard=get_utm_menu_keyboard().get_json(),
        random_id=0,
    )


@callback_payload({"admin": "create_utm"})
async def create_utm(event: MessageEvent):
    if not is_admin(event.user_id):
        return await event.show_snackbar("⛔")

    await event.show_snackbar(" ")

    await event.ctx_api.messages.send(
        user_id=event.user_id,
        message="🔗 Создание UTM-ссылки\n\nШаг 1. Выбери источник:",
        keyboard=get_utm_source_keyboard().get_json(),
        random_id=0,
    )


@callback_payload({"admin": "utm_source"})
async def utm_source_chosen(event: MessageEvent):
    if not is_admin(event.user_id):
        return await event.show_snackbar("⛔")

    await event.show_snackbar(" ")

    source = event.payload.get("source")
    _utm_temp[event.user_id] = {"source": source}

    set_admin_mode(event.user_id, "utm_enter_content")

    labels = {
        "tg": "Telegram",
        "vk": "VK",
        "inst": "Instagram",
        "avito": "Авито",
    }

    await event.ctx_api.messages.send(
        user_id=event.user_id,
        message=f"✅ Источник: {labels.get(source, source)}\n\nШаг 2. Введи описание (латиницей):",
        keyboard=get_cancel_keyboard({"admin": "utm_menu"}).get_json(),
        random_id=0,
    )


# ==================== ПРОМОКОДЫ ====================

@callback_payload({"admin": "promo_menu"})
async def promo_menu(event: MessageEvent):
    if not is_admin(event.user_id):
        return await event.show_snackbar("⛔")

    clear_admin_mode(event.user_id)

    await event.show_snackbar(" ")

    await event.ctx_api.messages.send(
        user_id=event.user_id,
        message="🎁 Промокоды\n\nВыбери действие:",
        keyboard=get_promo_admin_keyboard().get_json(),
        random_id=0,
    )


@callback_payload({"admin": "list_promos"})
async def list_promos(event: MessageEvent):
    if not is_admin(event.user_id):
        return await event.show_snackbar("⛔")

    await event.show_snackbar(" ")

    promos = promo_db.get_all_promos()
    text = "📋 Все промокоды:\n\n" if promos else "📋 Промокодов нет."

    for promo_text, marketplace, created_at in promos:
        text += f"🏪 {marketplace}\n{promo_text}\n📅 {created_at[:10]}\n\n"

    await event.ctx_api.messages.send(
        user_id=event.user_id,
        message=text,
        keyboard=get_promo_admin_keyboard().get_json(),
        random_id=0,
    )


@callback_payload({"admin": "add_promo"})
async def add_promo(event: MessageEvent):
    if not is_admin(event.user_id):
        return await event.show_snackbar("⛔")

    await event.show_snackbar(" ")

    await event.ctx_api.messages.send(
        user_id=event.user_id,
        message="➕ Добавление промокода\n\nВыбери маркетплейс:",
        keyboard=get_promo_marketplace_keyboard().get_json(),
        random_id=0,
    )


@callback_payload({"admin": "promo_market"})
async def promo_market(event: MessageEvent):
    if not is_admin(event.user_id):
        return await event.show_snackbar("⛔")

    await event.show_snackbar(" ")

    market = event.payload.get("market")
    _promo_temp[event.user_id] = {"market": market}

    set_admin_mode(event.user_id, "promo_enter_text")

    await event.ctx_api.messages.send(
        user_id=event.user_id,
        message=f"✅ Маркетплейс: {market}\n\nВведи текст промокода:",
        keyboard=get_cancel_keyboard({"admin": "promo_menu"}).get_json(),
        random_id=0,
    )


# ==================== РОЗЫГРЫШИ ====================

@callback_payload({"admin": "giveaway_menu"})
async def giveaway_menu(event: MessageEvent):
    if not is_admin(event.user_id):
        return await event.show_snackbar("⛔")

    clear_admin_mode(event.user_id)
    await event.show_snackbar(" ")

    await event.ctx_api.messages.send(
        user_id=event.user_id,
        message="🎲 Розыгрыши\n\nВыбери действие:",
        keyboard=get_giveaway_admin_keyboard().get_json(),
        random_id=0,
    )


@callback_payload({"admin": "create_giveaway"})
async def create_giveaway(event: MessageEvent):
    if not is_admin(event.user_id):
        return await event.show_snackbar("⛔")

    await event.show_snackbar(" ")

    _giveaway_temp[event.user_id] = {}

    set_admin_mode(event.user_id, "giveaway_enter_name")

    await event.ctx_api.messages.send(
        user_id=event.user_id,
        message="➕ Создание розыгрыша\n\nШаг 1/5. Введи название:",
        keyboard=get_cancel_keyboard({"admin": "giveaway_menu"}).get_json(),
        random_id=0,
    )


@callback_payload({"admin": "giveaway_skip_desc"})
async def skip_desc(event: MessageEvent):
    if not is_admin(event.user_id):
        return

    await event.show_snackbar(" ")

    _giveaway_temp.setdefault(event.user_id, {})["desc"] = ""

    set_admin_mode(event.user_id, "giveaway_enter_prize")

    await event.ctx_api.messages.send(
        user_id=event.user_id,
        message="Шаг 3/5. Что разыгрываем? Введи приз:",
        keyboard=get_cancel_keyboard({"admin": "giveaway_menu"}).get_json(),
        random_id=0,
    )


# ==================== РАССЫЛКА ====================

@callback_payload({"admin": "mailing_menu"})
async def mailing(event: MessageEvent):
    if not is_admin(event.user_id):
        return await event.show_snackbar("⛔")

    await event.show_snackbar(" ")

    users_count = len(db.get_id())
    _mailing_temp[event.user_id] = {}

    set_admin_mode(event.user_id, "mailing_enter_text")

    await event.ctx_api.messages.send(
        user_id=event.user_id,
        message=f"📢 Рассылка\n\nПолучателей: {users_count}\n\nВведи текст:",
        keyboard=get_cancel_keyboard({"cmd": "admin"}).get_json(),
        random_id=0,
    )


@callback_payload({"admin": "mailing_confirm"})
async def mailing_confirm(event: MessageEvent):
    if not is_admin(event.user_id):
        return await event.show_snackbar("⛔")

    await event.show_snackbar("⏳ Запускаю...")

    api = event.ctx_api
    data = _mailing_temp.pop(event.user_id, {})

    clear_admin_mode(event.user_id)

    user_ids = db.get_id()
    sent = 0
    failed = 0

    for uid in user_ids:
        try:
            await api.messages.send(
                user_id=uid,
                message=data.get("text", ""),
                attachment=data.get("attach"),
                random_id=0,
            )
            sent += 1
        except Exception:
            failed += 1

    await api.messages.send(
        user_id=event.user_id,
        message=f"✅ Рассылка завершена!\n\n📤 Отправлено: {sent}\n❌ Ошибок: {failed}",
        keyboard=get_admin_keyboard().get_json(),
        random_id=0,
    )


# ==================== ОТВЕТ ПОЛЬЗОВАТЕЛЮ ====================

@callback_payload({"admin": "reply_to"})
async def reply_to(event: MessageEvent):
    if not is_admin(event.user_id):
        return await event.show_snackbar("⛔")

    await event.show_snackbar(" ")

    target = event.payload.get("user_id")
    _reply_temp[event.user_id] = {"target_user_id": target}

    set_admin_mode(event.user_id, "reply_to_user")

    await event.ctx_api.messages.send(
        user_id=event.user_id,
        message=f"✍️ Введи ответ пользователю (ID: {target}):",
        keyboard=get_cancel_keyboard({"cmd": "admin"}).get_json(),
        random_id=0,
    )


# ==================== ЭКСПОРТ ====================

@callback_payload({"admin": "export_menu"})
async def export_menu(event: MessageEvent):
    if not is_admin(event.user_id):
        return await event.show_snackbar("⛔")

    await event.show_snackbar(" ")

    kb = Keyboard(one_time=False, inline=False)

    kb.add(
        Callback("📥 Excel", payload={"admin": "export_excel"}),
        color=KeyboardButtonColor.PRIMARY,
    )

    kb.row()

    kb.add(
        Callback("🗄 Все .db файлы", payload={"admin": "export_db"}),
        color=KeyboardButtonColor.PRIMARY,
    )

    kb.row()

    kb.add(
        Callback("📊 Статистика", payload={"admin": "export_stats"}),
        color=KeyboardButtonColor.SECONDARY,
    )

    kb.add(
        Callback("🔙 Назад", payload={"cmd": "admin"}),
        color=KeyboardButtonColor.SECONDARY,
    )

    await event.ctx_api.messages.send(
        user_id=event.user_id,
        message="📊 Выгрузка данных:",
        keyboard=kb.get_json(),
        random_id=0,
    )


@callback_payload({"admin": "export_db"})
async def export_db_files(event: MessageEvent):
    if not is_admin(event.user_id):
        return await event.show_snackbar("⛔")

    await event.show_snackbar("⏳ Ищу .db файлы...")

    api = event.ctx_api
    project_dir = Path(__file__).resolve().parent

    ignored_dirs = {
        ".git",
        ".idea",
        ".vscode",
        "__pycache__",
        "venv",
        ".venv",
        "env",
        ".env",
    }

    db_files = []

    for path in project_dir.rglob("*.db"):
        if any(part in ignored_dirs for part in path.parts):
            continue

        if path.is_file():
            db_files.append(path)

    if not db_files:
        await api.messages.send(
            user_id=event.user_id,
            message="🗄 .db файлы не найдены.",
            keyboard=get_admin_keyboard().get_json(),
            random_id=0,
        )
        return

    await api.messages.send(
        user_id=event.user_id,
        message=f"🗄 Найдено .db файлов: {len(db_files)}\nНачинаю отправку...",
        random_id=0,
    )

    import aiohttp

    sent = 0
    failed = 0

    for db_path in db_files:
        try:
            upload_resp = await api.docs.get_messages_upload_server(
                peer_id=event.user_id,
                type="doc",
            )

            async with aiohttp.ClientSession() as session:
                with open(db_path, "rb") as f:
                    form = aiohttp.FormData()
                    form.add_field(
                        "file",
                        f,
                        filename=db_path.name,
                    )

                    async with session.post(upload_resp.upload_url, data=form) as resp:
                        upload_result = await resp.json()

            saved = await api.docs.save(
                file=upload_result["file"],
                title=db_path.name,
            )

            doc = saved.doc

            relative_path = db_path.relative_to(project_dir)

            await api.messages.send(
                user_id=event.user_id,
                message=f"🗄 Файл БД: {relative_path}",
                attachment=f"doc{doc.owner_id}_{doc.id}",
                random_id=0,
            )

            sent += 1

        except Exception as e:
            failed += 1
            logger.error(f"Ошибка отправки DB-файла {db_path}: {e}")

            await api.messages.send(
                user_id=event.user_id,
                message=f"❌ Не удалось отправить файл: {db_path.name}\nОшибка: {e}",
                random_id=0,
            )

    await api.messages.send(
        user_id=event.user_id,
        message=(
            f"✅ Выгрузка .db завершена!\n\n"
            f"📤 Отправлено: {sent}\n"
            f"❌ Ошибок: {failed}"
        ),
        keyboard=get_admin_keyboard().get_json(),
        random_id=0,
    )


@callback_payload({"admin": "export_stats"})
async def export_stats(event: MessageEvent):
    if not is_admin(event.user_id):
        return await event.show_snackbar("⛔")

    await event.show_snackbar(" ")

    total = len(db.get_all_users())
    utm_stats = db.get_utm_statistics()

    text = f"📊 Статистика БД\n\n👥 Всего: {total}\n\n📎 По источникам:\n"

    for source, count, *_ in utm_stats:
        text += f"• {source}: {count} чел.\n"

    await event.ctx_api.messages.send(
        user_id=event.user_id,
        message=text,
        keyboard=get_admin_keyboard().get_json(),
        random_id=0,
    )


@callback_payload({"admin": "export_excel"})
async def export_excel(event: MessageEvent):
    if not is_admin(event.user_id):
        return await event.show_snackbar("⛔")

    await event.show_snackbar("⏳ Формирую...")

    api = event.ctx_api

    try:
        filename = db.export_to_excel("users_export.xlsx")

        upload_resp = await api.docs.get_messages_upload_server(
            peer_id=event.user_id,
            type="doc",
        )

        import aiohttp

        async with aiohttp.ClientSession() as session:
            with open(filename, "rb") as f:
                form = aiohttp.FormData()
                form.add_field("file", f, filename=filename)

                async with session.post(upload_resp.upload_url, data=form) as resp:
                    upload_result = await resp.json()

        saved = await api.docs.save(
            file=upload_result["file"],
            title="users_export.xlsx",
        )

        doc = saved.doc

        await api.messages.send(
            user_id=event.user_id,
            message="📥 База пользователей:",
            attachment=f"doc{doc.owner_id}_{doc.id}",
            random_id=0,
        )

        if os.path.exists(filename):
            os.remove(filename)

    except Exception as e:
        await api.messages.send(
            user_id=event.user_id,
            message=f"❌ Ошибка: {e}",
            keyboard=get_admin_keyboard().get_json(),
            random_id=0,
        )


# ==================== ТЕКСТОВЫЕ FSM ====================

# ==================== ТЕКСТОВЫЕ ШАГИ АДМИНА ====================

@router.message(
    rules.FuncRule(
        lambda message: is_admin(message.from_id) and message.from_id in _admin_mode
    )
)
async def admin_text_router(message: Message):
    mode = _admin_mode.get(message.from_id)

    if mode == "utm_enter_content":
        await handle_utm_text(message)
        return

    if mode == "promo_enter_text":
        await handle_promo_text(message)
        return

    if mode == "giveaway_enter_name":
        await handle_giveaway_name(message)
        return

    if mode == "giveaway_enter_desc":
        await handle_giveaway_desc(message)
        return

    if mode == "giveaway_enter_prize":
        await handle_giveaway_prize(message)
        return

    if mode == "giveaway_enter_winners":
        await handle_giveaway_winners(message)
        return

    if mode == "giveaway_enter_date":
        await handle_giveaway_date(message)
        return

    if mode == "mailing_enter_text":
        await handle_mailing_text(message)
        return

    if mode == "mailing_confirm_wait":
        await message.answer(
            "Нажми кнопку подтверждения рассылки или отмены.",
            keyboard=get_mailing_confirm_keyboard(),
        )
        return

    if mode == "reply_to_user":
        await handle_reply_text(message)
        return


async def handle_utm_text(message: Message):
    content = (message.text or "").strip().replace(" ", "_")

    if not content:
        return await message.answer("❌ Введи описание для UTM-ссылки.")

    source = _utm_temp.get(message.from_id, {}).get("source", "unknown")

    link_id, full_url = utm_db.add_utm_link(
        source=source,
        content=content,
        created_by=message.from_id,
    )

    clear_admin_mode(message.from_id)
    _utm_temp.pop(message.from_id, None)

    if full_url:
        text = (
            f"✅ UTM-ссылка создана!\n\n"
            f"📎 {source}\n"
            f"📝 {content}\n\n"
            f"🔗 {full_url}"
        )
    else:
        text = "⚠️ Ссылка уже существует."

    await message.answer(
        text,
        keyboard=get_utm_menu_keyboard(),
    )


async def handle_promo_text(message: Message):
    promo_text_value = (message.text or "").strip()

    if not promo_text_value:
        return await message.answer("❌ Введи текст промокода.")

    market = _promo_temp.get(message.from_id, {}).get("market", "")

    promo_db.add_promo(
        promo_text=promo_text_value,
        marketplace=market,
    )

    clear_admin_mode(message.from_id)
    _promo_temp.pop(message.from_id, None)

    await message.answer(
        f"✅ Промокод добавлен!\n\n🏪 {market}\n📝 {promo_text_value}",
        keyboard=get_promo_admin_keyboard(),
    )


async def handle_giveaway_name(message: Message):
    name = (message.text or "").strip()

    if not name:
        return await message.answer("❌ Введи название розыгрыша.")

    _giveaway_temp.setdefault(message.from_id, {})["name"] = name
    set_admin_mode(message.from_id, "giveaway_enter_desc")

    await message.answer(
        "Шаг 2/5. Введи описание или нажми «Пропустить»:",
        keyboard=get_skip_keyboard({"admin": "giveaway_skip_desc"}),
    )


async def handle_giveaway_desc(message: Message):
    _giveaway_temp.setdefault(message.from_id, {})["desc"] = (message.text or "").strip()
    set_admin_mode(message.from_id, "giveaway_enter_prize")

    await message.answer(
        "Шаг 3/5. Введи приз:",
        keyboard=get_cancel_keyboard({"admin": "giveaway_menu"}),
    )


async def handle_giveaway_prize(message: Message):
    prize = (message.text or "").strip()

    if not prize:
        return await message.answer("❌ Введи приз.")

    _giveaway_temp.setdefault(message.from_id, {})["prize"] = prize
    set_admin_mode(message.from_id, "giveaway_enter_winners")

    await message.answer(
        "Шаг 4/5. Сколько победителей?",
        keyboard=get_cancel_keyboard({"admin": "giveaway_menu"}),
    )


async def handle_giveaway_winners(message: Message):
    try:
        winners_count = int((message.text or "").strip())
    except ValueError:
        return await message.answer("❌ Введи число.")

    if winners_count <= 0:
        return await message.answer("❌ Количество победителей должно быть больше 0.")

    _giveaway_temp.setdefault(message.from_id, {})["winners_count"] = winners_count
    set_admin_mode(message.from_id, "giveaway_enter_date")

    await message.answer(
        "Шаг 5/5. Введи дату:\n"
        "ДД.ММ.ГГГГ ЧЧ:ММ\n\n"
        "Пример: 31.12.2025 23:59",
        keyboard=get_cancel_keyboard({"admin": "giveaway_menu"}),
    )


async def handle_giveaway_date(message: Message):
    try:
        end_date = datetime.strptime((message.text or "").strip(), "%d.%m.%Y %H:%M")
    except ValueError:
        return await message.answer("❌ Неверный формат. Пример: 31.12.2025 23:59")

    data = _giveaway_temp.get(message.from_id, {})

    giveaway_id = gift_db.create_giveaway(
        name=data.get("name", ""),
        prize=data.get("prize", ""),
        winners_count=data.get("winners_count", 1),
        end_date=end_date.strftime("%Y-%m-%d %H:%M:%S"),
        description=data.get("desc", ""),
        created_by=message.from_id,
    )

    clear_admin_mode(message.from_id)
    _giveaway_temp.pop(message.from_id, None)

    await message.answer(
        f"✅ Розыгрыш создан!\n\n"
        f"🎁 {data.get('name')}\n"
        f"🏆 {data.get('prize')}\n"
        f"👥 Победителей: {data.get('winners_count')}\n"
        f"📅 До: {end_date.strftime('%d.%m.%Y %H:%M')}\n"
        f"🆔 ID: {giveaway_id}",
        keyboard=get_giveaway_admin_keyboard(),
    )


async def handle_mailing_text(message: Message):
    attach = None

    if message.attachments:
        for a in message.attachments:
            if a.photo:
                attach = f"photo{a.photo.owner_id}_{a.photo.id}"
                break

    _mailing_temp[message.from_id] = {
        "text": message.text or "",
        "attach": attach,
    }

    set_admin_mode(message.from_id, "mailing_confirm_wait")

    preview = (message.text or "")[:200]

    await message.answer(
        f"📋 Предпросмотр:\n\n"
        f"{preview}\n\n"
        f"{'📎 С фото' if attach else '📝 Без фото'}\n"
        f"👥 Получателей: {len(db.get_id())}\n\n"
        f"Отправить?",
        keyboard=get_mailing_confirm_keyboard(),
    )


async def handle_reply_text(message: Message):
    target = _reply_temp.get(message.from_id, {}).get("target_user_id")

    if not target:
        clear_admin_mode(message.from_id)
        return await message.answer(
            "❌ Пользователь для ответа не найден.",
            keyboard=get_admin_keyboard(),
        )

    attach = None

    if message.attachments:
        for a in message.attachments:
            if a.photo:
                attach = f"photo{a.photo.owner_id}_{a.photo.id}"
                break

    try:
        await message.ctx_api.messages.send(
            user_id=target,
            message=f"💬 Ответ поддержки:\n\n{message.text or ''}",
            attachment=attach,
            random_id=0,
        )

        await message.answer(
            f"✅ Ответ отправлен пользователю {target}.",
            keyboard=get_admin_keyboard(),
        )

    except Exception as e:
        await message.answer(
            f"❌ Ошибка: {e}",
            keyboard=get_admin_keyboard(),
        )

    clear_admin_mode(message.from_id)
    _reply_temp.pop(message.from_id, None)



# ==================== ПОДКЛЮЧЕНИЕ LABELER ====================

def setup_handlers(bot):
    bot.labeler.load(router)
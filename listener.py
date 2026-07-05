"""Demo listener для @se_miniapp_demo_bot.

ЦКП: при получении web_app_data от Mini App — печатать payload в консоль.
Сравнение с careers/sales (HTTP transport): здесь данные прилетают через
Telegram → Bot API getUpdates → message.web_app_data.

Запуск: .venv/bin/python listener.py
Выход: Ctrl+C.
"""

from __future__ import annotations

import asyncio
import json
import logging

from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart
from aiogram.types import (
    ChatMemberUpdated,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
    WebAppInfo,
)

TOKEN = "8502732909:AAHrw9FC4Q5AioY-ralK0X-jUNUu0_Srpx4"
MINIAPP_URL = "https://70se07.github.io/se-miniapp-test/"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("listener")

bot = Bot(token=TOKEN)
dp = Dispatcher()


def _miniapp_keyboard() -> ReplyKeyboardMarkup:
    """Reply keyboard с web_app кнопкой — единственный способ launch который
    позволяет sendData() работать (constraint Telegram SDK)."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Открыть Mini App", web_app=WebAppInfo(url=MINIAPP_URL))]
        ],
        resize_keyboard=True,
    )


@dp.message(CommandStart())
async def on_start(msg: Message) -> None:
    await msg.answer(
        "Жми кнопку «Открыть Mini App» ниже — приложение откроется в reply-keyboard "
        "контексте, где sendData() работает.",
        reply_markup=_miniapp_keyboard(),
    )


@dp.my_chat_member()
async def on_chat_member_update(event: ChatMemberUpdated) -> None:
    """Юзер впервые открыл бота / Mini App — Telegram создаёт chat + service
    message «вы разрешили боту писать вам». Используем этот momentum, чтобы
    proactively выслать reply keyboard, не требуя от юзера печатать /start.
    """
    new_status = event.new_chat_member.status
    old_status = event.old_chat_member.status if event.old_chat_member else None
    if new_status == "member" and old_status != "member":
        await bot.send_message(
            chat_id=event.chat.id,
            text="Готов. Жми кнопку «Открыть Mini App» ниже — там sendData() работает.",
            reply_markup=_miniapp_keyboard(),
        )


@dp.message()
async def on_message(msg: Message) -> None:
    user = msg.from_user
    user_label = f"{user.full_name} (@{user.username or '?'}, id={user.id})" if user else "unknown"

    if msg.web_app_data is not None:
        # Telegram transport — данные через sendData()
        log.info("─" * 60)
        log.info("WEB_APP_DATA получено")
        log.info("  От:     %s", user_label)
        log.info("  Кнопка: %r", msg.web_app_data.button_text)
        log.info("  Raw:    %s", msg.web_app_data.data)
        # Попытка parse как JSON для красивого вывода
        try:
            parsed = json.loads(msg.web_app_data.data)
            log.info("  JSON:   %s", json.dumps(parsed, ensure_ascii=False, indent=2))
        except (ValueError, TypeError):
            log.info("  (не JSON)")
        log.info("─" * 60)
        # Подтверждаем кандидату в чат + убираем reply keyboard
        await msg.answer(
            "Готово, данные получены ботом (Telegram transport).",
            reply_markup=ReplyKeyboardRemove(),
        )
    elif msg.text:
        log.info("text from %s: %r", user_label, msg.text)
    else:
        log.info("non-text message from %s (type=%s)", user_label, type(msg).__name__)


async def main() -> None:
    me = await bot.get_me()
    log.info("Listener для @%s (id=%s) запущен", me.username, me.id)
    log.info("Открой Mini App: t.me/se_miniapp_demo_bot/demo")
    log.info("Жду web_app_data… Ctrl+C для выхода.")
    await dp.start_polling(bot, drop_pending_updates=True)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        log.info("Stopped.")

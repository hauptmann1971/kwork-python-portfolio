"""
Lead Bot — Telegram bot for collecting leads (aiogram 3).
Demo mode without token: run landing only.
"""

from __future__ import annotations

import asyncio
import csv
import os
from datetime import datetime, timezone
from pathlib import Path

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    BufferedInputFile,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)

BASE = Path(__file__).resolve().parent
LEADS_CSV = BASE / "leads.csv"
TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_ID = os.getenv("ADMIN_ID", "").strip()


class LeadForm(StatesGroup):
    name = State()
    phone = State()
    comment = State()


def main_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Оставить заявку")],
            [KeyboardButton(text="Услуги"), KeyboardButton(text="FAQ")],
        ],
        resize_keyboard=True,
    )


def ensure_csv() -> None:
    if not LEADS_CSV.exists():
        with LEADS_CSV.open("w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(["ts", "user_id", "username", "name", "phone", "comment"])


def save_lead(user_id: int, username: str | None, name: str, phone: str, comment: str) -> None:
    ensure_csv()
    with LEADS_CSV.open("a", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow(
            [
                datetime.now(timezone.utc).isoformat(),
                user_id,
                username or "",
                name,
                phone,
                comment,
            ]
        )


async def main() -> None:
    if not TOKEN:
        raise SystemExit(
            "Задай BOT_TOKEN (и опционально ADMIN_ID). Пример:\n"
            "  set BOT_TOKEN=123:ABC\n"
            "  set ADMIN_ID=111222333\n"
            "  python bot.py"
        )

    bot = Bot(TOKEN)
    dp = Dispatcher()

    @dp.message(CommandStart())
    async def start(message: Message, state: FSMContext) -> None:
        await state.clear()
        await message.answer(
            "Привет! Я демо-бот для портфолио.\n"
            "Могу принять заявку и отправить её админу.\n\n"
            "Нажмите «Оставить заявку» или выберите пункт меню.",
            reply_markup=main_kb(),
        )

    @dp.message(F.text == "Услуги")
    async def services(message: Message) -> None:
        await message.answer(
            "Услуги (демо):\n"
            "• Telegram-боты под ключ\n"
            "• Парсинг сайтов в Excel\n"
            "• Автоматизация Google Sheets\n\n"
            "Напишите «Оставить заявку» — отвечу в течение дня."
        )

    @dp.message(F.text == "FAQ")
    async def faq(message: Message) -> None:
        await message.answer(
            "FAQ\n"
            "Q: Сколько делается бот?\nA: Обычно 2–5 дней.\n\n"
            "Q: Нужен ли сервер?\nA: Можно на VPS или бесплатном хостинге.\n\n"
            "Q: Отдаёте код?\nA: Да, вместе с инструкцией."
        )

    @dp.message(F.text == "Оставить заявку")
    async def lead_start(message: Message, state: FSMContext) -> None:
        await state.set_state(LeadForm.name)
        await message.answer("Как вас зовут?", reply_markup=ReplyKeyboardRemove())

    @dp.message(LeadForm.name)
    async def lead_name(message: Message, state: FSMContext) -> None:
        await state.update_data(name=(message.text or "").strip())
        await state.set_state(LeadForm.phone)
        await message.answer("Телефон или @username для связи:")

    @dp.message(LeadForm.phone)
    async def lead_phone(message: Message, state: FSMContext) -> None:
        await state.update_data(phone=(message.text or "").strip())
        await state.set_state(LeadForm.comment)
        await message.answer("Коротко опишите задачу:")

    @dp.message(LeadForm.comment)
    async def lead_comment(message: Message, state: FSMContext) -> None:
        data = await state.get_data()
        comment = (message.text or "").strip()
        name = data.get("name", "")
        phone = data.get("phone", "")
        user = message.from_user
        save_lead(user.id if user else 0, user.username if user else None, name, phone, comment)
        await state.clear()
        await message.answer(
            "Заявка принята. Спасибо!\nАдмин получит уведомление.",
            reply_markup=main_kb(),
        )
        if ADMIN_ID:
            text = (
                "Новая заявка\n"
                f"Имя: {name}\n"
                f"Контакт: {phone}\n"
                f"Задача: {comment}\n"
                f"От: @{user.username if user and user.username else '—'} ({user.id if user else '—'})"
            )
            try:
                await bot.send_message(int(ADMIN_ID), text)
            except Exception:
                pass

    @dp.message(Command("export"))
    async def export_cmd(message: Message) -> None:
        if not ADMIN_ID or not message.from_user or str(message.from_user.id) != ADMIN_ID:
            await message.answer("Команда только для админа.")
            return
        ensure_csv()
        data = LEADS_CSV.read_bytes()
        await message.answer_document(
            document=BufferedInputFile(data, filename="leads.csv"),
            caption="Выгрузка заявок (CSV)",
        )

    print("Lead Bot started")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())

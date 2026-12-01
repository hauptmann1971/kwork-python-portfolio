"""
AI FAQ Assistant — portfolio demo.
Uses OpenAI if OPENAI_API_KEY is set; otherwise a local FAQ matcher.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field

BASE = Path(__file__).resolve().parent
app = FastAPI(title="AI FAQ Assistant")
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")
templates = Jinja2Templates(directory=str(BASE / "templates"))

FAQ = [
    {
        "q": "сколько стоит бот",
        "a": "Простой Telegram-бот обычно от 1 500–4 000 ₽ на старте портфолио, типовой бизнес-бот 4–8 000 ₽, с админкой и деплоем — 8–15 000 ₽.",
    },
    {
        "q": "сроки",
        "a": "Простая задача — 1–3 дня, бот с несколькими сценариями — 3–7 дней. Точный срок после короткого ТЗ.",
    },
    {
        "q": "нужен сервер",
        "a": "Да, боту нужен хостинг (VPS или облако). Могу помочь с деплоем или отдать инструкцию под ваш сервер.",
    },
    {
        "q": "парсинг",
        "a": "Парсю витрины и каталоги в Excel/CSV/Google Sheets. Сложность зависит от защиты сайта и объёма страниц.",
    },
    {
        "q": "исходный код",
        "a": "Да, отдаю код и README. 7 дней правок после сдачи включены в базовые пакеты.",
    },
]


class ChatIn(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)


def local_answer(message: str) -> tuple[str, str]:
    text = message.lower()
    best = None
    best_score = 0
    for item in FAQ:
        keys = item["q"].split()
        score = sum(1 for k in keys if k in text)
        if score > best_score:
            best_score = score
            best = item
    if best and best_score > 0:
        return best["a"], "local-faq"
    return (
        "Могу ответить про стоимость, сроки, сервер, парсинг и передачу кода. "
        "Спросите, например: «Сколько стоит бот?» или «Какие сроки?»",
        "local-faq",
    )


async def openai_answer(message: str) -> tuple[str, str] | None:
    key = os.getenv("OPENAI_API_KEY", "").strip()
    if not key:
        return None
    try:
        from openai import OpenAI

        client = OpenAI(api_key=key)
        system = (
            "Ты ассистент Python-фрилансера. Отвечай кратко по-русски про ботов, "
            "парсинг и автоматизацию. Не выдумывай цены вне разумного диапазона."
        )
        r = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": message},
            ],
            temperature=0.4,
            max_tokens=300,
        )
        content = (r.choices[0].message.content or "").strip()
        return content, "openai"
    except Exception:
        return None


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(
        request, "index.html", {"root_path": request.scope.get("root_path", "")}
    )


@app.post("/api/chat")
async def chat(body: ChatIn):
    cleaned = re.sub(r"\s+", " ", body.message).strip()
    llm = await openai_answer(cleaned)
    if llm:
        answer, mode = llm
    else:
        answer, mode = local_answer(cleaned)
    return {"answer": answer, "mode": mode}


@app.get("/health")
async def health():
    return {"ok": True, "openai": bool(os.getenv("OPENAI_API_KEY"))}

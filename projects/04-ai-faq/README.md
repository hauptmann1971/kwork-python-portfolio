# ReplyLab — AI FAQ Assistant

Веб-чат для портфолио. Без ключа работает на локальном FAQ; с ключом — OpenAI.

## Запуск

```bash
cd projects/04-ai-faq
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app:app --reload --port 8002
```

Опционально:

```bash
set OPENAI_API_KEY=sk-...
```

http://127.0.0.1:8002

## Для Kwork

Отдельный кворк «AI-бот / FAQ на базе GPT» от 5 000 ₽ после первых отзывов по обычным ботам.

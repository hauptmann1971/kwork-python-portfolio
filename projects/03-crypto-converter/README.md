# RateDesk — Crypto Converter

Демо FastAPI-приложения для портфолио: конвертер криптовалют + HTML-витрина + JSON API.

## Запуск

```bash
cd projects/03-crypto-converter
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Открой http://127.0.0.1:8000

## API

- `GET /api/prices` — курсы
- `GET /api/convert?amount=1&from=bitcoin&to=rub`

Курсы: CoinGecko (без ключа). При офлайне — демо-fallback.

## Деплой (бесплатно)

Render / Railway / Fly.io: start command  
`uvicorn app.main:app --host 0.0.0.0 --port $PORT`

## Для Kwork

Скриншот главной + ссылка на live URL в кворк «бэкенд / API» или в портфолио профиля.

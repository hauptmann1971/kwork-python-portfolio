![Python под ключ: боты, парсинг, автоматизация](docs/kwork-profile-header-light.png)

# Python-портфолио: Telegram-боты, парсинг, автоматизация

Демо-проекты, которые запускаются одной командой и деплоятся на Render.
Стек: Python 3.11+, aiogram 3, FastAPI, BeautifulSoup/httpx, PySide6.

## Кейсы

| Проект | Что это | Стек | Демо |
|---|---|---|---|
| **Crypto-currency-converter** | Конвертер криптовалют: Telegram-бот и десктоп на одной логике | aiogram 3, PySide6, CoinGecko API | [бот](https://t.me/romanov_crypto_currency_bot) · [код](https://github.com/hauptmann1971/Crypto-currency-converter) |
| **B2B Contact Miner** | Сбор B2B-контактов: SERP → обход страниц → база + веб-кабинет | Flask, MySQL, Playwright, Nginx, Supervisor | [код](https://github.com/hauptmann1971/b2b-contact-miner) · кабинет — доступ по запросу |

<p>
  <img src="docs/screenshot_bot.jpg" alt="Telegram-бот: меню и кнопки" width="220">
  <img src="docs/screenshot_bot_top.jpg" alt="Топ-100 монет по капитализации с ценами" width="220">
  <img src="docs/screenshot_bot_rate.jpg" alt="Ответ бота: курс BTC к RUB" width="220">
</p>
<p>
  <img src="docs/screenshot_desktop.png" alt="Десктоп на PySide6: поиск по 17 000+ монет" width="420">
</p>

## Живые демо

Открываются сразу, без регистрации и без ожидания:

| Демо | Ссылка |
|---|---|
| Парсер каталога с пагинацией и выгрузкой в Excel | http://45.82.13.184/parser/ |
| Конвертер криптовалют (курсы CoinGecko, JSON API) | http://45.82.13.184/crypto/ |
| AI-ассистент по базе знаний | http://45.82.13.184/faq/ |
| Всё вместе | http://45.82.13.184/ |

## Демо-проекты в репозитории

| # | Папка | Что показывает | Порт при локальном запуске |
|---|---|---|---|
| 1 | `projects/01-lead-bot` | Telegram-бот приёма заявок: FSM-форма, уведомление админу, выгрузка в CSV + лендинг | — |
| 2 | `projects/02-price-monitor` | Парсер каталога: обход пагинации, повторы с backoff, дашборд и выгрузка в Excel/CSV | 8001 |
| 3 | `projects/03-crypto-converter` | FastAPI: витрина курсов + `/api/convert` (фиат и крипта), кеш и офлайн-fallback | 8000 |
| 4 | `projects/04-ai-faq` | Чат-ассистент по FAQ: OpenAI при наличии ключа, иначе локальный матчер | 8002 |

Все четыре работают без внешних ключей. Подробности запуска — в README внутри каждой папки.

## Быстрый старт

```bash
cd projects/03-crypto-converter
python -m venv .venv
.venv\Scripts\activate          # Windows;  source .venv/bin/activate — Linux/macOS
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Остальные проекты:

```bash
# 02 — парсер цен
cd projects/02-price-monitor && uvicorn app:app --reload --port 8001

# 04 — AI FAQ
cd projects/04-ai-faq && uvicorn app:app --reload --port 8002

# 01 — бот заявок (нужен токен от @BotFather)
cd projects/01-lead-bot
set BOT_TOKEN=123:ABC
set ADMIN_ID=111222333
python bot.py
```

## Деплой

Демо развёрнуты на VPS за nginx: три systemd-сервиса, наружу открыт только 80-й порт.
Подробности, команды обновления и диагностика — в [`docs/PUBLISH.md`](docs/PUBLISH.md).

Как альтернатива в корне лежит `render.yaml` — blueprint на те же три сервиса для
Render (**New → Blueprint**). Free-план засыпает через 15 минут, поэтому для ссылок
в кворках используется VPS.

## Структура

```
projects/          # 4 демо-проекта, каждый самодостаточен
docs/              # скриншоты, гайд по деплою
render.yaml        # blueprint для Render
```

## Проверка работоспособности

```bash
# каждый сервис отвечает на /health
curl http://127.0.0.1:8000/health   # {"ok":true}
curl http://127.0.0.1:8001/health   # {"ok":true}
curl http://127.0.0.1:8002/health   # {"ok":true,"openai":false}
```

# LeadFlow — Telegram Lead Bot

Демо-бот для портфолио: заявки → админ + CSV.

## Запуск бота

1. Создай бота в [@BotFather](https://t.me/BotFather), получи токен.
2. Узнай свой Telegram ID (например через `@userinfobot`).
3. Запуск:

```bash
cd projects/01-lead-bot
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
set BOT_TOKEN=123:ABC
set ADMIN_ID=111222333
python bot.py
```

4. В `site/config.js` укажи username бота.
5. Лендинг можно открыть как статику или залить на GitHub Pages / Cloudflare Pages / Netlify.

```bash
# локальный просмотр лендинга
cd site
python -m http.server 5500
```

## Для Kwork

- Ссылка на лендинг + `@бот` в описании кворка
- 30–60 сек видео: заявка → сообщение админу

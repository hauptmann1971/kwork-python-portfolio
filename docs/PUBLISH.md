# Публикация демо-сайтов

## Render (FastAPI) — автоматически

В корне репозитория лежит `render.yaml` с тремя сервисами: `kwork-crypto-converter`,
`kwork-price-monitor`, `kwork-ai-faq`. Каждому задан свой `rootDir`, поэтому
монорепозиторий разворачивается без ручной настройки.

1. Запушьте репозиторий на GitHub.
2. Render → **New → Blueprint** → выберите репозиторий → **Apply**.
3. Render создаст три веб-сервиса на free-плане. Первый деплой — 3–5 минут.
4. Скопируйте выданные URL вида `https://<name>.onrender.com`.

Локальный адрес `*/health` проверяется и на проде:

```bash
curl https://kwork-crypto-converter.onrender.com/health
```

### Если создаёте сервис вручную

| Проект | Root Directory | Start Command |
|---|---|---|
| 02 Price Monitor | `projects/02-price-monitor` | `uvicorn app:app --host 0.0.0.0 --port $PORT` |
| 03 Crypto Converter | `projects/03-crypto-converter` | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| 04 AI FAQ | `projects/04-ai-faq` | `uvicorn app:app --host 0.0.0.0 --port $PORT` |

Команда сборки для всех трёх: `pip install -r requirements.txt`.

## Cloudflare Pages / GitHub Pages (лендинг 01-lead-bot)

Лендинг — статика, сервер не нужен.

1. Корень публикации: `projects/01-lead-bot/site`
2. Build command: пустой
3. **Перед публикацией** впишите username бота в `site/config.js`:

   ```js
   window.LEADFLOW_BOT = "your_bot";   // без @
   ```

   Если оставить `YourBotUsername`, кнопка на лендинге будет вести в никуда.

## Ограничения free-плана Render

- Сервис засыпает после ~15 минут без запросов. Первый запрос после сна — до 50 секунд.
  Для показа заказчику это нормально, но предупредите: «открывается с задержкой».
- Диск эфемерный: `history.csv` (02) и `leads.csv` (01) не переживут редеплой.
  Для демо это неважно; для реальных задач нужна БД или постоянный диск.

## Чеклист перед публикацией ссылок

- [ ] Все три `/health` отвечают `200`
- [ ] Демо открывается с телефона, вёрстка не разъезжается
- [ ] Скриншоты 1280px+ без посторонних окон и личных данных в кадре
- [ ] На лендинге бота вписан реальный username в `site/config.js`
- [ ] В кадр не попали токены, `.env` и логины

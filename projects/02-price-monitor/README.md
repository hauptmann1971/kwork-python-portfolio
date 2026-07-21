# Watchlist — Price Monitor

Демо парсера: HTML-каталог → дашборд цен + история в CSV.

## Запуск

```bash
cd projects/02-price-monitor
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app:app --reload --port 8001
```

http://127.0.0.1:8001

Парсит локальный `sample_shop.html` (безопасное демо без чужих сайтов).
Для реального URL — расширьте `load_products(source_url=...)`.

## Для Kwork

Скрин таблицы + короткое видео «было HTML → стала таблица».  
В заказах меняете CSS-селекторы под сайт клиента.

"""Price Monitor — демо парсера: каталог → дашборд → Excel/CSV.

Что показывает: обход пагинации, повторы с backoff, вежливые задержки,
кеш результатов и выгрузку в файл, который заказчик открывает в Excel.
"""

from __future__ import annotations

import csv
import io
import os
import time
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from scraper import DEFAULT_URL, Product, ScrapeStats, scrape

BASE = Path(__file__).resolve().parent
HISTORY = BASE / "history.csv"

SCRAPE_URL = os.getenv("SCRAPE_URL", DEFAULT_URL)
MAX_PAGES = int(os.getenv("MAX_PAGES", "3"))
DELAY = float(os.getenv("DELAY", "0.6"))
CACHE_TTL = int(os.getenv("CACHE_TTL", "300"))

app = FastAPI(title="Price Monitor", version="2.0.0")
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")
templates = Jinja2Templates(directory=str(BASE / "templates"))

_cache: dict = {"ts": 0.0, "products": [], "stats": None}


def _age() -> int:
    return int(time.time() - _cache["ts"]) if _cache["ts"] else -1


async def get_data(force: bool = False) -> tuple[list[Product], ScrapeStats]:
    """Кеш на CACHE_TTL секунд: дашборд не дёргает чужой сайт на каждый F5."""
    fresh = _cache["ts"] and (time.time() - _cache["ts"]) < CACHE_TTL
    if fresh and not force and _cache["products"]:
        return _cache["products"], _cache["stats"]

    products, stats = await scrape(url=SCRAPE_URL, max_pages=MAX_PAGES, delay=DELAY)
    _cache.update(ts=time.time(), products=products, stats=stats)
    append_history(products)
    return products, stats


def append_history(products: list[Product]) -> None:
    new_file = not HISTORY.exists()
    with HISTORY.open("a", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        if new_file:
            writer.writerow(["ts", "name", "price", "currency", "rating", "url"])
        ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
        for p in products:
            writer.writerow([ts, p.name, p.price, p.currency, p.rating, p.url])


def build_excel(products: list[Product], stats: ScrapeStats) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Товары"

    headers = ["№", "Товар", "Цена", "Валюта", "Рейтинг", "Наличие", "Ссылка"]
    ws.append(headers)
    head_fill = PatternFill("solid", fgColor="1F4E5F")
    for col in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = head_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for idx, p in enumerate(products, start=1):
        ws.append([idx, p.name, p.price, p.currency, p.rating, p.availability, p.url])
        ws.cell(row=idx + 1, column=3).number_format = '#,##0.00'

    widths = [6, 46, 12, 9, 10, 16, 58]
    for i, width in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = width
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{len(products) + 1}"

    meta = wb.create_sheet("Метаданные")
    meta.append(["Параметр", "Значение"])
    meta["A1"].font = Font(bold=True)
    meta["B1"].font = Font(bold=True)
    rows = [
        ("Источник", stats.source),
        ("Страниц обойдено", stats.pages_fetched),
        ("HTTP-запросов", stats.requests),
        ("Повторов после ошибок", stats.retries),
        ("Время, сек", stats.elapsed),
        ("Позиций", len(products)),
        ("Выгружено", datetime.now().strftime("%d.%m.%Y %H:%M")),
    ]
    if stats.note:
        rows.append(("Примечание", stats.note))
    for row in rows:
        meta.append(list(row))
    meta.column_dimensions["A"].width = 26
    meta.column_dimensions["B"].width = 70

    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


def build_csv(products: list[Product]) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";")
    writer.writerow(["№", "Товар", "Цена", "Валюта", "Рейтинг", "Наличие", "Ссылка"])
    for idx, p in enumerate(products, start=1):
        writer.writerow([idx, p.name, p.price, p.currency, p.rating, p.availability, p.url])
    # BOM, чтобы Excel открыл кириллицу без пляски с кодировками
    return ("\ufeff" + buffer.getvalue()).encode("utf-8")


@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    products, stats = await get_data()
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "products": products,
            "stats": stats,
            "root_path": request.scope.get("root_path", ""),
            "count": len(products),
            "scraped_at": datetime.fromtimestamp(_cache["ts"]).strftime("%d.%m.%Y %H:%M:%S"),
            "cache_age": _age(),
            "cache_ttl": CACHE_TTL,
        },
    )


@app.post("/refresh")
async def refresh_page():
    """Кнопка «Обновить» в дашборде: пересобирает данные и возвращает на страницу."""
    await get_data(force=True)
    return RedirectResponse("/", status_code=303)


@app.post("/api/refresh")
async def refresh():
    products, stats = await get_data(force=True)
    return {"count": len(products), "stats": stats.as_dict()}


@app.get("/api/products")
async def api_products():
    products, stats = await get_data()
    return {
        "items": [asdict(p) for p in products],
        "count": len(products),
        "stats": stats.as_dict(),
    }


@app.get("/api/export.xlsx")
async def export_xlsx():
    products, stats = await get_data()
    payload = build_excel(products, stats)
    filename = f"products-{datetime.now().strftime('%Y%m%d-%H%M')}.xlsx"
    return Response(
        content=payload,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/api/export.csv")
async def export_csv():
    products, _ = await get_data()
    filename = f"products-{datetime.now().strftime('%Y%m%d-%H%M')}.csv"
    return Response(
        content=build_csv(products),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/health")
async def health():
    return {"ok": True, "cached": bool(_cache["products"]), "count": len(_cache["products"])}

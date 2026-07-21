"""
Price Monitor — demo parser + dashboard.
Parses a local HTML fixture (or optional URL) and serves a FastAPI dashboard.
"""

from __future__ import annotations

import csv
import re
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

import httpx
from bs4 import BeautifulSoup
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

BASE = Path(__file__).resolve().parent
FIXTURE = BASE / "sample_shop.html"
HISTORY = BASE / "history.csv"

app = FastAPI(title="Price Monitor")
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")
templates = Jinja2Templates(directory=str(BASE / "templates"))


@dataclass
class Product:
    name: str
    price: float
    currency: str
    url: str


def parse_html(html: str, base_url: str = "") -> list[Product]:
    soup = BeautifulSoup(html, "html.parser")
    products: list[Product] = []
    for card in soup.select("[data-product]"):
        name_el = card.select_one(".name")
        price_el = card.select_one(".price")
        link_el = card.select_one("a")
        if not name_el or not price_el:
            continue
        raw = price_el.get_text(" ", strip=True)
        num = re.sub(r"[^\d.,]", "", raw).replace(",", ".")
        try:
            price = float(num)
        except ValueError:
            continue
        currency = "RUB" if "₽" in raw or "руб" in raw.lower() else "USD"
        href = link_el.get("href") if link_el else ""
        products.append(
            Product(
                name=name_el.get_text(strip=True),
                price=price,
                currency=currency,
                url=f"{base_url}{href}" if href and not str(href).startswith("http") else str(href or ""),
            )
        )
    return products


async def load_products(source_url: str | None = None) -> list[Product]:
    if source_url:
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
            r = await client.get(source_url, headers={"User-Agent": "PriceMonitorDemo/1.0"})
            r.raise_for_status()
            return parse_html(r.text, source_url)
    return parse_html(FIXTURE.read_text(encoding="utf-8"))


def append_history(products: list[Product]) -> None:
    new_file = not HISTORY.exists()
    with HISTORY.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new_file:
            w.writerow(["ts", "name", "price", "currency"])
        ts = datetime.now(timezone.utc).isoformat()
        for p in products:
            w.writerow([ts, p.name, p.price, p.currency])


@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    products = await load_products()
    append_history(products)
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "products": products,
            "scraped_at": datetime.now().strftime("%d.%m.%Y %H:%M"),
            "count": len(products),
        },
    )


@app.get("/api/products")
async def api_products():
    products = await load_products()
    return {"items": [asdict(p) for p in products], "ts": time.time()}


@app.get("/health")
async def health():
    return {"ok": True}

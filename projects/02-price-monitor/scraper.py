"""Парсер каталога: обход пагинации, повторы с backoff, вежливые задержки.

Демо работает на books.toscrape.com — публичном полигоне, специально
предназначенном для обучения парсингу. Если сети нет, берётся локальная
фикстура sample_shop.html, чтобы демо не падало на защищённой сети.
"""

from __future__ import annotations

import asyncio
import random
import re
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from urllib.parse import urljoin

import httpx
from bs4 import BeautifulSoup

BASE_DIR = Path(__file__).resolve().parent
FIXTURE = BASE_DIR / "sample_shop.html"

DEFAULT_URL = "https://books.toscrape.com/catalogue/page-1.html"
HEADERS = {
    "User-Agent": "PriceMonitorDemo/2.0 (+portfolio demo; polite scraper)",
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Language": "en-US,en;q=0.9,ru;q=0.8",
}
RETRY_STATUS = {429, 500, 502, 503, 504}
CURRENCY_BY_SYMBOL = {"£": "GBP", "$": "USD", "€": "EUR", "₽": "RUB", "₴": "UAH"}
RATING_WORDS = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}


@dataclass
class Product:
    name: str
    price: float
    currency: str
    rating: int
    availability: str
    url: str


@dataclass
class ScrapeStats:
    source: str = ""
    pages_fetched: int = 0
    requests: int = 0
    retries: int = 0
    elapsed: float = 0.0
    note: str = ""

    def as_dict(self) -> dict:
        return asdict(self)


def parse_price(raw: str) -> tuple[float, str]:
    """'£51.77' -> (51.77, 'GBP'); '4 990 ₽' -> (4990.0, 'RUB')."""
    currency = ""
    for symbol, code in CURRENCY_BY_SYMBOL.items():
        if symbol in raw:
            currency = code
            break
    text = re.sub(r"[^\d.,]", "", raw)
    if not text:
        return 0.0, currency
    if "," in text and "." in text:
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
    elif "," in text:
        if len(text.split(",")[-1]) == 3:
            text = text.replace(",", "")
        else:
            text = text.replace(",", ".")
    return float(text), currency


def parse_rating(tag) -> int:
    """Класс 'star-rating Three' -> 3. Нет класса -> 0."""
    if tag is None:
        return 0
    for cls in tag.get("class", []):
        if cls in RATING_WORDS:
            return RATING_WORDS[cls]
    return 0


class Fetcher:
    """GET с повторами: экспоненциальный backoff, учёт Retry-After."""

    def __init__(self, client: httpx.AsyncClient, retries: int = 2) -> None:
        self.client = client
        self.retries = retries
        self.requests = 0
        self.retried = 0

    async def get(self, url: str) -> str:
        last_error: Exception | None = None
        for attempt in range(self.retries + 1):
            if attempt:
                wait = min(0.5 * (2 ** attempt), 8.0) + random.uniform(0, 0.3)
                await asyncio.sleep(wait)
                self.retried += 1
            try:
                self.requests += 1
                resp = await self.client.get(url, headers=HEADERS)
                if resp.status_code in RETRY_STATUS:
                    retry_after = resp.headers.get("Retry-After", "")
                    if retry_after.isdigit() and int(retry_after) <= 10:
                        await asyncio.sleep(int(retry_after))
                    last_error = httpx.HTTPStatusError(
                        f"status {resp.status_code}", request=resp.request, response=resp
                    )
                    continue
                resp.raise_for_status()
                return resp.text
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                last_error = exc
        raise last_error or RuntimeError("не удалось получить страницу")


def parse_catalog(html: str, page_url: str) -> list[Product]:
    """Разбор страницы каталога books.toscrape.com."""
    soup = BeautifulSoup(html, "html.parser")
    items: list[Product] = []
    for card in soup.select("article.product_pod"):
        link = card.select_one("h3 a")
        price_el = card.select_one(".price_color")
        if not link or not price_el:
            continue
        price, currency = parse_price(price_el.get_text(" ", strip=True))
        avail_el = card.select_one(".availability")
        items.append(
            Product(
                name=(link.get("title") or link.get_text(strip=True)).strip(),
                price=price,
                currency=currency,
                rating=parse_rating(card.select_one(".star-rating")),
                availability=avail_el.get_text(" ", strip=True) if avail_el else "",
                url=urljoin(page_url, link.get("href", "")),
            )
        )
    return items


def parse_fixture(html: str, page_url: str = "") -> list[Product]:
    """Резервный разбор локальной фикстуры."""
    soup = BeautifulSoup(html, "html.parser")
    items: list[Product] = []
    for card in soup.select("[data-product]"):
        name_el = card.select_one(".name")
        price_el = card.select_one(".price")
        if not name_el or not price_el:
            continue
        price, currency = parse_price(price_el.get_text(" ", strip=True))
        href = (card.select_one("a") or {}).get("href", "") if card.select_one("a") else ""
        items.append(
            Product(
                name=name_el.get_text(strip=True),
                price=price,
                currency=currency or "RUB",
                rating=0,
                availability="",
                url=urljoin(page_url, href) if href else "",
            )
        )
    return items


async def scrape(
    url: str = DEFAULT_URL,
    max_pages: int = 3,
    delay: float = 0.6,
    timeout: float = 20.0,
) -> tuple[list[Product], ScrapeStats]:
    """Обходит до max_pages страниц, склеивает карточки, считает статистику."""
    started = time.perf_counter()
    stats = ScrapeStats(source=url)
    products: list[Product] = []
    seen: set[str] = set()

    try:
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
            fetcher = Fetcher(client, retries=2)
            next_url: str | None = url
            page = 0

            while next_url and page < max_pages:
                page += 1
                html = await fetcher.get(next_url)
                stats.pages_fetched = page
                for item in parse_catalog(html, next_url):
                    key = item.url or item.name
                    if key in seen:
                        continue
                    seen.add(key)
                    products.append(item)

                soup = BeautifulSoup(html, "html.parser")
                link = soup.select_one("li.next a[href]")
                next_url = urljoin(next_url, link["href"]) if link else None
                if next_url and page < max_pages:
                    await asyncio.sleep(delay)

            stats.requests = fetcher.requests
            stats.retries = fetcher.retried
            stats.elapsed = round(time.perf_counter() - started, 2)
            if not products:
                raise ValueError("страницы получены, но карточки не найдены")
            return products, stats

    except Exception as exc:  # сеть недоступна или сайт изменился
        items = parse_fixture(FIXTURE.read_text(encoding="utf-8"))
        stats.pages_fetched = 1
        stats.elapsed = round(time.perf_counter() - started, 2)
        stats.note = f"сайт недоступен ({type(exc).__name__}), показана локальная фикстура"
        products = items
        return products, stats

"""
Crypto Converter — FastAPI demo for portfolio.
Live rates via CoinGecko (no API key). Fallback mock if offline.
"""

from __future__ import annotations

import time
from typing import Any

import httpx
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
app = FastAPI(title="Crypto Converter", version="1.0.0")
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")
templates = Jinja2Templates(directory=str(BASE / "templates"))

# id -> (symbol, name)
COINS = {
    "bitcoin": ("BTC", "Bitcoin"),
    "ethereum": ("ETH", "Ethereum"),
    "tether": ("USDT", "Tether"),
    "solana": ("SOL", "Solana"),
    "toncoin": ("TON", "Toncoin"),
    "binancecoin": ("BNB", "BNB"),
}

FIATS = ["usd", "rub", "eur"]

_cache: dict[str, Any] = {"ts": 0.0, "data": {}}
CACHE_TTL = 60


async def fetch_prices() -> dict[str, dict[str, float]]:
    now = time.time()
    if _cache["data"] and now - _cache["ts"] < CACHE_TTL:
        return _cache["data"]

    ids = ",".join(COINS.keys())
    vs = ",".join(FIATS)
    url = "https://api.coingecko.com/api/v3/simple/price"
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            r = await client.get(url, params={"ids": ids, "vs_currencies": vs})
            r.raise_for_status()
            data = r.json()
            _cache["ts"] = now
            _cache["data"] = data
            return data
    except Exception:
        if _cache["data"]:
            return _cache["data"]
        # offline demo fallback
        return {
            "bitcoin": {"usd": 65000, "rub": 6000000, "eur": 60000},
            "ethereum": {"usd": 3500, "rub": 320000, "eur": 3200},
            "tether": {"usd": 1, "rub": 92, "eur": 0.92},
            "solana": {"usd": 150, "rub": 13800, "eur": 138},
            "toncoin": {"usd": 5.5, "rub": 506, "eur": 5.1},
            "binancecoin": {"usd": 580, "rub": 53400, "eur": 535},
        }


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    prices = await fetch_prices()
    cards = []
    for cid, (sym, name) in COINS.items():
        p = prices.get(cid, {})
        cards.append(
            {
                "id": cid,
                "symbol": sym,
                "name": name,
                "usd": p.get("usd"),
                "rub": p.get("rub"),
            }
        )
    return templates.TemplateResponse(
        request,
        "index.html",
        {"cards": cards, "coins": COINS, "fiats": FIATS,
         "root_path": request.scope.get("root_path", "")},
    )


@app.get("/api/prices")
async def api_prices():
    return await fetch_prices()


@app.get("/api/convert")
async def api_convert(
    amount: float = Query(..., gt=0),
    from_coin: str = Query(..., alias="from"),
    to: str = Query("usd"),
):
    from_coin = from_coin.lower()
    to = to.lower()
    if from_coin not in COINS:
        raise HTTPException(400, f"Unknown coin. Use: {', '.join(COINS)}")
    if to not in FIATS and to not in COINS:
        raise HTTPException(400, f"Unknown target. Fiat: {FIATS} or coin id")

    prices = await fetch_prices()
    src = prices.get(from_coin) or {}
    if "usd" not in src:
        raise HTTPException(502, "Price unavailable")

    amount_usd = amount * float(src["usd"])

    if to in FIATS:
        rate = float(src.get(to, 0))
        if not rate:
            raise HTTPException(502, "Fiat rate unavailable")
        return {
            "amount": amount,
            "from": from_coin,
            "to": to,
            "result": round(amount * rate, 6),
            "rate": rate,
        }

    # coin -> coin via USD
    dst = prices.get(to) or {}
    dst_usd = float(dst.get("usd") or 0)
    if not dst_usd:
        raise HTTPException(502, "Target coin unavailable")
    result = amount_usd / dst_usd
    return {
        "amount": amount,
        "from": from_coin,
        "to": to,
        "result": round(result, 8),
        "rate": round(float(src["usd"]) / dst_usd, 8),
    }


@app.get("/health")
async def health():
    return {"ok": True}

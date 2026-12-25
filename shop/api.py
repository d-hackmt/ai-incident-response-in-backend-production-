"""ChaiCart: the shop website and its API.

A normal online shop. It knows nothing about the AI that watches it.
"""

import os
import time

import db
import httpx
import psycopg
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from observability import setup_logging
from pydantic import BaseModel, Field

RELEASE = os.getenv("RELEASE", "v1.0")
PRODUCT_CACHE = os.getenv("PRODUCT_CACHE", "on") == "on"
DEBUG = os.getenv("DEBUG", "false") == "true"
PAYMENTS_URL = os.getenv("PAYMENTS_URL", "http://payments:8000")
FREE_DELIVERY_ABOVE, DELIVERY_FEE = 299, 20

log = setup_logging(DEBUG)
log.info("starting shop-api release=%s product_cache=%s debug=%s", RELEASE, PRODUCT_CACHE, DEBUG)
if not PRODUCT_CACHE:
    log.warning("product cache DISABLED: every menu request will hit the database")
if DEBUG:
    log.warning("DEBUG logging enabled: sensitive data may be written to logs")
log.debug("config db_url=%s payments_url=%s", db.DB_URL, PAYMENTS_URL)
try:
    db.init_db()
except RuntimeError as exc:  # the database is down: start anyway, show a friendly error
    log.error("could not reach the database at startup: %s", exc)
cache: dict = {"products": None, "at": 0.0}

app = FastAPI(title="ChaiCart")


def products() -> list[dict]:
    if PRODUCT_CACHE and cache["products"] and time.time() - cache["at"] < 30:
        return cache["products"]
    cache.update(products=db.fetch_products(), at=time.time())
    return cache["products"]


@app.get("/api/products")
def list_products() -> list[dict]:
    try:
        return products()
    except psycopg.OperationalError as exc:
        log.error("GET /api/products failed: database unavailable: %s", exc)
        raise HTTPException(503, "Our kitchen is having trouble. Please try again soon.") from exc


class Order(BaseModel):
    items: dict[int, int] = Field(min_length=1)  # product id -> quantity
    note: str = Field("", max_length=200)


@app.post("/api/checkout")
def checkout(order: Order) -> dict:
    log.debug("checkout using db_url=%s", db.DB_URL)
    try:
        prices = {p["id"]: p["price"] for p in products()}
        subtotal = sum(prices[i] * qty for i, qty in order.items.items())
        total = subtotal + (0 if subtotal > FREE_DELIVERY_ABOVE else DELIVERY_FEE)
        httpx.post(f"{PAYMENTS_URL}/pay", json={"amount": total}, timeout=3).raise_for_status()
        order_id = db.save_order(total, sum(order.items.values()), order.note)
    except KeyError as exc:
        raise HTTPException(400, "Some items are no longer on the menu") from exc
    except psycopg.OperationalError as exc:
        log.error("checkout failed: database unavailable: %s", exc)
        raise HTTPException(503, "We couldn't place your order. Please try again.") from exc
    except httpx.HTTPError as exc:
        log.error("checkout failed: payment provider unreachable at %s: %r", PAYMENTS_URL, exc)
        raise HTTPException(502, "Payment failed — you were not charged. Please retry.") from exc
    log.info("order #%s placed total=Rs.%s note=%r", order_id, total, order.note)
    return {"order_id": order_id, "total": total, "eta_minutes": 10}


@app.get("/api/orders/recent")
def recent_orders() -> list[dict]:
    try:
        return db.recent_orders()
    except psycopg.OperationalError:
        return []


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "release": RELEASE}


app.mount("/", StaticFiles(directory="static", html=True), name="storefront")

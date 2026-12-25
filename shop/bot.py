"""Pretend customers, so the shop always has real visitors.

Runs as a Cloud Run Job. One copy = one customer who shops for a while.
Run 50 copies at once and you have a flash sale:
    gcloud run jobs execute customer-bot --tasks 50
"""

import os
import random
import time

import httpx

SHOP_URL = os.environ["SHOP_URL"]
STOP_AT = time.time() + 60 * float(os.getenv("MINUTES", "30"))

while time.time() < STOP_AT:
    try:
        products = httpx.get(f"{SHOP_URL}/api/products", timeout=10).json()
        if random.random() < 0.6:  # 6 out of 10 visitors buy something
            items = {p["id"]: random.randint(1, 3) for p in random.sample(products, 2)}
            httpx.post(f"{SHOP_URL}/api/checkout", json={"items": items}, timeout=10)
    except (httpx.HTTPError, ValueError) as exc:  # the shop may be broken; keep shopping
        print(f"customer saw an error: {exc!r}", flush=True)
    time.sleep(random.uniform(1.5, 3.0))  # think a little before the next click

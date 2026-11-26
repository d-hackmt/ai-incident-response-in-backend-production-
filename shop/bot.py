"""Customer bot: a few simulated shoppers so the shop always has real traffic."""

import os
import random
import time

import httpx

SHOP_URL = os.getenv("SHOP_URL", "http://shop-api:8000")

while True:
    try:
        products = httpx.get(f"{SHOP_URL}/api/products", timeout=10).json()
        if random.random() < 0.6:  # 60% of visitors buy something
            items = {p["id"]: random.randint(1, 3) for p in random.sample(products, 2)}
            httpx.post(f"{SHOP_URL}/api/checkout", json={"items": items}, timeout=10)
    except (httpx.HTTPError, ValueError) as exc:  # the shop may be broken — keep shopping
        print(f"customer saw an error: {exc!r}", flush=True)
    time.sleep(random.uniform(1.5, 3.0))  # one visitor every ~2 s

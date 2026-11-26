"""Flash sale! Floods the shop with 200 concurrent shoppers for 60 s.  uv run python shop/flash_sale.py"""

import asyncio
import random
import time

import httpx

SHOP_URL = "http://localhost:8001"


async def shopper(client: httpx.AsyncClient, until: float) -> None:
    while time.time() < until:
        try:
            await client.post(
                f"{SHOP_URL}/api/checkout", json={"items": {random.randint(1, 8): 1}}, timeout=30
            )
        except httpx.HTTPError:
            pass


async def main() -> None:
    print("🔥 Flash sale started: 200 shoppers for 60 s")
    async with httpx.AsyncClient(limits=httpx.Limits(max_connections=200)) as client:
        await asyncio.gather(*(shopper(client, time.time() + 60) for _ in range(200)))
    print("Flash sale over")


asyncio.run(main())

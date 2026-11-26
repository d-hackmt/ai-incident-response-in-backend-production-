"""Demo shop API: background traffic + chaos switches + log/deploy endpoints for the agent's tools."""

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from shop import simulator as sim


async def traffic_loop() -> None:
    while True:
        await asyncio.to_thread(sim.checkout)
        await asyncio.sleep(0.5)


@asynccontextmanager
async def lifespan(_: FastAPI):
    task = asyncio.create_task(traffic_loop())
    yield
    task.cancel()


app = FastAPI(title="Demo Shop", lifespan=lifespan)


@app.get("/metrics")
def metrics() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "mode": sim.state["mode"]}


@app.post("/chaos/{mode}")
def chaos(mode: str) -> dict:
    if mode not in sim.SCENARIOS:
        raise HTTPException(400, f"mode must be one of {list(sim.SCENARIOS)}")
    sim.set_mode(mode)
    return {"mode": mode}


@app.get("/logs")
def get_logs(lines: int = 30) -> list[str]:
    return list(sim.logs)[-lines:]


@app.get("/deploys")
def get_deploys() -> list[dict]:
    return sim.deploys[-5:]

"""FastAPI entrypoint: incident console UI, live alerts, streamed investigations, /metrics."""

import logging
import os
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from langchain_mcp_adapters.client import MultiServerMCPClient
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from pydantic import BaseModel

from app.agent import build_agent
from app.investigate import stream_investigation
from app.metrics import FEEDBACK

MCP_URL = os.getenv("MCP_URL", "http://localhost:8002/mcp")
PROMETHEUS_URL = os.getenv("PROMETHEUS_URL", "http://localhost:9090")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s agent %(message)s")
state: dict = {}


@asynccontextmanager
async def lifespan(_: FastAPI):
    client = MultiServerMCPClient({"oncall": {"url": MCP_URL, "transport": "streamable_http"}})
    state["agent"] = build_agent(await client.get_tools())
    yield


app = FastAPI(title="AI On-Call Engineer", lifespan=lifespan)


class Question(BaseModel):
    question: str


@app.post("/api/investigate")
async def investigate(q: Question) -> StreamingResponse:
    stream = stream_investigation(state["agent"], q.question)
    return StreamingResponse(stream, media_type="application/x-ndjson")


@app.get("/api/alerts")
async def alerts() -> list[dict]:
    """Firing/pending alerts from Prometheus, simplified for the UI."""
    async with httpx.AsyncClient() as http:
        data = (await http.get(f"{PROMETHEUS_URL}/api/v1/alerts", timeout=5)).json()
    return [
        {
            "name": a["labels"]["alertname"],
            "severity": a["labels"].get("severity", "warn"),
            "summary": a["annotations"].get("summary", ""),
            "state": a["state"],
            "since": a.get("activeAt"),
        }
        for a in data["data"]["alerts"]
    ]


@app.post("/api/feedback/{vote}")
def feedback(vote: str) -> dict:
    if vote not in ("up", "down"):
        raise HTTPException(400, "vote must be up or down")
    FEEDBACK.labels(vote).inc()
    return {"ok": True}


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "agent_ready": "agent" in state}


@app.get("/metrics")
def metrics() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


app.mount("/", StaticFiles(directory="app/static", html=True), name="ui")

"""FastAPI entrypoint: serves the UI, runs investigations, proxies chaos switches, exposes /metrics."""

import logging
import os
import time
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, HTTPException, Response
from fastapi.staticfiles import StaticFiles
from langchain_mcp_adapters.client import MultiServerMCPClient
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from pydantic import BaseModel

from app.agent import build_agent
from app.metrics import FEEDBACK, INVESTIGATIONS, LATENCY

MCP_URL = os.getenv("MCP_URL", "http://localhost:8002/mcp")
SHOP_URL = os.getenv("SHOP_URL", "http://localhost:8001")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s agent %(message)s")
log = logging.getLogger("agent")
state: dict = {}


@asynccontextmanager
async def lifespan(_: FastAPI):
    client = MultiServerMCPClient({"oncall": {"url": MCP_URL, "transport": "streamable_http"}})
    state["agent"] = build_agent(await client.get_tools())
    log.info("agent ready, mcp=%s", MCP_URL)
    yield


app = FastAPI(title="AI On-Call Engineer", lifespan=lifespan)


@app.get("/metrics")
def metrics() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


class Question(BaseModel):
    question: str


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "agent_ready": "agent" in state}


@app.post("/api/investigate")
async def investigate(q: Question) -> dict:
    start = time.perf_counter()
    try:
        result = await state["agent"].ainvoke({"messages": [("user", q.question)]})
    except Exception as exc:  # LLM/gateway/tool outage -> count it, tell the user
        INVESTIGATIONS.labels("error").inc()
        log.exception("investigation failed")
        raise HTTPException(502, f"agent failed: {exc}") from exc
    elapsed = time.perf_counter() - start
    messages = result["messages"]
    tools = [c["name"] for m in messages if m.type == "ai" for c in m.tool_calls]
    outcome = "blocked" if "Blocked by input guardrail" in messages[-1].content else "answered"
    INVESTIGATIONS.labels(outcome).inc()
    LATENCY.observe(elapsed)
    log.info("outcome=%s tools=%s seconds=%.1f", outcome, tools, elapsed)
    return {
        "answer": messages[-1].content,
        "tools": tools,
        "seconds": round(elapsed, 1),
    }


@app.post("/api/feedback/{vote}")
def feedback(vote: str) -> dict:
    if vote not in ("up", "down"):
        raise HTTPException(400, "vote must be up or down")
    FEEDBACK.labels(vote).inc()
    return {"ok": True}


@app.post("/api/chaos/{mode}")
async def chaos(mode: str) -> dict:
    """Demo helper: the UI can break/heal the shop through the agent backend."""
    async with httpx.AsyncClient() as http:
        resp = await http.post(f"{SHOP_URL}/chaos/{mode}", timeout=5)
    return resp.json()


app.mount("/", StaticFiles(directory="app/static", html=True), name="ui")

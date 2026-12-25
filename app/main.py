"""FastAPI entrypoint: incident console UI, auto-investigations, streamed manual questions."""

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from langchain_mcp_adapters.client import MultiServerMCPClient
from pydantic import BaseModel

from app import incidents
from app.agent import build_agent
from app.investigate import stream_investigation
from app.metrics import record

MCP_URL = os.getenv("MCP_URL", "http://localhost:8002/mcp")
PUSH_TOKEN = os.getenv("PUSH_TOKEN", "")  # a secret word, so only Pub/Sub can call us
logging.basicConfig(level=logging.INFO, format="%(levelname)s agent %(message)s")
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
    """Someone typed a question in the console. Answer it live, step by step."""
    stream = stream_investigation(state["agent"], q.question)
    return StreamingResponse(stream, media_type="application/x-ndjson")


@app.post("/api/pubsub/alerts")
async def pubsub_alert(request: Request, token: str = "") -> dict:
    """Pub/Sub calls this when an alert fires. We must answer quickly, or it retries."""
    if not PUSH_TOKEN or token != PUSH_TOKEN:
        raise HTTPException(403, "bad token")
    await incidents.handle_alert(state["agent"], incidents.parse(await request.json()))
    return {"ok": True}


@app.get("/api/incidents")
async def list_incidents() -> list[dict]:
    return await incidents.latest()


@app.post("/api/feedback/{vote}")
def feedback(vote: str) -> dict:
    if vote not in ("up", "down"):
        raise HTTPException(400, "vote must be up or down")
    record("feedback", vote=vote)
    return {"ok": True}


@app.get("/api/links")
def links() -> dict:
    """Web addresses of the shop and Bifrost, for the buttons at the bottom of the page."""
    return {"shop": os.getenv("SHOP_URL", "#"), "bifrost": os.getenv("BIFROST_URL", "#")}


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "agent_ready": "agent" in state}


app.mount("/", StaticFiles(directory="app/static", html=True), name="ui")

"""Runs one investigation and streams each step as a JSON line, so the UI can show it live."""

import json
import logging
import time
from collections.abc import AsyncIterator

from app.metrics import record

log = logging.getLogger("agent")
BLOCKED = "Blocked by input guardrail"
# Safety limit: an AI stuck in a loop stops here, instead of running (and billing) forever.
MAX_STEPS = 30  # each tool call = 3 steps (think, run tool, guardrail), so ~9 tool calls


def event(kind: str, **data) -> str:
    return json.dumps({"type": kind, **data}) + "\n"


async def stream_investigation(agent, question: str) -> AsyncIterator[str]:
    """Translate LangGraph node updates into UI events: tool_call, tool_result, answer, done."""
    start, outcome = time.perf_counter(), "answered"
    try:
        async for update in agent.astream(
            {"messages": [("user", question)]},
            {"recursion_limit": MAX_STEPS},
            stream_mode="updates",
        ):
            for node, change in update.items():
                for msg in (change or {}).get("messages", []):
                    if node == "agent" and msg.tool_calls:
                        for call in msg.tool_calls:
                            yield event("tool_call", tool=call["name"], args=call["args"])
                    elif node == "guard_tools":  # results *after* secrets/injections were scrubbed
                        yield event("tool_result", tool=msg.name, output=str(msg.content)[-1500:])
                    elif node in ("guard_output", "guard_input"):
                        outcome = "blocked" if BLOCKED in msg.content else outcome
                        yield event("answer", text=msg.content)
    except Exception as exc:  # LLM / gateway / tool outage -> count it and tell the user
        outcome = "error"
        log.exception("investigation failed")
        yield event("error", text=f"Agent failed: {exc}")
    elapsed = time.perf_counter() - start
    record("investigation", outcome=outcome, seconds=round(elapsed, 1))
    yield event("done", seconds=round(elapsed, 1))

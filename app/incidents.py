"""The AI investigates alerts on its own, with no human clicking anything.

The journey of one alert:
  Cloud Monitoring sees a problem -> sends a message to Pub/Sub (a mailbox)
  -> Pub/Sub delivers it here -> the AI investigates -> the report is saved in Firestore.

Three simple rules keep this safe and cheap:
  1. Reply to Pub/Sub at once ("got it!"); the slow AI work happens after.
  2. Never investigate the same alert twice (mail can arrive twice).
  3. Only one investigation at a time; other alerts wait in line.
"""

import asyncio
import base64
import json
import time

from google.cloud import firestore

from app.investigate import stream_investigation
from app.metrics import record

db = firestore.AsyncClient()
incidents = db.collection("incidents")
one_at_a_time = asyncio.Lock()
running: set[asyncio.Task] = set()  # keep references so tasks aren't garbage-collected


def parse(push_body: dict) -> dict:
    """Open the envelope: Pub/Sub sends the alert as base64 text inside a JSON message."""
    incident = json.loads(base64.b64decode(push_body["message"]["data"]))["incident"]
    # prefer the plain-English text we wrote in the alert rule over Google's auto summary
    incident["summary"] = (incident.get("documentation") or {}).get("content") or incident.get(
        "summary", ""
    )
    return incident


async def handle_alert(agent, incident: dict) -> None:
    doc = incidents.document(incident["incident_id"])
    if incident["state"] == "closed":
        await doc.set({"state": "resolved", "resolved_at": time.time()}, merge=True)
        return
    if (await doc.get()).exists:  # we already have this one
        record("auto_investigation", result="duplicate")
        return
    await doc.set(
        {
            "title": incident.get("policy_name", "Alert"),
            "summary": incident.get("summary", ""),
            "state": "open",
            "status": "queued",
            "started_at": incident.get("started_at") or time.time(),
            "url": incident.get("url", ""),
        }
    )
    task = asyncio.create_task(investigate(agent, doc, incident))
    running.add(task)
    task.add_done_callback(running.discard)


async def investigate(agent, doc, incident: dict) -> None:
    async with one_at_a_time:
        await doc.update({"status": "investigating"})
        question = (
            f'Alert "{incident.get("policy_name")}" fired: {incident.get("summary")}. '
            "Find the root cause."
        )
        steps, answer = [], ""
        async for line in stream_investigation(agent, question):
            event = json.loads(line)
            steps.append(event)
            answer = event.get("text", answer) if event["type"] == "answer" else answer
        await doc.update({"status": "done", "answer": answer, "steps": steps})
        record("auto_investigation", result="done")


async def latest(limit: int = 10) -> list[dict]:
    query = incidents.order_by("started_at", direction=firestore.Query.DESCENDING).limit(limit)
    return [{"id": d.id, **d.to_dict()} async for d in query.stream()]

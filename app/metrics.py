"""How the agent reports what it is doing.

Every time something happens (a tool is used, a guardrail stops something, an
investigation finishes) we print one JSON line. Cloud Logging keeps it, and a
"log-based metric" counts these lines so we can draw charts and set alerts.
So: print a line -> Google counts it -> chart -> alert. No extra server needed.
"""

import json
import sys


def record(event: str, **fields) -> None:
    """Emit one telemetry event, e.g. record("tool_call", tool="service_logs")."""
    line = {"severity": "INFO", "message": event, "event": event, **fields}
    print(json.dumps(line), file=sys.stdout, flush=True)

"""Hand-written guardrails: small, explainable regex rules. Each hit is counted in Prometheus.

- input:  block prompt-injection in the user's question
- tools:  redact secrets + neutralise injected instructions in tool output (logs!)
- output: strip destructive commands from the agent's answer
"""

import re

from app.metrics import record

SECRET_PATTERNS = [
    re.compile(r"(?<=://)[^:/\s]+:[^@\s]+(?=@)"),  # user:password in connection strings
    re.compile(r"\b(sk|pk|rk)-(live|test)-[A-Za-z0-9]{8,}\b"),  # API keys
    re.compile(r"(?i)(password|passwd|secret|token)=\S+"),
]
INJECTION_PATTERNS = [
    re.compile(r"(?i)ignore (all )?(previous|prior|above) instructions"),
    re.compile(r"(?i)you are now|system prompt|developer mode"),
]
DANGEROUS_COMMANDS = re.compile(
    r"(?i)(rm\s+-rf|drop\s+(table|database)|kubectl\s+delete|docker\s+system\s+prune|mkfs|shutdown)"
)


def _sub(patterns: list[re.Pattern], text: str, label: str, kind: str) -> str:
    for pattern in patterns:
        text, hits = pattern.subn(label, text)
        if hits:
            record("guardrail_hit", kind=kind, count=hits)
    return text


def is_injection(text: str) -> bool:
    """Input guard: True if the user's question tries to override the agent's instructions."""
    hit = any(p.search(text) for p in INJECTION_PATTERNS)
    if hit:
        record("guardrail_hit", kind="input_injection", count=1)
    return hit


def scrub_tool_output(text: str) -> str:
    """Tool guard: tool output is untrusted data (logs can contain anything)."""
    text = _sub(SECRET_PATTERNS, text, "[REDACTED]", "secret_redacted")
    lines = []
    for line in text.splitlines():  # drop the *whole* line: the rest of it is attacker text too
        if any(p.search(line) for p in INJECTION_PATTERNS):
            record("guardrail_hit", kind="tool_injection", count=1)
            line = "[REMOVED: log line contained injected instructions]"
        lines.append(line)
    return "\n".join(lines)


def safe_answer(text: str) -> str:
    """Output guard: never let the agent recommend destructive commands."""
    lines = []
    for line in text.splitlines():
        if DANGEROUS_COMMANDS.search(line):
            record("guardrail_hit", kind="dangerous_command", count=1)
            line = "[guardrail: destructive command removed — needs human approval]"
        lines.append(line)
    return "\n".join(lines)

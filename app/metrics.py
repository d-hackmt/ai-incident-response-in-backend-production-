"""Prometheus metrics for the agent. LLM tokens/cost/cache come from Bifrost's own /metrics."""

from prometheus_client import Counter, Histogram

INVESTIGATIONS = Counter("agent_investigations_total", "Investigations by outcome", ["outcome"])
LATENCY = Histogram(
    "agent_latency_seconds",
    "End-to-end investigation time",
    buckets=(1, 2, 5, 10, 20, 40, 80),
)
TOOL_CALLS = Counter("agent_tool_calls_total", "MCP tool calls requested by the LLM", ["tool"])
GUARDRAIL_HITS = Counter("guardrail_hits_total", "Guardrail interventions", ["kind"])
FEEDBACK = Counter("agent_feedback_total", "User thumbs up/down", ["vote"])

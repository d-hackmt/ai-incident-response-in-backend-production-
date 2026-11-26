"""MCP server exposing read-only investigation tools to the on-call agent."""

import os

import httpx
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings

PROMETHEUS_URL = os.getenv("PROMETHEUS_URL", "http://localhost:9090")
SHOP_URL = os.getenv("SHOP_URL", "http://localhost:8001")
MAX_CHARS = 2000  # keep tool output small: cheaper tokens, less room for injected text

mcp = FastMCP(
    "oncall-tools",
    host="0.0.0.0",
    port=int(os.getenv("MCP_PORT", "8002")),
    stateless_http=True,
    # Internal Docker network only; containers call us by service name (mcp:8002).
    transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
)


@mcp.tool()
def query_metrics(promql: str) -> str:
    """Run a PromQL instant query against Prometheus.

    Useful queries for the shop:
    - error rate: sum(rate(shop_requests_total{status="500"}[2m])) / sum(rate(shop_requests_total[2m]))
    - p95 latency (s): histogram_quantile(0.95, sum(rate(shop_request_latency_seconds_bucket[2m])) by (le))
    """
    resp = httpx.get(f"{PROMETHEUS_URL}/api/v1/query", params={"query": promql}, timeout=10)
    data = resp.json()
    if data.get("status") != "success":
        return f"query failed: {data.get('error', resp.text)}"
    results = data["data"]["result"]
    if not results:
        return "no data"
    rows = [f"{r['metric']} = {float(r['value'][1]):.4f}" for r in results]
    return "\n".join(rows)[:MAX_CHARS]


@mcp.tool()
def read_logs(lines: int = 30) -> str:
    """Return the most recent log lines from the shop service (newest last)."""
    resp = httpx.get(f"{SHOP_URL}/logs", params={"lines": min(lines, 60)}, timeout=10)
    return "\n".join(resp.json())[-MAX_CHARS:]


@mcp.tool()
def recent_deploys() -> str:
    """List the last deploys/config changes of the shop. Bad deploys are a top incident cause."""
    resp = httpx.get(f"{SHOP_URL}/deploys", timeout=10)
    return "\n".join(f"{d['time']}  {d['change']}" for d in resp.json())


if __name__ == "__main__":
    mcp.run(transport="streamable-http")

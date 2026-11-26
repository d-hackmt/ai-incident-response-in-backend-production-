"""MCP server: read-only investigation tools for the on-call agent.

Metrics come from Prometheus; container status and logs come from the Docker API
(the same information an SRE gets from `docker ps` / `docker logs`).
"""

import json
import os
from datetime import UTC, datetime

import httpx
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings

PROMETHEUS_URL = os.getenv("PROMETHEUS_URL", "http://localhost:9090")
PROJECT = os.getenv("SHOP_PROJECT", "chaicart")  # docker compose project we watch
MAX_CHARS = 4000  # keep tool output small: cheaper tokens, less room for injected text

docker = httpx.Client(
    transport=httpx.HTTPTransport(uds="/var/run/docker.sock"), base_url="http://docker"
)
mcp = FastMCP(
    "oncall-tools",
    host="0.0.0.0",
    port=8002,
    stateless_http=True,
    transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
)


@mcp.tool()
def query_metrics(promql: str) -> str:
    """Run a PromQL query against Prometheus. Useful queries for the ChaiCart shop:
    - error ratio: sum(rate(shop_requests_total{status=~"5.."}[1m])) / sum(rate(shop_requests_total[1m]))
    - errors by endpoint: sum by (endpoint, status) (rate(shop_requests_total{status=~"5.."}[1m]))
    - p95 latency: histogram_quantile(0.95, sum by (le, endpoint) (rate(shop_request_latency_seconds_bucket[1m])))
    - is the shop API reachable: up{job="shop"}
    """
    data = httpx.get(f"{PROMETHEUS_URL}/api/v1/query", params={"query": promql}, timeout=10).json()
    if data.get("status") != "success":
        return f"query failed: {data.get('error')}"
    rows = [f"{r['metric']} = {float(r['value'][1]):.3f}" for r in data["data"]["result"]]
    return "\n".join(rows)[:MAX_CHARS] or "no data"


def _containers() -> list[dict]:
    label = f"com.docker.compose.project={PROJECT}"
    params = {"all": "true", "filters": json.dumps({"label": [label]})}
    return docker.get("/containers/json", params=params).json()


@mcp.tool()
def container_status() -> str:
    """List the shop's containers with state and uptime (e.g. 'Exited 2 minutes ago',
    'Up 30 seconds' = recently restarted or redeployed)."""
    rows = [
        f"{c['Labels']['com.docker.compose.service']} (container {c['Names'][0].strip('/')}):"
        f" {c['State']} ({c['Status']})"
        for c in _containers()
    ]
    return "\n".join(sorted(rows))


def _read_logs(container_id: str, **params) -> list[str]:
    raw = docker.get(
        f"/containers/{container_id}/logs", params={"stdout": 1, "stderr": 1, **params}
    )
    out, data, i = [], raw.content, 0
    while i + 8 <= len(data):  # Docker multiplexed stream: 8-byte header + payload
        size = int.from_bytes(data[i + 4 : i + 8], "big")
        out.append(data[i + 8 : i + 8 + size].decode(errors="replace"))
        i += 8 + size
    return "".join(out).splitlines()


@mcp.tool()
def container_logs(service: str) -> str:
    """Logs of one shop service (shop-api, payments, db, customer-bot): the startup lines of the
    current run (they show the deployed config) plus the most recent lines."""
    match = [c for c in _containers() if c["Labels"]["com.docker.compose.service"] == service]
    if not match:
        return f"no container for service '{service}'"
    cid = match[0]["Id"]
    started = docker.get(f"/containers/{cid}/json").json()["State"]["StartedAt"]
    since = int(datetime.fromisoformat(started[:19]).replace(tzinfo=UTC).timestamp())
    startup = _read_logs(cid, since=since)[:5]
    recent = _read_logs(cid, tail=40)
    text = "=== startup ===\n" + "\n".join(startup) + "\n=== recent ===\n" + "\n".join(recent)
    return text[-MAX_CHARS:]


if __name__ == "__main__":
    mcp.run(transport="streamable-http")

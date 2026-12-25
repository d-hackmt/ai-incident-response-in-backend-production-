"""The AI agent's toolbox (an MCP server).

Four tools, the same four things a human engineer checks when something breaks:
  1. query_metrics   -> "Are errors going up?"          (Cloud Monitoring)
  2. service_status  -> "Is every part switched on?"    (Cloud Run + Cloud SQL)
  3. recent_deploys  -> "Did someone change something?" (Cloud Run revisions)
  4. service_logs    -> "What do the logs say?"         (Cloud Logging)
All tools only READ. The AI can look, but it can never change anything.
"""

import os

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from requests import HTTPError

from mcp_server.gcp import PROJECT, REGION, get, post

MAX_CHARS = 4000  # keep answers short: cheaper for the AI, and less room for tricks
RUN = f"https://run.googleapis.com/v2/projects/{PROJECT}/locations/{REGION}/services"
mcp = FastMCP(
    "oncall-tools",
    host="0.0.0.0",
    port=int(os.getenv("PORT", "8002")),
    stateless_http=True,
    transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
)


@mcp.tool()
def query_metrics(promql: str) -> str:
    """Run a PromQL query on Cloud Monitoring. Cloud Run metrics arrive 1-3 minutes late.
    Always keep monitored_resource="cloud_run_revision" in the query. Useful queries:
    - 5xx per second, per service: sum by (service_name) (rate(run_googleapis_com:request_count{monitored_resource="cloud_run_revision",response_code_class="5xx"}[5m]))
    - all requests per second:     sum by (service_name) (rate(run_googleapis_com:request_count{monitored_resource="cloud_run_revision"}[5m]))
    - p95 latency in ms:           histogram_quantile(0.95, sum by (le, service_name) (rate(run_googleapis_com:request_latencies_bucket{monitored_resource="cloud_run_revision"}[5m])))
    """
    url = f"https://monitoring.googleapis.com/v1/projects/{PROJECT}/location/global/prometheus/api/v1/query"
    try:
        rows = get(url, query=promql)["data"]["result"]
    except HTTPError as exc:  # tell the AI what was wrong, so it can fix its query
        return f"query failed: {exc.response.text[:300]}"
    lines = [f"{r['metric']} = {float(r['value'][1]):.3f}" for r in rows]
    return "\n".join(lines)[:MAX_CHARS] or "no data (zero, or metrics not arrived yet)"


@mcp.tool()
def service_status() -> str:
    """Is every part of ChaiCart switched on? Shows each Cloud Run service (ready or not,
    which version) and the Cloud SQL database (RUNNABLE = up, STOPPED or NEVER = down)."""
    lines = []
    for svc in get(RUN).get("services", []):
        name, cond = svc["name"].split("/")[-1], svc.get("terminalCondition", {})
        revision = svc.get("latestReadyRevision", "").split("/")[-1]
        lines.append(f"cloud run {name}: {cond.get('state')} (revision {revision})")
    sql = get(f"https://sqladmin.googleapis.com/v1/projects/{PROJECT}/instances")
    for db in sql.get("items", []):
        policy = db["settings"].get("activationPolicy")
        lines.append(f"cloud sql {db['name']}: {db['state']} (activation {policy})")
    return "\n".join(lines)


@mcp.tool()
def recent_deploys(service: str) -> str:
    """The last 3 versions of a Cloud Run service: when each went live and its settings.
    Very often, something broke because a setting changed just before."""
    revs = get(f"{RUN}/{service}/revisions").get("revisions", [])
    revs.sort(key=lambda r: r["createTime"], reverse=True)
    lines = []
    for rev in revs[:3]:
        env = rev["containers"][0].get("env", [])
        config = ", ".join(f"{e['name']}={e['value']}" for e in env if "value" in e)
        lines.append(f"{rev['createTime'][:19]}Z {rev['name'].split('/')[-1]}: {config}")
    return "\n".join(lines) or f"no revisions for '{service}'"


@mcp.tool()
def service_logs(service: str) -> str:
    """The latest 40 log lines (with times, newest last) of one service: shop-api or payments."""
    log_filter = (
        f'resource.type="cloud_run_revision" AND resource.labels.service_name="{service}"'
        " AND NOT httpRequest:*"
    )
    body = {
        "resourceNames": [f"projects/{PROJECT}"],
        "filter": log_filter,
        "orderBy": "timestamp desc",
        "pageSize": 40,
    }
    entries = post("https://logging.googleapis.com/v2/entries:list", body).get("entries", [])
    lines = [
        f"{e['timestamp'][5:19].replace('T', ' ')} {e.get('severity', 'DEFAULT')} "
        f"{e.get('textPayload') or e.get('jsonPayload', {}).get('message', '')}".rstrip()
        for e in reversed(entries)
    ]
    return "\n".join(lines)[-MAX_CHARS:] or f"service '{service}' has no logs at all"


if __name__ == "__main__":
    mcp.run(transport="streamable-http")

# 05 · MCP tools

File: `mcp_server/server.py` · Transport: streamable HTTP at `http://mcp:8002/mcp`

| Tool | Reads from | Example output |
|---|---|---|
| `query_metrics(promql)` | Prometheus HTTP API | `{} = 1.000` (100 % of requests failing) |
| `container_status()` | Docker API `/containers/json` | `db: exited (Exited (0) About a minute ago)` |
| `container_logs(service)` | Docker API `/containers/{id}/logs` | `ERROR checkout failed: database unavailable…` |

These are the same three things an SRE checks first: **is it broken (metrics), what is
down (containers), why (logs)**.

## How the Docker API is reached
The `mcp` container mounts `/var/run/docker.sock` and talks HTTP over the Unix socket with
`httpx` — no Docker SDK needed. It only sees containers of the `chaicart` compose project
(label filter). Logs come in Docker's multiplexed format (8-byte header per chunk); the tool
strips those headers.

## Design rules
- **Read-only.** Only `GET` calls. The agent may observe production, never change it. Fixes are
  suggested to a human. (Mounting the Docker socket is powerful — in production you'd use a
  read-only proxy or the Kubernetes API with a read-only role.)
- **Docstrings are prompts.** `query_metrics` lists ready-made PromQL queries for the shop.
- **Small outputs** (`MAX_CHARS = 3000`): cheaper tokens, less room for injected text.

Add a tool: see the `add-mcp-tool` skill in `.claude/skills/`.

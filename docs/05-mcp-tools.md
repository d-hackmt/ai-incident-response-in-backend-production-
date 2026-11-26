# 05 · MCP tools

File: `mcp_server/server.py` · Transport: streamable HTTP at `http://mcp:8002/mcp`

| Tool | Reads from | Example output |
|---|---|---|
| `query_metrics(promql)` | Prometheus HTTP API | `{} = 0.2283` (error rate) |
| `read_logs(lines)` | shop `/logs` | `ERROR shop order=4821 payment failed: PayFast 502` |
| `recent_deploys()` | shop `/deploys` | `2026-11-26T12:40Z shop v1.4.2: switched payment provider` |

## Design rules
- **Read-only.** An on-call agent may observe, never change production. Fixes are suggested
  to a human.
- **Docstrings are prompts.** The LLM picks tools from their descriptions — `query_metrics`
  even lists ready-made PromQL queries.
- **Small outputs** (`MAX_CHARS = 2000`): cheaper tokens, less room for injected text.
- **Stateless HTTP**: any agent replica can call any MCP replica.

## How the agent loads them
```python
client = MultiServerMCPClient({"oncall": {"url": MCP_URL, "transport": "streamable_http"}})
tools = await client.get_tools()   # MCP tools -> LangChain tools
```

Add a tool: see the `add-mcp-tool` skill in `.claude/skills/`.

# 01 · Architecture

## The story
A shop is running in production. Something breaks after a deploy. Instead of a human digging
through dashboards at 3 AM, an **AI on-call engineer** investigates: it reads metrics, logs and
the deploy history, then explains the root cause and a *safe* fix.

The twist for an AIOps course: **the agent itself is a production service** — so we gate it with
evals, protect it with guardrails, route it through a gateway, and monitor its cost and latency.

## Services

```
                 ┌──────────────── Browser :8000 ────────────────┐
                 │  break the shop · ask the agent · 👍/👎       │
                 └───────────────────────┬───────────────────────┘
                                         │
┌────────────┐   MCP (HTTP)    ┌─────────▼─────────┐   OpenAI API   ┌──────────────┐
│ mcp :8002  │◀───────────────│ agent :8000        │──────────────▶│ bifrost :8081│
│ 3 tools    │                 │ FastAPI+LangGraph │                │ LLM gateway  │
└──┬──────┬──┘                 │ + guardrails      │                └──┬───┬────┬──┘
   │      │                    └───────────────────┘                   │   │    │
   │      │ logs, deploys                                     cache    │   │    │ traces
   │  ┌───▼────────┐                                       ┌────────────▼┐  │  ┌─▼──────────┐
   │  │ shop :8001 │  (the system we operate/break)        │ redis       │  │  │ jaeger     │
   │  └───▲────────┘                                       └─────────────┘  │  │ :16686     │
   │      │ scrape                                                          │  └────────────┘
┌──▼──────┴───────┐  scrape agent + bifrost too         ┌───────────────────▼─┐
│ prometheus:9090 │◀────────────────────────────────── │ Ollama (host GPU)    │
└──────┬──────────┘                                     │ qwen2.5 · llama3.1  │
       │                                                └─────────────────────┘
┌──────▼──────────┐
│ grafana :3000   │       Jenkins :8088 (separate stack) deploys all of the above
└─────────────────┘
```

| Service | Role | Code |
|---|---|---|
| `shop` | Demo system: fake checkout traffic + chaos switches | `shop/` |
| `mcp` | Read-only tools: PromQL, logs, deploys | `mcp_server/` |
| `agent` | API + UI + LangGraph agent + guardrails | `app/` |
| `bifrost` | LLM gateway: routing, fallback, cache, logs, traces, metrics | `ops/bifrost/` |
| `redis` | Vector store for Bifrost's semantic cache | – |
| `prometheus` | Scrapes shop, agent, bifrost; evaluates alert rules | `ops/prometheus/` |
| `grafana` | Dashboard "AI On-Call — AIOps Overview" | `ops/grafana/` |
| `jaeger` | Stores OpenTelemetry traces from Bifrost | – |
| Ollama | LLM serving on the host GPU (not in compose) | – |

## One investigation, step by step
1. User asks *"Why are customers seeing checkout errors?"*
2. `guard_input` checks for prompt injection.
3. The LLM (via Bifrost → Ollama) decides which tools to call.
4. MCP tools run: PromQL error rate, last log lines, recent deploys.
5. `guard_tools` redacts secrets / injected text from the tool output.
6. The LLM writes Status / Root cause / Fix.
7. `guard_output` removes destructive commands.
8. Metrics are recorded everywhere; Bifrost logs the LLM calls and exports traces.

# 01 · Architecture

## The story
**ChaiCart** is a real little online shop (chai & snacks, 10-minute delivery). It runs in
production with a database, a payment provider and real customers. Things break: a database
crashes, a payment provider goes down, a developer ships a bad config.

A separate **On-Call AI platform** watches ChaiCart. When an alert fires, you click
**Investigate** and an AI agent looks at metrics, container status and logs — exactly like an
SRE would — and explains the root cause and a safe fix.

The twist for an AIOps course: **the agent itself is a production service** — so we gate it with
evals, protect it with guardrails, route it through a gateway, and monitor its cost and latency.

## Two independent systems

```
┌──────────── ChaiCart (shop/docker-compose.yml) ────────────┐
│  storefront + shop-api :8001 ──▶ db (Postgres)              │   "production"
│                │           └────▶ payments                  │   we don't teach how
│  customer-bot ─┘  (simulated shoppers = real traffic)      │   it's built
└──────────────▲──────────────────────────▲──────────────────┘
               │ scrape /metrics          │ Docker API (read-only):
               │                          │ container status + logs
┌──────────────┴──── On-Call AI (docker-compose.yml) ────────┴──────────────┐
│ prometheus :9090 ──alerts──▶ agent :8000 (incident console + LangGraph)    │
│      │                          │  MCP          │ OpenAI API               │
│ grafana :3000             mcp :8002        bifrost :8081 ──▶ Ollama (GPU)  │
│                                                 │  └─ redis (cache)        │
│                                                 └──▶ jaeger :16686 (traces) │
└────────────────────────────────────────────────────────────────────────────┘
                  Jenkins :8088 (ci/) builds, deploys and evaluates the platform
```

| Service | Stack | Role |
|---|---|---|
| `shop-api` | ChaiCart | Storefront + REST API, exposes `/metrics` |
| `db` | ChaiCart | Postgres: menu + orders |
| `payments` | ChaiCart | Mock payment provider |
| `customer-bot` | ChaiCart | Simulated shoppers |
| `prometheus` | On-Call | Scrapes the shop, agent and Bifrost; evaluates alert rules |
| `agent` | On-Call | Incident console UI + LangGraph agent + guardrails |
| `mcp` | On-Call | Read-only tools: PromQL, container status, container logs |
| `bifrost` | On-Call | LLM gateway: routing, fallback, cache, logs, traces, metrics |
| `redis` / `jaeger` / `grafana` | On-Call | Cache store / traces / dashboards |
| Ollama | host | LLM serving on the GPU |

## One incident, end to end
1. You run `docker stop chaicart-db-1`. Customers on http://localhost:8001 see an error.
2. Prometheus sees checkout 5xx errors → `CheckoutFailing` turns **pending**, then **firing**.
3. The incident console shows a red alert card. You click **Investigate**.
4. `guard_input` checks the question → the LLM (via Bifrost) picks tools.
5. Tools run: error ratio from Prometheus, `db: exited 1 minute ago`, shop-api logs.
6. `guard_tools` redacts secrets / injected text before the LLM sees them.
7. The LLM answers **Status / Root cause / Fix**; `guard_output` strips destructive commands.
8. Every step streams live into the UI. You run `docker start chaicart-db-1` → alert clears.

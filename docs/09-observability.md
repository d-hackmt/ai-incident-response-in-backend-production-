# 09 · Observability

Three signals, three tools:

| Signal | Tool | Answers |
|---|---|---|
| **Metrics** | Prometheus → Grafana | *How much / how fast / how often?* |
| **Traces** | Bifrost OTel → Jaeger | *Where did this one LLM call spend its time?* |
| **Logs** | Bifrost LLM Logs, `docker compose logs` | *What exactly was sent and returned?* |

## Grafana dashboard "AI On-Call — AIOps Overview"
| Row | Panels | Source |
|---|---|---|
| ☕ ChaiCart | API up, orders/min, errors by endpoint, p95 by endpoint, firing alerts | shop `/metrics`, `up`, `ALERTS` |
| 🤖 Agent | Investigations/min by outcome, p95 latency, MCP tool calls, guardrail hits | agent `/metrics` |
| 🌉 LLM Gateway | Tokens/s, LLM p95 by model, cache hits, LLM errors, *cost if on a paid API* | bifrost `/metrics` |
| 👍 Feedback | 👍 / 👎 counts | agent `/metrics` |

"Cost if on a paid API" prices our tokens at $0.15 / $0.60 per 1M — Ollama is free, so this shows
what self-hosting saves.

## LLMOps metrics vs classic DevOps metrics
Classic: CPU, RAM, HTTP 5xx. LLMOps adds: **tokens, cost, cache hit rate, guardrail hits,
tool calls, user feedback, model fallbacks**. That's the difference this capstone teaches.

## Alerts (`ops/prometheus/alerts.yml`)
| Alert | Fires when |
|---|---|
| `ShopDown` | Prometheus can't scrape shop-api for 15 s |
| `CheckoutFailing` | > 20 % of checkouts return 5xx for 15 s |
| `MenuNotLoading` | `/api/products` returns 5xx for 15 s |
| `ShopSlow` | shop p95 > 1 s for 30 s |
| `AgentFailing` | any investigation errored in 5 min (gateway/LLM/tools down) |
| `SecretLeakedInLogs` | guardrail redacted a secret → rotate it |
| `LLMErrors` | Bifrost saw upstream errors |

The incident console polls `GET /api/alerts` (a thin proxy over Prometheus' alerts API) every 5 s
and shows each alert as a card with an **Investigate** button.
Next step in real life: Alertmanager → Slack/PagerDuty → **auto-trigger the agent** — that is the
student assignment (`docs/assignment-auto-investigate.md`).

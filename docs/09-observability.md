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
| 🛒 Shop | Error rate, p95 latency, firing alerts | shop `/metrics`, Prometheus `ALERTS` |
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
| `ShopHighErrorRate` | > 20 % checkout errors for 30 s |
| `ShopSlowCheckout` | p95 > 1 s for 30 s |
| `AgentFailing` | any investigation errored in 5 min (gateway/LLM/tools down) |
| `AgentSlow` | agent p95 > 40 s |
| `SecretLeakedInLogs` | guardrail redacted a secret → rotate it |
| `LLMErrors` | Bifrost saw upstream errors |

See them at http://localhost:9090/alerts or in the dashboard's "Firing alerts" table.
Next step in real life: Alertmanager → Slack/PagerDuty → **auto-trigger the agent**.

# 🚨 AI On-Call Engineer — AIOps Capstone

An AI agent that investigates production incidents (metrics, logs, deploys) — and is itself
deployed, guarded, evaluated, and monitored like a real production service.

```
Break the shop  ──▶  Ask the agent  ──▶  Agent queries Prometheus / logs / deploys via MCP
                                         ──▶  Root cause + safe fix
Meanwhile: Bifrost logs & traces every LLM call, Grafana shows cost/latency/guardrails,
Jenkins blocks any release that fails the LLM evals.
```

## Quick start
```bash
uv sync                                   # local venv (tests, evals)
docker compose up -d --build              # app + gateway + observability
open http://localhost:8000                # break the shop, ask the agent
```
Needs: Docker, [uv](https://docs.astral.sh/uv/), Ollama with `qwen2.5:7b-instruct`,
`llama3.1:8b`, `nomic-embed-text`.

| UI | URL | Login |
|---|---|---|
| Agent app | http://localhost:8000 | – |
| Bifrost (LLM logs) | http://localhost:8081 | admin / aioncall-demo |
| Jaeger (traces) | http://localhost:16686 | – |
| Grafana | http://localhost:3000 | admin / admin |
| Prometheus | http://localhost:9090 | – |
| Jenkins | http://localhost:8088 | admin / admin |

📚 Full course docs: [docs/README.md](docs/README.md)

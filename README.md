# 🛡️ On-Call AI — AIOps Capstone

**ChaiCart** ☕ is a real little online shop. **On-Call AI** 🛡️ is a separate platform that
watches it. When ChaiCart breaks (a database crashes, a payment provider dies, a bad config
ships), an alert fires and an AI agent investigates metrics, containers and logs — live, step
by step — and tells you the root cause and a safe fix.

The agent itself is run like a production service: LLM gateway (Bifrost), guardrails, evals as
a CI/CD gate (Jenkins), and full observability (Prometheus, Grafana, Jaeger, Bifrost logs).

## Quick start
```bash
uv sync                                                    # local venv (tests, evals)
docker compose -f shop/docker-compose.yml up -d --build    # ChaiCart (the production shop)
docker compose up -d --build                               # On-Call AI platform
docker compose -f ci/docker-compose.yml up -d --build      # Jenkins (optional)
```
Needs Docker, [uv](https://docs.astral.sh/uv/) and Ollama with `qwen2.5:7b-instruct`,
`llama3.1:8b`, `nomic-embed-text`.

## Break it (for real)
```bash
docker stop chaicart-db-1          # then watch http://localhost:8000 and click Investigate
docker start chaicart-db-1         # fix
```
More scenarios: [docs/11-demo-script.md](docs/11-demo-script.md)

| UI | URL | Login |
|---|---|---|
| ☕ ChaiCart shop | http://localhost:8001 | – |
| 🛡️ Incident console | http://localhost:8000 | – |
| 📈 Grafana | http://localhost:3000 | admin / admin |
| 🌉 Bifrost (LLM logs) | http://localhost:8081 | admin / aioncall-demo |
| 🧵 Jaeger (traces) | http://localhost:16686 | – |
| 🔥 Prometheus | http://localhost:9090 | – |
| 🚀 Jenkins | http://localhost:8088 | admin / admin |

📚 Course docs: [docs/README.md](docs/README.md) · 📝 Assignment:
[docs/assignment-auto-investigate.md](docs/assignment-auto-investigate.md)

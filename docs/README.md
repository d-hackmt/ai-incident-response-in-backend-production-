# Docs index

Read in order. Each file = one topic of the capstone (and one segment of the recording).

| # | File | What it explains |
|---|---|---|
| 01 | [01-architecture.md](01-architecture.md) | ChaiCart vs. the On-Call platform, every service, one incident end to end |
| 02 | [02-setup.md](02-setup.md) | Install prerequisites, create the uv venv, start the stack |
| 03 | [03-docker.md](03-docker.md) | One image for 3 services, configs baked into images, compose layout |
| 04 | [04-agent-langgraph.md](04-agent-langgraph.md) | The LangGraph graph: nodes, edges, why guardrails are nodes |
| 05 | [05-mcp-tools.md](05-mcp-tools.md) | The MCP server and its 3 read-only tools |
| 06 | [06-guardrails.md](06-guardrails.md) | Input, tool-output and output guardrails (hand-written, tested, measured) |
| 07 | [07-llm-gateway-bifrost.md](07-llm-gateway-bifrost.md) | Bifrost: routing, fallback, semantic cache, request logs, OTel traces |
| 08 | [08-evals.md](08-evals.md) | DeepEval: deterministic checks + LLM-as-judge as a release gate |
| 09 | [09-observability.md](09-observability.md) | Metrics, dashboard, alerts, traces, logs — what to watch and why |
| 10 | [10-cicd-jenkins.md](10-cicd-jenkins.md) | Jenkins as code: test → build → deploy → eval gate → rollback |
| 11 | [11-demo-script.md](11-demo-script.md) | Step-by-step recording script for the capstone video |
| 12 | [12-troubleshooting.md](12-troubleshooting.md) | Common failures and fixes |
| 📝 | [assignment-auto-investigate.md](assignment-auto-investigate.md) | Student assignment: Alertmanager → agent investigates with zero clicks |

## Syllabus mapping

| Course module | Where it appears |
|---|---|
| AI Agents (LangGraph) | `app/agent.py` |
| MCP | `mcp_server/server.py` |
| AI Caching + LLM Gateways | `ops/bifrost/config.json` |
| AI Guardrails | `app/guardrails.py` |
| LLM Evals | `evals/test_agent_evals.py` |
| Docker | `Dockerfile`, `docker-compose.yml` |
| LLM Serving | Ollama on the host GPU, behind Bifrost |
| Jenkins CI/CD | `Jenkinsfile`, `ci/` |
| LLM Observability | `ops/prometheus`, `ops/grafana`, Bifrost logs, Jaeger |

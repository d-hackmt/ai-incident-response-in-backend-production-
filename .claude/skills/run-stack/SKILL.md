---
name: run-stack
description: Start, check, and smoke-test both stacks (ChaiCart shop + On-Call AI platform), break the shop for real, and run evals.
---

# Run & verify

1. Pre-checks: Docker running, `ollama list` shows `qwen2.5:7b-instruct`, `llama3.1:8b`,
   `nomic-embed-text`.
2. `docker compose -f shop/docker-compose.yml up -d --build` (ChaiCart)
3. `docker compose up -d --build` (platform). Docker Hub/PyPI DNS can be flaky: retry builds.
4. Health: `curl localhost:8001/health`, `curl localhost:8000/health`,
   Prometheus targets all `up`: `curl localhost:9090/api/v1/targets`.
5. Real incident: `docker stop chaicart-db-1` → `curl localhost:8000/api/alerts` until firing →
   POST `/api/investigate` (NDJSON stream) → `docker start chaicart-db-1`.
6. Evals: `uv run pytest evals -q` (~5 min, really stops containers).
7. On failure: `docker compose logs --tail 50 <service>`; fix the root cause, never skip checks.

| UI | URL |
|---|---|
| ChaiCart | http://localhost:8001 |
| Incident console | http://localhost:8000 |
| Bifrost (logs) | http://localhost:8081 |
| Jaeger (traces) | http://localhost:16686 |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3000 |
| Jenkins | http://localhost:8088 |

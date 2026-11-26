---
name: run-stack
description: Start, check, and smoke-test the full capstone stack (app, Bifrost, Prometheus, Grafana, Jaeger) and run evals.
---

# Run & verify the stack

1. Pre-checks: Docker running, `ollama list` shows `qwen2.5:7b-instruct` and `llama3.1:8b`.
2. `docker compose up -d --build`
3. Health: `curl localhost:8000/health`, `curl localhost:8081/metrics | head`,
   `curl localhost:9090/-/ready`, Grafana http://localhost:3000 (admin/admin).
4. Smoke: `uv run python scripts/smoke.py` (break shop → ask agent → heal shop).
5. Evals: `uv run pytest evals -q`.
6. On failure: `docker compose logs --tail 50 <service>`; fix root cause, do not skip checks.

| UI | URL |
|---|---|
| Agent app | http://localhost:8000 |
| Bifrost (logs) | http://localhost:8081 |
| Jaeger (traces) | http://localhost:16686 |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3000 |
| Jenkins | http://localhost:8088 |

# AI On-Call Engineer — AIOps Capstone

Teaching project. **ChaiCart** (`shop/`, separate compose stack) is a real small shop we break on
purpose. The **On-Call AI** platform (root compose) watches it; its agent investigates incidents.
We deploy and operate the agent like a production service. **The focus is ops, not code volume.**
The shop is "production" scenery: keep it working and pretty, but it is not what we teach.

## Golden rules
1. Every Python file stays **under 100 lines**. Split by responsibility, never by size tricks.
2. Readable over clever: plain functions, type hints, short docstrings, no metaclasses or magic.
3. One service = one folder (`app/`, `mcp_server/`, `shop/`). Shared config comes from env vars only.
4. All LLM traffic goes through **Bifrost** (`LLM_BASE_URL`). Never call Ollama directly from code.
5. Ops config is code: lives under `ops/` and is baked into images (no host bind-mounts in the app
   stack) so Jenkins can deploy it through the Docker socket.
6. Every new feature needs a metric, a log line, or a trace — otherwise it is not "done".
7. Update the matching file in `docs/` when behaviour changes.

## Layout
- `app/` FastAPI + LangGraph agent + guardrails + incident console UI (HTML/CSS/JS, no build step)
- `mcp_server/` FastMCP read-only tools: PromQL, container status, container logs (Docker socket)
- `shop/` ChaiCart: shop-api + storefront, Postgres, payments mock, customer-bot (own compose)
- UI style: glassmorphism (glass only on floating surfaces, WCAG contrast, reduced-transparency fallback)
- `ops/` Bifrost, Prometheus, Grafana configs
- `ci/` Jenkins image + config-as-code; pipeline lives in root `Jenkinsfile`
- `tests/` fast unit tests (no LLM) · `evals/` DeepEval LLM evals (need the stack running)
- `docs/` one markdown per topic, indexed in `docs/README.md`

## Commands
- `uv sync` · `uv run pytest tests` · `uv run ruff check . && uv run ruff format .`
- `docker compose -f shop/docker-compose.yml up -d --build` → shop http://localhost:8001
- `docker compose up -d --build` → incident console http://localhost:8000
- Break: `docker stop chaicart-db-1` / `chaicart-payments-1`; edit `shop/config.env` + redeploy
- `uv run pytest evals` (stack must be up)

## Style
- Ruff defaults, line length 100. Imports sorted. f-strings. `httpx` for HTTP.
- Log as JSON-ish single lines via `logging`; never log secrets (guardrails redact).
- Frontend: vanilla JS modules, CSS variables, no frameworks.

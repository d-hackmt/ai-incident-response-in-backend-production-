# 02 · Setup

## Prerequisites
- Docker Desktop (Compose v2)
- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- Ollama running on the host with these models:
  ```bash
  ollama pull qwen2.5:7b-instruct   # the agent (good at tool calling)
  ollama pull llama3.1:8b           # fallback model + eval judge
  ollama pull nomic-embed-text      # embeddings for the semantic cache
  ```

## Local Python environment (for tests and evals)
```bash
uv sync            # creates .venv from pyproject.toml + uv.lock
uv run pytest tests -q
```
Dependencies live in `pyproject.toml`; `uv.lock` pins exact versions so Docker, Jenkins and
your laptop all install the same thing.

## Start the stack
```bash
docker compose up -d --build
docker compose ps            # agent, shop, bifrost should become "healthy"
```
First LLM call takes ~30 s while Ollama loads the model into the GPU.

## Start CI/CD (optional, separate stack)
```bash
docker compose -f ci/docker-compose.yml up -d --build
```
Open http://localhost:8088 (admin/admin). The `aioncall` job polls this repo every minute.

## Stop
```bash
docker compose down          # keep data
docker compose down -v       # also wipe Bifrost logs/config
```

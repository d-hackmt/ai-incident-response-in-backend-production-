# ChaiCart + On-Call AI — AI System Design on Google Cloud (branch `gcp-system-design`)

Teaching project for a YouTube crash course. **ChaiCart** is a real small shop. The **On-Call AI**
agent watches it and investigates incidents on its own. Everything runs on **Google Cloud only**
(region `us-central1`), nothing locally. `main` = old local-Docker version.

## Golden rules
1. **Simple words everywhere** (comments, docs, commands.md, narration) — teach like a kind human
   to a beginner. Short sentences. Explain every technical word the first time.
2. Every Python file stays **under 100 lines**. Readable over clever.
3. All LLM traffic goes through **Bifrost** (`LLM_BASE_URL`). The model is Ollama on a Cloud Run GPU.
4. Every command we run goes into **`commands.md`**, in order, with a one-line "Lesson".
5. Record teaching moments: `uv run python course/rec.py "what it teaches" -- <command>`
   (saves to `course/journey.jsonl`, hides billing IDs and emails).
6. Never commit the billing account ID or personal emails — they live only in `.env` (git-ignored).
7. Every feature needs a log event, metric, or trace (`app/metrics.py` -> log-based metrics).

## Layout
- `shop/` ChaiCart (shop-api, payments, customer-bot job) · `app/` agent + console UI
- `mcp_server/` read-only tools on Google APIs (Monitoring PromQL, Cloud Run, Cloud SQL, Logging)
- `infra/01..07-*.sh` gcloud steps in order · `cloudbuild/` image build + CI/CD with eval gate
- `ops/` Bifrost, OTel sidecar, Ollama image, monitoring (alerts, dashboard, log metrics)
- `evals/` DeepEval against the deployed agent · `tests/` fast unit tests · `course/` video material

## Architecture in one breath
Customers -> shop-api (public Cloud Run) -> Cloud SQL (private IP) + payments (internal).
Cloud Monitoring alert -> Pub/Sub -> agent (Cloud Run) -> MCP tools -> Google APIs;
agent -> Bifrost (+Valkey cache, OTel -> Cloud Trace) -> Ollama (L4 GPU, scale to zero).
Reports -> Firestore -> incident console.

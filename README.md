# ☕ ChaiCart + 🛡️ On-Call AI — AI System Design on Google Cloud

A real little online shop (**ChaiCart**) runs on Google Cloud. A separate **AI agent** watches it.
When something breaks, Google Cloud raises an alert, the alert lands in a mailbox (Pub/Sub), and
the agent investigates **on its own**: it checks metrics, service health, recent deploys and logs,
then writes the root cause and a safe fix. No human has to click anything.

![High level design](course/diagrams/hld.png)

## What you learn
- Designing a system where the **AI is not in the customer's path**: the shop scales with customers,
  the AI only wakes up when something breaks (so it needs very little infrastructure).
- Serverless on **Cloud Run**: autoscaling, scale-to-zero, private services, jobs.
- A private network: the database and cache have **no public address**.
- **Event-driven AI**: Cloud Monitoring → Pub/Sub → agent, with de-duplication and a cost guard.
- **LLM gateway** (Bifrost): fallback model, cache, request logs, traces.
- **Guardrails**: secrets hidden and injected instructions removed before the AI reads logs.
- **Observability**: logs, metrics, traces, dashboards, alerts — for the shop *and* the AI.
- **CI/CD with an AI exam**: a new agent version must pass evals before users see it.
- Cost choices: region, Gemini API vs your own GPU, scale-to-zero, budgets.

## Start here
1. **[commands.md](commands.md)** — every command, in order, with a short lesson for each step.
2. **[course/diagrams/](course/diagrams/)** — the HLD and LLD pictures.
3. `infra/01..07-*.sh` — the build steps, one small script each.

Everything runs in **Google Cloud Shell**: nothing to install on your computer.

## Tech stack
Cloud Run · Cloud SQL (Postgres) · Memorystore (Valkey) · Pub/Sub · Firestore · Secret Manager ·
Cloud Monitoring · Cloud Logging · Cloud Trace · Cloud Build · Artifact Registry · VPC ·
Vertex AI Gemini · LangGraph · MCP · Bifrost · DeepEval · FastAPI

> The older local-Docker version (Prometheus, Grafana, Jenkins, Ollama) lives on the `main` branch.

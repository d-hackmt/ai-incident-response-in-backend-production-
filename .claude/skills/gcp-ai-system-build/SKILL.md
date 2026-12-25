---
name: gcp-ai-system-build
description: Build, deploy and verify an AI-agent system on Google Cloud (Cloud Run, Cloud SQL, Valkey, Pub/Sub, Firestore, Vertex AI Gemini via Bifrost, Cloud Build CI/CD with evals) from scratch or a new project. Use when recreating this project elsewhere, standing up the stack in a new GCP project, or debugging it.
---

# Build an AI system on Google Cloud (the proven order)

Everything is gcloud scripts in `infra/` + Cloud Build. Record each step with
`uv run python course/rec.py "<lesson>" -- <command>` and add it to `commands.md`.
Short status checks: `bash .claude/scripts/ops.sh status|errors <svc>|smoke|ask "<q>"|break|heal <x>|wait <file>`.

## Order (≈45 min of waiting in total)
1. Project + billing + APIs + budget (Phase 1 in commands.md). Billing may be **INR** → `--budget-amount=2500INR`.
2. `infra/01-foundation.sh` registry + one service account per service, least privilege.
3. `infra/02-network.sh` VPC, subnet with Private Google Access, private service access peering.
4. `gcloud builds submit --config=cloudbuild/images.yaml` (start early, runs in parallel with 5).
5. `infra/03-data.sh` Cloud SQL (private IP, ~12 min), secrets, Valkey (PSC), Firestore.
6. `infra/05-deploy-shop.sh` then `gcloud run jobs execute customer-bot` (traffic!).
7. `infra/06-deploy-ai.sh` Bifrost (+otel sidecar), MCP (internal), agent (public console).
8. `infra/07-observe.sh` log metrics, dashboard, Pub/Sub, channel → grant → alert policies.
9. Verify: `ops.sh smoke`, `ops.sh ask "Is ChaiCart healthy?"`, `ops.sh break payments`, wait ~5 min,
   `curl $AGENT/api/incidents`, `ops.sh heal payments`. Then `gcloud builds submit --config=cloudbuild/pipeline.yaml`.

## Gotchas we already paid for (do these right the first time)
- **GPU quota** is 0 on new projects and Mumbai was auto-denied; Iowa approved. We dropped GPUs:
  **Gemini on Vertex AI** is simpler. In a new project only `gemini-3-flash-preview` and
  `gemini-3.1-pro-preview` answered, on region **global**. Test with a curl to `:generateContent` first.
- Bifrost Vertex key: `vertex_key_config {project_id: env.PROJECT_ID, region: global, auth_credentials: ""}`
  → uses the service account (ADC). Give it `roles/aiplatform.user`. Embeddings: `text-embedding-005` (768).
- Bifrost needs **internet** at startup (price list): use `--vpc-egress=private-ranges-only` for it.
  Services calling `--ingress=internal` services need `--vpc-egress=all-traffic` (+ Private Google Access).
- Bifrost semantic cache needs vector search → **Memorystore for Valkey**, not classic Redis.
  Its IP: `endpoints[0].connections[0].pscAutoConnection.ipAddress`.
- Cloud Build: `${PROJECT_ID}` inside your own substitution needs `dynamicSubstitutions: true`;
  quote anything with `${...}` inside `[...]` YAML lists; cloud-sdk:slim has no pip → `curl astral.sh/uv`;
  run uv with `UV_PYTHON_PREFERENCE=only-managed --python 3.12` so nothing compiles.
- Cloud Monitoring PromQL: always add `monitored_resource="cloud_run_revision"` (also for log-based metrics).
- Monitoring's notification robot account only exists after the first channel: create channel, then grant
  `roles/pubsub.publisher` on the topic.
- Pub/Sub push payload: use `incident.documentation.content` as the human summary.
- Background work after replying (Pub/Sub ack) on Cloud Run needs `--no-cpu-throttling`; keep task refs.
- Agent loops: Gemini Flash over-explores → **tool budget** (6 tool results, then the model without tools
  must answer) + `recursion_limit` 30. Log tool: no time window, latest 80 lines (debug logs are noisy).
- shop JSON logs with only severity+message land in `textPayload`, not `jsonPayload.message`.
- Never commit billing account ID or emails (keep in `.env`). Console screenshots: `authuser=<n>` index.

## Cost & cleanup
Idle cost ≈ Cloud SQL micro + Valkey nano + shop-api min instance. Delete when done:
`gcloud projects delete $PROJECT_ID`.

#!/usr/bin/env bash
# Step 6 — put the AI side online.
#
#   bifrost  PUBLIC   AI gateway to Gemini (Vertex AI) + its login page. Traces go out
#                     through a small "otel" helper container.
#   mcp      PRIVATE  the agent's read-only toolbox
#   agent    PUBLIC   the incident console + the AI brain
set -euo pipefail
source infra/env.sh
IMG=$IMAGE_PREFIX
SA() { echo "$1-sa@$PROJECT_ID.iam.gserviceaccount.com"; }
PRIVATE_ROADS="--network=aioncall-vpc --subnet=aioncall-subnet --vpc-egress=all-traffic"
url() { gcloud run services describe "$1" --region="$REGION" --format='value(status.url)'; }

# 1. bifrost + otel sidecar (two containers in one service)
DB_IP=$(gcloud sql instances describe chaicart-db --format='value(ipAddresses[0].ipAddress)')
CACHE_IP=$(gcloud memorystore instances describe aioncall-cache --location="$REGION" \
  --format='value(endpoints[0].connections[0].pscAutoConnection.ipAddress)')
# private-ranges-only: database + cache go through our private network,
# everything else (Gemini, Bifrost's price list) goes straight to the internet.
gcloud run deploy bifrost --region="$REGION" --service-account="$(SA bifrost)" \
  --network=aioncall-vpc --subnet=aioncall-subnet --vpc-egress=private-ranges-only --ingress=all --allow-unauthenticated \
  --min-instances=0 --max-instances=2 --timeout=600 \
  --container=bifrost --image="$IMG/bifrost:latest" --port=8080 --cpu=1 --memory=1Gi \
  --set-env-vars=BIFROST_ADMIN_USER=admin,PROJECT_ID="$PROJECT_ID",DB_HOST="$DB_IP",REDIS_ADDR="$CACHE_IP:6379" \
  --set-secrets=BIFROST_ADMIN_PASSWORD=bifrost-admin-password:latest,DB_PASSWORD=bifrost-db-password:latest \
  --container=otel --image="$IMG/otel:latest" --cpu=1 --memory=512Mi

# 2. mcp: the toolbox. Private, read-only robot account.
gcloud run deploy mcp --region="$REGION" --image="$IMG/agent:latest" \
  --service-account="$(SA mcp)" --command=python --args=-m,mcp_server.server \
  --set-env-vars=PROJECT_ID="$PROJECT_ID",REGION="$REGION" \
  --ingress=internal --allow-unauthenticated --min-instances=0 --max-instances=2

# 3. agent: console + brain. CPU stays on so background investigations can finish.
gcloud run deploy agent --region="$REGION" --image="$IMG/agent:latest" \
  --service-account="$(SA agent)" $PRIVATE_ROADS \
  --set-env-vars=MCP_URL="$(url mcp)/mcp",LLM_BASE_URL="$(url bifrost)/v1",LLM_MODEL="$LLM_MODEL",LLM_FALLBACK="$LLM_FALLBACK",SHOP_URL="$(url shop-api)",BIFROST_URL="$(url bifrost)" \
  --set-secrets=PUSH_TOKEN=pubsub-push-token:latest \
  --no-cpu-throttling --timeout=900 --ingress=all --allow-unauthenticated \
  --cpu=1 --memory=1Gi --min-instances=0 --max-instances=2

echo "Incident console: $(url agent)"
echo "Bifrost:          $(url bifrost)"

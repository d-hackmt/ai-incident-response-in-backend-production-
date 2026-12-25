#!/usr/bin/env bash
# Step 1 — the foundation: a place for our images, and one "robot account" per service.
#
# A service account is a robot user. Each service gets its own, with ONLY the
# permissions it needs. If one service is hacked, the damage stays small.
set -euo pipefail
source infra/env.sh

# 1. A private shelf for our Docker images
gcloud artifacts repositories create "$REPOSITORY" \
  --repository-format=docker --location="$REGION" \
  --description="ChaiCart + On-Call AI images"

# 2. One robot account per service
for sa in shop agent mcp bifrost; do
  gcloud iam service-accounts create "$sa-sa" --display-name="$sa service"
done

grant() {  # grant <robot> <role>
  gcloud projects add-iam-policy-binding "$PROJECT_ID" \
    --member="serviceAccount:$1-sa@$PROJECT_ID.iam.gserviceaccount.com" \
    --role="$2" --condition=None --quiet >/dev/null
  echo "  $1-sa  ->  $2"
}

# 3. Only the permissions each one needs
grant shop    roles/secretmanager.secretAccessor   # read the database password
grant mcp     roles/monitoring.viewer               # READ metrics
grant mcp     roles/logging.viewer                  # READ logs
grant mcp     roles/run.viewer                      # READ service status and deploys
grant mcp     roles/cloudsql.viewer                 # READ database status
grant agent   roles/datastore.user                  # save reports in Firestore
grant agent   roles/secretmanager.secretAccessor   # read the Pub/Sub secret word
grant bifrost roles/secretmanager.secretAccessor   # read its passwords
grant bifrost roles/cloudtrace.agent                # send traces
grant bifrost roles/aiplatform.user                 # call Gemini on Vertex AI

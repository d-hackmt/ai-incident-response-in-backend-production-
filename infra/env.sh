# Loads our settings from .env so every script uses the same project and region.
# Usage (from the repo root):  source infra/env.sh
set -a
source .env
set +a
gcloud config set project "$PROJECT_ID" >/dev/null 2>&1
echo "project=$PROJECT_ID region=$REGION"

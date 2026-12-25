#!/usr/bin/env bash
# Step 5 — put ChaiCart online.
#
#   payments      PRIVATE  (only our own services can call it)
#   shop-api      PUBLIC   (customers open it in the browser) -> talks to db + payments privately
#   customer-bot  a JOB    (runs, shops for a while, then stops)
set -euo pipefail
source infra/env.sh
IMG=$IMAGE_PREFIX
PRIVATE_ROADS="--network=aioncall-vpc --subnet=aioncall-subnet --vpc-egress=all-traffic"

# 1. payments: internal only. No public door at all.
gcloud run deploy payments --region="$REGION" --image="$IMG/shop:latest" \
  --service-account="shop-sa@$PROJECT_ID.iam.gserviceaccount.com" \
  --set-env-vars=APP=payments,GATEWAY_MODE=live \
  --ingress=internal --allow-unauthenticated \
  --cpu=1 --memory=512Mi --min-instances=0 --max-instances=5
PAYMENTS_URL=$(gcloud run services describe payments --region="$REGION" --format='value(status.url)')

# 2. shop-api: public website. The database password comes from Secret Manager.
#    min-instances=1 keeps one copy warm, so the first customer never waits.
gcloud run deploy shop-api --region="$REGION" --image="$IMG/shop:latest" \
  --service-account="shop-sa@$PROJECT_ID.iam.gserviceaccount.com" \
  --set-env-vars=APP=api,RELEASE=v2.3,PRODUCT_CACHE=on,DEBUG=false,PAYMENTS_URL="$PAYMENTS_URL" \
  --set-secrets=DATABASE_URL=shop-database-url:latest \
  $PRIVATE_ROADS --ingress=all --allow-unauthenticated \
  --cpu=1 --memory=512Mi --min-instances=1 --max-instances=10
SHOP_URL=$(gcloud run services describe shop-api --region="$REGION" --format='value(status.url)')

# 3. customer-bot: a Cloud Run JOB. One task = one pretend customer.
gcloud run jobs create customer-bot --region="$REGION" --image="$IMG/shop:latest" \
  --service-account="shop-sa@$PROJECT_ID.iam.gserviceaccount.com" \
  --command=python --args=bot.py \
  --set-env-vars=SHOP_URL="$SHOP_URL",MINUTES=30 \
  --tasks=3 --parallelism=3 --task-timeout=40m --max-retries=0

echo "ChaiCart is live: $SHOP_URL"

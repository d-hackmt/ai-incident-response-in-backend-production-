#!/usr/bin/env bash
# Step 3 — where data lives.
#
#   Cloud SQL (Postgres)  -> the shop's menu and orders, and Bifrost's request logs
#   Memorystore (Valkey)  -> a super-fast memory cache for repeated AI questions
#   Firestore             -> the AI's investigation reports
#   Secret Manager        -> passwords, kept outside the code
set -euo pipefail
source infra/env.sh
gcloud services enable memorystore.googleapis.com networkconnectivity.googleapis.com

# 1. Passwords: random, created here, stored only in Secret Manager
secret() {  # secret <name> <value>
  printf '%s' "$2" | gcloud secrets create "$1" --data-file=- --replication-policy=automatic
}
SHOP_PW=$(openssl rand -hex 16)
BIFROST_PW=$(openssl rand -hex 16)

# 2. Cloud SQL: a small Postgres with NO public address (private network only)
gcloud sql instances create chaicart-db \
  --database-version=POSTGRES_17 --edition=ENTERPRISE --tier=db-f1-micro \
  --region="$REGION" --network=aioncall-vpc --no-assign-ip \
  --storage-size=10 --availability-type=zonal
gcloud sql databases create shop --instance=chaicart-db
gcloud sql databases create bifrost --instance=chaicart-db
gcloud sql users create chaicart --instance=chaicart-db --password="$SHOP_PW"
gcloud sql users create bifrost --instance=chaicart-db --password="$BIFROST_PW"
DB_IP=$(gcloud sql instances describe chaicart-db --format='value(ipAddresses[0].ipAddress)')

secret shop-database-url "postgresql://chaicart:$SHOP_PW@$DB_IP:5432/shop"
secret bifrost-db-password "$BIFROST_PW"
secret bifrost-admin-password "$(openssl rand -hex 12)"
secret pubsub-push-token "$(openssl rand -hex 16)"

# 3. Memorystore for Valkey: a small cache, reached privately through our network
gcloud network-connectivity service-connection-policies create memorystore-policy \
  --network=aioncall-vpc --region="$REGION" --service-class=gcp-memorystore \
  --subnets="https://www.googleapis.com/compute/v1/projects/$PROJECT_ID/regions/$REGION/subnetworks/aioncall-subnet"
gcloud memorystore instances create aioncall-cache \
  --location="$REGION" --engine-version=VALKEY_8_0 --node-type=shared-core-nano \
  --shard-count=1 --replica-count=0 --mode=cluster-disabled \
  --psc-auto-connections="network=projects/$PROJECT_ID/global/networks/aioncall-vpc,projectId=$PROJECT_ID"

# 4. Firestore: a simple document database for incident reports
gcloud firestore databases create --location="$REGION" --type=firestore-native

echo "database private IP: $DB_IP"

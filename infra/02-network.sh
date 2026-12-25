#!/usr/bin/env bash
# Step 2 — our own private network (VPC).
#
# Think of it as a private road system inside Google. The database, the cache and
# the AI model live ONLY on these private roads: they have no public address,
# so nobody on the internet can even knock on their door.
set -euo pipefail
source infra/env.sh

# 1. The network and one subnet (a block of private addresses) in our region
gcloud compute networks create aioncall-vpc --subnet-mode=custom
gcloud compute networks subnets create aioncall-subnet \
  --network=aioncall-vpc --region="$REGION" --range=10.10.0.0/24 \
  --enable-private-ip-google-access   # reach Google APIs without the public internet

# 2. A reserved address block for Google-managed services (Cloud SQL, Memorystore)
gcloud compute addresses create google-managed-services \
  --global --purpose=VPC_PEERING --prefix-length=20 --network=aioncall-vpc

# 3. Connect that block to our network ("private service access")
gcloud services vpc-peerings connect \
  --service=servicenetworking.googleapis.com \
  --ranges=google-managed-services --network=aioncall-vpc

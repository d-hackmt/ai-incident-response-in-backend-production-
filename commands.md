# Commands — in the order we run them

Every command used to build ChaiCart + On-Call AI on Google Cloud, in order.
Run them in **Git Bash** (Windows) or any Linux/macOS terminal from the repo root.
Values below are the real ones from this build; change `PROJECT_ID` for your own run.

```bash
# values used everywhere below (also in .env)
export PROJECT_ID=system-design-1225-18032
export PROJECT_NUMBER=555677989757
export REGION=us-central1        # see 1.6: why Iowa
export BILLING_ACCOUNT=XXXXXX-XXXXXX-XXXXXX   # from: gcloud billing accounts list
```

---

## Phase 1 — Google Cloud project, billing, APIs, budget

### 1.1 Log in and pick the account
```bash
gcloud auth login                                   # opens the browser once
gcloud config set account you@example.com
```

### 1.2 Create the project and link billing
```bash
gcloud projects create $PROJECT_ID --name="system design"
gcloud billing projects link $PROJECT_ID --billing-account=$BILLING_ACCOUNT
gcloud config set project $PROJECT_ID
gcloud config set compute/zone us-central1-a
gcloud config set run/region $REGION
```

### 1.3 Turn on every API the system uses
```bash
gcloud services enable \
  run.googleapis.com sqladmin.googleapis.com redis.googleapis.com \
  pubsub.googleapis.com secretmanager.googleapis.com artifactregistry.googleapis.com \
  cloudbuild.googleapis.com monitoring.googleapis.com logging.googleapis.com \
  cloudtrace.googleapis.com firestore.googleapis.com compute.googleapis.com \
  vpcaccess.googleapis.com servicenetworking.googleapis.com iam.googleapis.com \
  cloudresourcemanager.googleapis.com billingbudgets.googleapis.com cloudquotas.googleapis.com

gcloud services list --enabled          # check
```

| API | Used for |
|---|---|
| Cloud Run | shop-api, payments, agent, MCP, Bifrost, Ollama (GPU) |
| Cloud SQL | ChaiCart's Postgres |
| Memorystore (redis) | product cache + Bifrost semantic cache |
| Pub/Sub | alert → agent events |
| Secret Manager | DB password, Bifrost admin password |
| Artifact Registry | our Docker images |
| Cloud Build | CI/CD pipeline with the eval gate |
| Monitoring / Logging / Trace | metrics + alerts, logs, LLM traces |
| Firestore | investigation reports |
| Compute / VPC access / Service networking | private network for Cloud SQL + Redis |
| IAM / Resource Manager | service accounts and roles |
| Billing budgets / Cloud Quotas | budget alert, GPU quota request |

### 1.4 Budget alert (billing account is in INR)
```bash
gcloud billing accounts describe $BILLING_ACCOUNT --format="value(currencyCode)"   # -> INR

gcloud billing budgets create --billing-account=$BILLING_ACCOUNT \
  --display-name="system-design budget" --budget-amount=2500INR \
  --filter-projects=projects/$PROJECT_NUMBER \
  --threshold-rule=percent=0.5 --threshold-rule=percent=0.9 --threshold-rule=percent=1.0
```
> Lesson: a budget only **emails** you — it does not stop spending. Always tear down after a demo.

### 1.5 GPU quota for Ollama on Cloud Run
New projects start with **0 GPUs**. Trying to deploy shows the error:
```bash
gcloud run deploy ollama --image=ollama/ollama:latest --region=$REGION \
  --gpu=1 --gpu-type=nvidia-l4 --no-gpu-zonal-redundancy \
  --cpu=4 --memory=16Gi --min-instances=0 --max-instances=1 --port=11434 \
  --no-allow-unauthenticated
# ERROR: You do not have quota for using GPUs without zonal redundancy.
```
Request 1 × L4 (Cloud Quotas API — same as the "Edit quota" button in the console):
```bash
curl -X POST -H "Authorization: Bearer $(gcloud auth print-access-token)" \
  -H "Content-Type: application/json" \
  "https://cloudquotas.googleapis.com/v1/projects/$PROJECT_ID/locations/global/quotaPreferences?quotaPreferenceId=cloudrun-l4-us-central1" \
  -d '{
    "service": "run.googleapis.com",
    "quotaId": "NvidiaL4GpuAllocNoZonalRedundancyPerProjectRegion",
    "dimensions": {"region": "us-central1"},
    "quotaConfig": {"preferredValue": "1"},
    "justification": "One Ollama LLM instance on Cloud Run (scale to zero) for a course.",
    "contactEmail": "you@example.com"
  }'

# check status: grantedValue becomes "1" when approved
curl -s -H "Authorization: Bearer $(gcloud auth print-access-token)" \
  "https://cloudquotas.googleapis.com/v1/projects/$PROJECT_ID/locations/global/quotaPreferences/cloudrun-l4-us-central1"
```
> Lesson: GPUs are scarce — quota is a real production constraint. Plan for it days ahead.

### 1.6 What really happened — and how we picked the region
We first asked for a GPU in **Mumbai (asia-south1)**. Google said no in 2 seconds:
`"stateDetail": "Quota request denied"`. New projects have no payment history, so Google
is careful with GPUs. We asked again for **Iowa (us-central1)** → `"Quota request approved to 1"`.

So we run **everything in us-central1**:

| What we care about | Mumbai | Iowa (us-central1) |
|---|---|---|
| Close to Indian users (fast pages) | ✅ best | ❌ ~250 ms further |
| Price | normal | ✅ among the cheapest regions |
| GPU for our AI model | ❌ denied | ✅ approved |
| Every service we need | ✅ | ✅ |

> Lesson: picking a region is a trade-off. A real Indian shop would keep its website in
> Mumbai for speed. For learning, cost and "can I get a GPU?" win — so Iowa.

```bash
gcloud config set run/region us-central1
gcloud config set compute/zone us-central1-a
```

### 1.7 First GPU test: Ollama on Cloud Run
```bash
gcloud run deploy ollama --image=ollama/ollama:latest --region=$REGION \
  --gpu=1 --gpu-type=nvidia-l4 --no-gpu-zonal-redundancy \
  --cpu=4 --memory=16Gi --min-instances=0 --max-instances=1 --concurrency=4 \
  --port=11434 --no-allow-unauthenticated \
  --set-env-vars=OLLAMA_HOST=0.0.0.0:11434 --timeout=600

# talk to it (it is private, so we send our identity token)
URL=$(gcloud run services describe ollama --region=$REGION --format='value(status.url)')
curl -H "Authorization: Bearer $(gcloud auth print-identity-token)" $URL/api/version
```
> Lesson: `--min-instances=0` means **no GPU is running (and no bill) when nobody asks**.
> The price: the first request waits while Google starts a GPU machine ("cold start").

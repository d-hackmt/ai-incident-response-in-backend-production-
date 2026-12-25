#!/usr/bin/env bash
# Step 7 — eyes and ears: metrics, a dashboard, alerts, and the alert -> AI pipeline.
#
#   log-based metrics  count the agent's JSON log lines (guardrail hits, tool calls...)
#   dashboard          one screen for the shop, the AI agent and the AI model
#   Pub/Sub            a mailbox: Cloud Monitoring drops alerts in, the agent picks them up
#   alert rules        "shop has errors", "shop is slow", "secret leaked in logs"
set -euo pipefail
source infra/env.sh
API="https://monitoring.googleapis.com/v3/projects/$PROJECT_ID"
AUTH="Authorization: Bearer $(gcloud auth print-access-token)"

# 1. Log-based metrics
for f in ops/monitoring/metric-*.yaml; do
  gcloud logging metrics create "$(basename "$f" .yaml | sed 's/metric-//')" --config-from-file="$f"
done

# 2. The dashboard
gcloud monitoring dashboards create --config-from-file=ops/monitoring/dashboard.json

# 3. The mailbox (Pub/Sub topic) and the delivery to our agent (push subscription)
gcloud pubsub topics create incidents
AGENT_URL=$(gcloud run services describe agent --region="$REGION" --format='value(status.url)')
TOKEN=$(gcloud secrets versions access latest --secret=pubsub-push-token)
gcloud pubsub subscriptions create incidents-to-agent --topic=incidents \
  --push-endpoint="$AGENT_URL/api/pubsub/alerts?token=$TOKEN" --ack-deadline=60

# 4. A notification channel = "send alerts to the incidents mailbox"
CHANNEL=$(curl -s -X POST -H "$AUTH" -H "Content-Type: application/json" "$API/notificationChannels" \
  -d "{\"type\":\"pubsub\",\"displayName\":\"AI on-call agent\",\"labels\":{\"topic\":\"projects/$PROJECT_ID/topics/incidents\"}}" \
  | python -c "import json,sys; print(json.load(sys.stdin)['name'])")
echo "channel: $CHANNEL"

# Now Cloud Monitoring's own robot exists (creating the channel made it).
# It needs permission to post into our mailbox.
gcloud pubsub topics add-iam-policy-binding incidents \
  --member="serviceAccount:service-$PROJECT_NUMBER@gcp-sa-monitoring-notification.iam.gserviceaccount.com" \
  --role=roles/pubsub.publisher


# 5. The alert rules, each wired to the AI agent's mailbox
for f in ops/monitoring/alert-*.json; do
  python -c "import json,sys; p=json.load(open(sys.argv[1])); p['notificationChannels']=[sys.argv[2]]; print(json.dumps(p))" \
    "$f" "$CHANNEL" > /tmp/policy.json
  curl -s -X POST -H "$AUTH" -H "Content-Type: application/json" "$API/alertPolicies" -d @/tmp/policy.json \
    | python -c "import json,sys; d=json.load(sys.stdin); print('alert:', d.get('displayName', d))"
done

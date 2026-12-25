#!/usr/bin/env bash
# Claude's helper: short, token-cheap answers about the GCP system.
#   bash .claude/scripts/ops.sh status | errors <svc> [min] | smoke | ask "<question>"
#                               break <scenario> | heal <scenario> | wait <task-output-file>
# scenarios: db (stop Cloud SQL), payments (sandbox mode), cache (PRODUCT_CACHE=off), debug (DEBUG=true)
set -uo pipefail
cd "$(dirname "$0")/../.." && source infra/env.sh >/dev/null
url() { gcloud run services describe "$1" --region="$REGION" --format='value(status.url)' 2>/dev/null; }

case "${1:-status}" in
  status)
    gcloud run services list --region="$REGION" \
      --format='table[no-heading](metadata.name,status.conditions[0].status,status.latestReadyRevisionName)'
    gcloud sql instances list --format='value(name,state,settings.activationPolicy)'
    curl -s "$(url agent)/api/incidents" 2>/dev/null | python -c \
      "import json,sys; [print('incident:', i['title'], i['state'], i.get('status')) for i in json.load(sys.stdin)[:5]]" 2>/dev/null
    ;;
  errors)  # errors <service> [minutes]
    gcloud logging read "resource.labels.service_name=\"$2\" AND severity>=WARNING" \
      --freshness="${3:-15}m" --limit=8 --format='value(timestamp.date("%H:%M:%S"),severity,jsonPayload.message,textPayload)' \
      | cut -c1-220
    ;;
  smoke)
    S=$(url shop-api); A=$(url agent)
    echo "menu:  $(curl -s -o /dev/null -w '%{http_code} %{time_total}s' "$S/api/products")"
    echo "order: $(curl -s -X POST "$S/api/checkout" -H 'content-type: application/json' -d '{"items":{"1":1}}' | head -c 80)"
    echo "agent: $(curl -s "$A/health")"
    ;;
  ask)  # ask "<question>"  -> tools used + final answer only
    curl -sN -X POST "$(url agent)/api/investigate" -H 'content-type: application/json' \
      -d "{\"question\": \"$2\"}" | python -c "
import json,sys
for line in sys.stdin:
    e=json.loads(line)
    if e['type']=='tool_call': print('TOOL', e['tool'], json.dumps(e['args'])[:120])
    elif e['type'] in ('answer','error'): print(e['type'].upper()+':', e['text'].replace(chr(10),' | ')[:900])
    elif e['type']=='done': print('DONE', e['seconds'],'s')"
    ;;
  break|heal)  # break|heal <scenario>
    on=$([ "$1" = break ] && echo 1 || echo 0)
    case "$2" in
      db)       gcloud sql instances patch chaicart-db --activation-policy="$([ $on = 1 ] && echo NEVER || echo ALWAYS)" --quiet 2>&1 | tail -1 ;;
      payments) gcloud run services update payments --region="$REGION" --update-env-vars="GATEWAY_MODE=$([ $on = 1 ] && echo sandbox || echo live)" --quiet 2>&1 | tail -1 ;;
      cache)    gcloud run services update shop-api --region="$REGION" --update-env-vars="PRODUCT_CACHE=$([ $on = 1 ] && echo off || echo on)" --quiet 2>&1 | tail -1 ;;
      debug)    gcloud run services update shop-api --region="$REGION" --update-env-vars="DEBUG=$([ $on = 1 ] && echo true || echo false)" --quiet 2>&1 | tail -1 ;;
    esac
    ;;
  wait)  # wait <task-output-file>: block until it has content, print the tail
    until grep -q "exited with code" "$2" 2>/dev/null; do sleep 15; done; tail -15 "$2"
    ;;
esac

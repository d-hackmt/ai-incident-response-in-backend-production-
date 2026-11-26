# 📝 Assignment — Make the agent investigate automatically

## The problem
Today a human must notice the red alert in the incident console and click **Investigate**.
At 3 AM nobody is watching. Real AIOps closes the loop: **alert fires → agent investigates →
report is waiting for the on-call engineer when they wake up.**

## Your task
When Prometheus fires an alert, the agent must start an investigation on its own and the result
must appear in the incident console without any click.

```
Prometheus ──(alert fires)──▶ Alertmanager ──(webhook)──▶ agent /api/alerts/webhook
                                                              │
                                                   runs the LangGraph investigation
                                                              │
                                                   stores the report ──▶ shown in the UI
```

## Steps (suggested)
1. **Add Alertmanager** to `docker-compose.yml` (`prom/alertmanager`, port 9093) and bake an
   `alertmanager.yml` into its image (same `dockerfile_inline` pattern as Prometheus).
   Route every alert to a webhook receiver: `url: http://agent:8000/api/alerts/webhook`.
2. **Point Prometheus at Alertmanager** — add an `alerting:` block to `prometheus.yml`.
3. **Add the webhook endpoint** in `app/main.py`. Alertmanager POSTs JSON with an `alerts` list;
   for each alert with `status == "firing"`, build a question from `labels.alertname` and
   `annotations.summary`.
4. **Run the investigation in the background** (`asyncio.create_task`) — the webhook must return
   quickly. Reuse `stream_investigation()` from `app/investigate.py` and keep the events.
5. **Store reports** in memory (a dict keyed by alert name) and expose `GET /api/reports`.
6. **Show them in the UI**: under each alert card, show "🤖 Auto-investigated" with the
   conclusion and a link to expand the timeline.

## Rules you must handle
- **De-duplicate**: Alertmanager re-sends firing alerts (`repeat_interval`). Don't investigate the
  same alert twice within 10 minutes.
- **Cost guard**: at most one investigation at a time. Queue or skip the rest, and count skipped
  ones in a Prometheus counter `agent_auto_investigations_total{result="skipped"}`.
- **Resolved alerts**: when Alertmanager sends `status: "resolved"`, mark the report resolved.

## Acceptance criteria
- [ ] `docker stop chaicart-db-1` → within ~1 minute an auto-investigation report appears in the
      console with the correct root cause, with **zero clicks**.
- [ ] Stopping the DB for 5 minutes triggers **one** investigation, not five.
- [ ] `docker start chaicart-db-1` → report marked resolved.
- [ ] New metric visible in Grafana.
- [ ] Every Python file still < 100 lines; `uv run pytest tests` passes.

## Bonus
- Post the report to a Slack/Discord webhook as well.
- Add an eval: "alert payload in → correct root cause out".
- Think: which alerts should **not** be auto-investigated? (Hint: the agent's own `AgentFailing`.)

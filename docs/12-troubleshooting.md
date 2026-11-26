# 12 · Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| Bifrost: `connection to private IP … is not allowed` | SSRF protection blocks `host.docker.internal` | `"allow_private_network": true` in the provider's `network_config` |
| Bifrost: `virtual key is required` | Auth enabled → inference needs a key by default | `"enforce_auth_on_inference": false` in `client` |
| Bifrost: `open /app/state/config.db: permission denied` | Image runs as uid 1000, volume dir owned by root | Image creates + chowns `/app/state` (see compose) |
| Prometheus target `bifrost` DOWN (401) | `/metrics` is behind dashboard auth | `basic_auth` in `prometheus.yml` |
| First answer takes 30+ s | Ollama loading the model into GPU | Warm up with one question; normal after |
| Agent answer has no numbers | Prometheus has < 1 min of data after a chaos switch | Wait ~20 s after breaking the shop |
| `failed to solve … uv sync` / `dns error` while building | Flaky DNS to PyPI/Docker Hub, or parallel builds of one image | Retry; only `mcp` has `build:` (agent reuses the image) |
| Agent: `no container for service` | ChaiCart stack not running | `docker compose -f shop/docker-compose.yml up -d` |
| Alerts never fire | Prometheus can't reach the shop on the host | Check target `shop` at http://localhost:9090/targets |
| Agent misses a config change | Startup log line not in view | `container_logs` returns startup + recent lines; check `shop/config.env` |
| Jenkins build can't reach `host.docker.internal` | Linux host without Docker Desktop | `extra_hosts: host-gateway` (already set) |
| Config change in `ops/bifrost/config.json` ignored | Config DB in the volume keeps old values | `docker compose down -v` then up |

Useful commands:
```bash
docker compose logs -f agent            # agent + guardrail logs
docker compose logs bifrost | tail      # gateway errors
curl localhost:8000/metrics | grep agent_
curl -u admin:aioncall-demo localhost:8081/metrics | grep bifrost_
```

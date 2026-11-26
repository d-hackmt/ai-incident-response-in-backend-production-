# 03 · Docker

## Two stacks
- `docker-compose.yml` — the On-Call AI platform (what we teach).
- `shop/docker-compose.yml` — ChaiCart, project name `chaicart`. Separate network, separate
  lifecycle, like a different team's service. The platform reaches it only via its published
  port (Prometheus scrape) and the Docker API (read-only status/logs).

## One image, two services
`mcp` and `agent` share **one** Python image (`Dockerfile`). Compose only changes the
`command`. One build, one vulnerability scan, one version tag.

```dockerfile
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project   # cached layer: deps change rarely
COPY app ./app ...                                   # code changes often -> cheap rebuild
USER appuser                                         # never run as root
```

Only `mcp` has `build: .`; `agent` reuses the image (`pull_policy: never`). This avoids two
parallel builds of the same image.

## Configs are baked into images
```yaml
prometheus:
  build:
    context: ./ops/prometheus
    dockerfile_inline: |
      FROM prom/prometheus:latest
      COPY prometheus.yml alerts.yml /etc/prometheus/
```
Why not bind-mount `./ops/prometheus:/etc/prometheus`? Because **Jenkins** deploys through the
Docker socket: a bind mount path would point to Jenkins' filesystem, not the host. Baking config
into the image makes every deploy self-contained and versioned — the same idea as
"immutable infrastructure".

## Versioned releases
`image: aioncall-python:${IMAGE_TAG:-latest}`. Jenkins sets `IMAGE_TAG=build-<n>`, so every
release is a distinct image and rollback is just `IMAGE_TAG=<old> docker compose up -d`.

## Health checks
`agent` and `shop` expose `/health`; compose healthchecks + `docker compose up --wait` mean a
deploy only "succeeds" when services are actually healthy.

## State
Only Bifrost has state (`bifrost-state` volume: config DB + request logs). Everything else is
stateless and can be recreated any time.

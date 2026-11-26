"""Logging + Prometheus metrics for the shop (what any normal web service would have)."""

import logging
import time

from fastapi import FastAPI, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

REQUESTS = Counter("shop_requests_total", "HTTP requests", ["endpoint", "status"])
LATENCY = Histogram("shop_request_latency_seconds", "HTTP latency", ["endpoint"])


def setup_logging(debug: bool) -> logging.Logger:
    """Libraries log at INFO; DEBUG only turns up our own logger (like real apps scope it)."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    log = logging.getLogger("shop-api")
    log.setLevel(logging.DEBUG if debug else logging.INFO)
    return log


def instrument(app: FastAPI) -> None:
    """Count and time every /api request; expose /metrics for Prometheus."""

    @app.middleware("http")
    async def measure(request: Request, call_next):
        start, path = time.perf_counter(), request.url.path
        response = await call_next(request)
        if path.startswith("/api/"):
            REQUESTS.labels(path, str(response.status_code)).inc()
            LATENCY.labels(path).observe(time.perf_counter() - start)
        return response

    @app.get("/metrics", include_in_schema=False)
    def metrics() -> Response:
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

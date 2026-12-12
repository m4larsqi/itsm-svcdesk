# ai-generated: 100% - Codex implemented Prometheus request timing and bounded labels
from time import perf_counter

from prometheus_client import CollectorRegistry, Histogram

REGISTRY = CollectorRegistry()
REQUEST_DURATION = Histogram(
    "http_server_request_duration_seconds",
    "Duration of completed HTTP requests in seconds",
    ("http_request_method", "http_route", "http_response_status_code"),
    buckets=(
        0.005, 0.008, 0.012, 0.016, 0.02, 0.025, 0.03, 0.04, 0.05, 0.06,
        0.065, 0.07, 0.075, 0.08, 0.085, 0.09, 0.095, 0.1, 0.105, 0.11,
        0.115, 0.12, 0.125, 0.13, 0.14, 0.15, 0.2, 0.3, 1, 3,
    ),
    registry=REGISTRY,
)
METHODS = frozenset({"GET", "HEAD", "POST", "PUT", "DELETE", "CONNECT", "OPTIONS", "TRACE", "PATCH"})


class RequestMetrics:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["path"] == "/metrics":
            await self.app(scope, receive, send)
            return
        started = perf_counter()
        observed = False

        def observe(status):
            route = getattr(scope.get("route"), "path", "unmatched")
            method = scope["method"]
            REQUEST_DURATION.labels(method if method in METHODS else "_OTHER", route, str(status)).observe(
                perf_counter() - started
            )

        async def send_with_metrics(message):
            nonlocal observed
            if message["type"] == "http.response.start":
                observe(message["status"])
                observed = True
            await send(message)

        try:
            await self.app(scope, receive, send_with_metrics)
        except Exception:
            if not observed:
                observe(500)
            raise

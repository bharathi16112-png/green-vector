"""
Prometheus metrics helpers for Green Vector.

Provides:
 - REQUEST_COUNT: Counter(method, endpoint, status)
 - REQUEST_LATENCY: Histogram(endpoint)
 - ACTIVE_DB_CONNECTIONS: Gauge
 - LLM_CALL_COUNT: Counter(model)
 - LLM_LATENCY: Histogram(model)

Also offers:
 - RequestMetricsMiddleware: ASGI middleware to instrument HTTP requests
 - llm_timer(model): context manager to measure LLM calls
 - get_metrics() -> (bytes, content_type)

All imports are lazy and this module gracefully no-ops when prometheus_client
is not installed so the application continues to function.
"""
from __future__ import annotations

import logging
import time
from contextlib import contextmanager
from typing import Tuple

logger = logging.getLogger(__name__)

# Attempt to import prometheus_client; provide no-op fallbacks if missing.
try:
    from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
    PROM_AVAILABLE = True
except Exception:
    PROM_AVAILABLE = False

    class _Noop:
        def __init__(self, *args, **kwargs):
            pass

        def labels(self, *args, **kwargs):
            return self

        def inc(self, *args, **kwargs):
            return None

        def observe(self, *args, **kwargs):
            return None

        def set(self, *args, **kwargs):
            return None

    Counter = Histogram = Gauge = _Noop  # type: ignore


# ---------------------------------------------------------------------------
# Metric definitions
# ---------------------------------------------------------------------------
if PROM_AVAILABLE:
    REQUEST_COUNT = Counter(
        "gv_http_requests_total",
        "Total HTTP requests",
        ["method", "endpoint", "status"],
    )

    REQUEST_LATENCY = Histogram(
        "gv_http_request_latency_seconds",
        "HTTP request latency in seconds",
        ["endpoint"],
    )

    ACTIVE_DB_CONNECTIONS = Gauge(
        "gv_db_active_connections",
        "Number of active DB connections",
    )

    LLM_CALL_COUNT = Counter(
        "gv_llm_calls_total",
        "Total LLM calls",
        ["model"],
    )

    LLM_LATENCY = Histogram(
        "gv_llm_latency_seconds",
        "LLM call latency in seconds",
        ["model"],
    )
else:
    REQUEST_COUNT = Counter()
    REQUEST_LATENCY = Histogram()
    ACTIVE_DB_CONNECTIONS = Gauge()
    LLM_CALL_COUNT = Counter()
    LLM_LATENCY = Histogram()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _normalize_endpoint(path: str) -> str:
    """Normalize endpoint path for metric cardinality control.

    Strips IDs by replacing UUID-like and numeric segments with :id.
    """
    import re

    # replace UUIDs
    s = re.sub(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", ":id", path, flags=re.I)
    # replace simple numeric ids
    s = re.sub(r"/\d+(?=/|$)", "/:id", s)
    return s


def observe_request(method: str, path: str, status: int, elapsed_seconds: float) -> None:
    endpoint = _normalize_endpoint(path)
    try:
        REQUEST_COUNT.labels(method=method, endpoint=endpoint, status=str(status)).inc()
        REQUEST_LATENCY.labels(endpoint=endpoint).observe(elapsed_seconds)
    except Exception:
        # Fail silently to avoid crashing request handling
        logger.debug("Prometheus observe_request no-op or failure", exc_info=True)


def set_db_active_connections(n: int) -> None:
    try:
        ACTIVE_DB_CONNECTIONS.set(n)
    except Exception:
        logger.debug("Prometheus set_db_active_connections no-op or failure", exc_info=True)


@contextmanager
def llm_timer(model: str):
    """Context manager to time LLM calls.

    Usage:
        with llm_timer("gemini-2.0"):
            response = await llm_call(...)
    """
    start = time.perf_counter()
    try:
        LLM_CALL_COUNT.labels(model=model).inc()
    except Exception:
        pass
    try:
        yield
    finally:
        elapsed = time.perf_counter() - start
        try:
            LLM_LATENCY.labels(model=model).observe(elapsed)
        except Exception:
            logger.debug("Prometheus llm_timer observe no-op or failure", exc_info=True)


# ---------------------------------------------------------------------------
# ASGI Middleware for requests
# ---------------------------------------------------------------------------
try:
    from starlette.middleware.base import BaseHTTPMiddleware
    from starlette.requests import Request
except Exception:
    BaseHTTPMiddleware = object  # type: ignore


class RequestMetricsMiddleware(BaseHTTPMiddleware):
    """Middleware that records request counts and latency using Prometheus metrics.

    This middleware is optional; registering it when `prometheus_client` is not
    installed will be harmless (no-op behaviour).
    """

    async def dispatch(self, request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        elapsed = time.perf_counter() - start
        try:
            path = request.url.path
            observe_request(request.method, path, response.status_code, elapsed)
        except Exception:
            logger.debug("RequestMetricsMiddleware observation failed", exc_info=True)
        return response


# ---------------------------------------------------------------------------
# Export helper
# ---------------------------------------------------------------------------

def get_metrics() -> Tuple[bytes, str]:
    """Return Prometheus metrics payload and content type.

    Returns empty payload when prometheus_client is not available.
    """
    if not PROM_AVAILABLE:
        return b"", "text/plain; charset=utf-8"
    try:
        payload = generate_latest()
        return payload, CONTENT_TYPE_LATEST
    except Exception:
        logger.exception("Failed to generate Prometheus metrics")
        return b"", "text/plain; charset=utf-8"

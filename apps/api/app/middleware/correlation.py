import logging
import uuid
import contextvars
from typing import Optional

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.types import ASGIApp

correlation_id_var: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar("correlation_id", default=None)


class CorrelationIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        cid = correlation_id_var.get()
        if cid:
            record.correlation_id = cid
        return True


class CorrelationIDMiddleware(BaseHTTPMiddleware):
    """Middleware that ensures every HTTP request has a correlation id.

    Behaviour:
      - Uses `X-Correlation-ID` or `X-Request-ID` header if present
      - Otherwise generates `corr-<hex8>` id
      - Exposes id via `correlation_id_var` contextvar for logs and downstream code
      - Attaches `request.state.correlation_id` for handler access
    """

    def __init__(self, app: ASGIApp):
        super().__init__(app)

    async def dispatch(self, request: Request, call_next):
        header = request.headers.get("x-correlation-id") or request.headers.get("x-request-id")
        correlation_id = header or f"corr-{uuid.uuid4().hex[:8]}"
        token = correlation_id_var.set(correlation_id)
        # make available on request.state for handlers
        request.state.correlation_id = correlation_id
        try:
            response = await call_next(request)
            # Echo correlation id back to client
            if "x-correlation-id" not in response.headers:
                response.headers["x-correlation-id"] = correlation_id
            return response
        finally:
            correlation_id_var.reset(token)


def attach_logging_filter():
    """Attach the CorrelationIdFilter to the root logger handler(s)."""
    root = logging.getLogger()
    filt = CorrelationIdFilter()
    # Attach to existing handlers to ensure JSONFormatter sees it
    for h in root.handlers:
        h.addFilter(filt)
    # Also ensure future handlers get it by adding to the logger
    root.addFilter(filt)

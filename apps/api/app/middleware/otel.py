import logging
from typing import Optional
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.types import ASGIApp

logger = logging.getLogger(__name__)


def init_tracing(settings) -> None:
    """Initialise OpenTelemetry tracer provider and exporter.

    If `settings.otel_exporter_endpoint` is empty or the otel packages are
    unavailable, this function gracefully no-ops and logs a warning.
    """
    try:
        if not settings.otel_exporter_endpoint:
            logger.info("OpenTelemetry exporter endpoint not set — telemetry no-op")
            return

        # Lazy imports to avoid hard dependency at import time
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor
        from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
        from opentelemetry.propagate import set_global_textmap
        from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator

        resource = Resource.create({"service.name": "green-vector-api"})
        provider = TracerProvider(resource=resource)

        exporter = OTLPSpanExporter(endpoint=settings.otel_exporter_endpoint, insecure=True)
        processor = BatchSpanProcessor(exporter)
        provider.add_span_processor(processor)

        # Set global provider and propagator
        import opentelemetry.trace as trace

        trace.set_tracer_provider(provider)
        set_global_textmap(TraceContextTextMapPropagator())

        logger.info("OpenTelemetry initialized with endpoint %s", settings.otel_exporter_endpoint)
    except Exception as exc:
        logger.warning("Failed to initialize OpenTelemetry; telemetry disabled: %s", exc)


class RequestTracingMiddleware(BaseHTTPMiddleware):
    """Starts a request span for each incoming HTTP request.

    Behaviour:
      - Extracts traceparent using the global propagator (no-op if not set)
      - Starts a span named {method} {path}
      - Sets attributes: http.method, http.path, http.status_code (on response)
      - Adds correlation_id and execution_id attributes when available on request.state
    """

    def __init__(self, app: ASGIApp):
        super().__init__(app)

    async def dispatch(self, request: Request, call_next):
        try:
            from opentelemetry import trace
            from opentelemetry.propagate import extract
        except Exception:
            # OTel not available — just call through
            return await call_next(request)

        tracer = trace.get_tracer(__name__)

        # Extract parent context from incoming headers
        ctx = extract(request.headers)

        # Start a span for this request
        span_name = f"HTTP {request.method} {request.url.path}"
        with tracer.start_as_current_span(span_name, context=ctx) as span:
            span.set_attribute("http.method", request.method)
            span.set_attribute("http.path", request.url.path)

            # Add correlation_id and execution_id if request.state has them
            corr = getattr(request.state, "correlation_id", None)
            if corr:
                span.set_attribute("correlation_id", corr)
            exec_id = getattr(request.state, "execution_id", None)
            if exec_id:
                span.set_attribute("execution_id", exec_id)

            response = await call_next(request)

            span.set_attribute("http.status_code", response.status_code)
            return response

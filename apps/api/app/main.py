import json
import logging
import logging.config
import re
import subprocess
import traceback
import uuid
from asyncio import get_event_loop
from contextlib import asynccontextmanager
from functools import partial

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.api.routers import admin, auth, missions
from app.core.config import settings
from app.schemas.responses.error import ErrorResponse
from app.middleware.correlation import CorrelationIDMiddleware, attach_logging_filter
from app.middleware.otel import init_tracing, RequestTracingMiddleware
from app.services.metrics import RequestMetricsMiddleware


# ---------------------------------------------------------------------------
# Structured JSON Logging
# Enables log aggregation in Cloud Logging, Datadog, etc.
# Every log line is a JSON object with standard fields + optional extras
# (mission_id, execution_id, workflow_version) set by individual services.
# ---------------------------------------------------------------------------

class _JSONFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        log: dict = {
            "timestamp": self.formatTime(record),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        # Propagate structured extras set by services via extra={...}
        for field in (
            "mission_id", "execution_id", "workflow_version", "agent",
            # Module 06 additions
            "audit_id", "correlation_id", "dispatcher", "decision",
            "rows_deleted", "record_id", "count", "events",
            # Module 06.5 — error handler fields
            "status_code", "error", "detail", "request_path", "request_method",
            "exception_type", "request_id",
            # Module 07 — agent observability fields
            "agent_name", "duration_ms",
        ):
            if hasattr(record, field):
                log[field] = getattr(record, field)
        if record.exc_info:
            log["exception"] = self.formatException(record.exc_info)
        return json.dumps(log)


def _configure_logging() -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(_JSONFormatter())
    logging.basicConfig(level=logging.INFO, handlers=[handler], force=True)


_configure_logging()

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Lifespan — startup / shutdown (Module 06)
# Initialises database tables on startup so the app works out-of-the-box
# without requiring a manual migration step in development.
# In production, Alembic manages schema changes — create_all_tables() is safe
# to call in both environments (CREATE TABLE IF NOT EXISTS semantics).
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    try:
        from app.database.session import create_all_tables

        # Run Alembic migrations for PostgreSQL before creating tables.
        # For SQLite (development), skip Alembic and rely on create_all_tables().
        if settings.database_url.startswith(("postgresql", "postgres")):
            try:
                loop = get_event_loop()
                await loop.run_in_executor(
                    None,
                    partial(
                        subprocess.run,
                        ["alembic", "upgrade", "head"],
                        cwd="apps/api",
                        check=True,
                    ),
                )
                logger.info("Alembic migrations applied successfully")
            except Exception as alembic_exc:
                logger.error(
                    "Alembic migration failed — continuing startup",
                    extra={"error": str(alembic_exc)},
                )

        await create_all_tables()
        logger.info("Database tables ready", extra={"workflow_version": settings.workflow_version})
    except Exception as exc:
        logger.error("Database initialisation failed", extra={"error": str(exc)})
        # Do not raise — app can still serve requests without DB in degraded mode

    # Seed database after table creation
    try:
        from app.database.seed import seed_database
        await seed_database()
        logger.info("Database seed completed")
    except ImportError:
        # Seed module not yet implemented — safe to skip
        pass
    except Exception as seed_exc:
        logger.error("Database seed failed", extra={"error": str(seed_exc)})

    yield
    # Shutdown (no-op for now — connection pool closed automatically)


# ---------------------------------------------------------------------------
# Application
# ---------------------------------------------------------------------------

app = FastAPI(
    title=settings.api_title,
    version=settings.api_version,
    description="Backend API for Sustainable Flight Dispatch",
    lifespan=lifespan,
)

# Correlation ID + OpenTelemetry middleware (Module 07)
attach_logging_filter()
init_tracing(settings)
app.add_middleware(CorrelationIDMiddleware)
app.add_middleware(RequestTracingMiddleware)
app.add_middleware(RequestMetricsMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(missions.router)
app.include_router(auth.router)
app.include_router(admin.router)
from app.api.routers.observability import router as observability_router
app.include_router(observability_router)


# ---------------------------------------------------------------------------
# Exception Handlers (Module 06.5)
# Provide structured JSON error responses across all endpoints.
# ---------------------------------------------------------------------------

_MISSION_ID_RE = re.compile(r"/missions/([^/]+)")


def _extract_mission_id(path: str) -> str | None:
    """Best-effort extraction of mission_id from a request path."""
    match = _MISSION_ID_RE.search(path)
    return match.group(1) if match else None


# Map HTTPException status codes to error category strings.
_STATUS_TO_ERROR: dict[int, str] = {
    400: "VALIDATION_ERROR",
    401: "UNAUTHORIZED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    409: "INVALID_STATE",
    422: "VALIDATION_ERROR",
    500: "INTERNAL_ERROR",
    503: "SERVICE_UNAVAILABLE",
}


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """
    Catches all unhandled exceptions before they reach the ASGI framework.

    Security: internal exception details are NEVER exposed to the client.
    The full traceback is logged server-side only, keyed by a request_id so
    operators can correlate log entries with client-reported IDs.
    """
    request_id = str(uuid.uuid4())
    mission_id = _extract_mission_id(request.url.path)

    log_extra: dict = {
        "status_code": 500,
        "error": "INTERNAL_ERROR",
        "detail": "An unexpected error occurred",
        "request_path": request.url.path,
        "request_method": request.method,
        "exception_type": type(exc).__name__,
        "request_id": request_id,
    }
    if mission_id:
        log_extra["mission_id"] = mission_id

    logger.error(
        "Unhandled exception",
        extra=log_extra,
        exc_info=exc,
    )

    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            error="INTERNAL_ERROR",
            detail=(
                f"An unexpected error occurred. "
                f"Please contact support with request ID: {request_id}"
            ),
            status_code=500,
        ).model_dump(),
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    """
    Handles FastAPI HTTPException raised anywhere in Router or Service layers.

    Converts to a structured ErrorResponse JSON body while preserving the
    original HTTP status code.
    """
    status_code: int = exc.status_code
    error_category: str = _STATUS_TO_ERROR.get(status_code, "HTTP_ERROR")
    detail: str = exc.detail if isinstance(exc.detail, str) else str(exc.detail)
    mission_id = _extract_mission_id(request.url.path)

    log_extra: dict = {
        "status_code": status_code,
        "error": error_category,
        "detail": detail,
        "request_path": request.url.path,
        "request_method": request.method,
    }
    if mission_id:
        log_extra["mission_id"] = mission_id

    logger.error("HTTP exception", extra=log_extra)

    return JSONResponse(
        status_code=status_code,
        content=ErrorResponse(
            error=error_category,
            detail=detail,
            status_code=status_code,
        ).model_dump(),
    )


# Health endpoints moved to app/api/routers/observability.py

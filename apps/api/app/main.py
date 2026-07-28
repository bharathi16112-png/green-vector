import json
import logging
import logging.config
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.api.routers import missions
from app.core.config import settings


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
        await create_all_tables()
        logger.info("Database tables ready", extra={"workflow_version": settings.workflow_version})
    except Exception as exc:
        logger.error("Database initialisation failed", extra={"error": str(exc)})
        # Do not raise — app can still serve requests without DB in degraded mode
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

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(missions.router)


# ---------------------------------------------------------------------------
# Health Endpoints
# ---------------------------------------------------------------------------

class HealthResponse(BaseModel):
    status: str
    version: str
    mock_mode: bool


@app.get("/api/v1/health", response_model=HealthResponse)
async def health_check():
    return {
        "status": "ok",
        "version": settings.api_version,
        "mock_mode": settings.mock_mode,
    }


@app.get("/api/v1/system")
async def system_status():
    return {
        "system": "operational",
        "components": ["api"],
        "workflow_version": settings.workflow_version,
    }

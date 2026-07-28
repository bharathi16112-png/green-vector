import json
import logging
import logging.config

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
        for field in ("mission_id", "execution_id", "workflow_version", "agent"):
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

# ---------------------------------------------------------------------------
# Application
# ---------------------------------------------------------------------------

app = FastAPI(
    title=settings.api_title,
    version=settings.api_version,
    description="Backend API for Sustainable Flight Dispatch",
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

from fastapi import APIRouter, Response
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.session import SessionLocal
from app.core.config import settings
from app.services.metrics import get_metrics
import asyncio
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["observability"])


@router.get("/health")
async def health():
    """Health endpoint: returns overall status plus component statuses."""
    db_status = "unknown"
    llm_status = "unconfigured"

    # DB check: try a lightweight SELECT 1 using a short timeout
    try:
        async with SessionLocal() as session:
            await session.execute(text("SELECT 1"))
            db_status = "ok"
    except Exception as exc:
        logger.warning("Health check DB probe failed: %s", exc)
        db_status = "unavailable"

    # LLM check: presence of API key indicates configured; no live probe
    if settings.gemini_api_key:
        llm_status = "configured"

    return {
        "status": "ok" if db_status == "ok" else "degraded",
        "version": settings.api_version,
        "mock_mode": settings.mock_mode,
        "db": db_status,
        "llm": llm_status,
    }


@router.get("/ready")
async def ready():
    """Readiness: return 200 only if critical dependencies are available (DB)."""
    try:
        async with SessionLocal() as session:
            await session.execute(text("SELECT 1"))
        return JSONResponse({"status": "ready"})
    except Exception as exc:
        logger.warning("Readiness probe failed: %s", exc)
        return JSONResponse({"status": "not ready"}, status_code=503)


@router.get("/metrics")
async def metrics():
    payload, content_type = get_metrics()
    return Response(content=payload, media_type=content_type)

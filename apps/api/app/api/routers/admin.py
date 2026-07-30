"""
Admin Router — Module 07

All endpoints in this router require the ADMINISTRATOR role.
"""
import logging

from fastapi import APIRouter, Depends

from app.api.dependencies.auth import require_administrator

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1/admin",
    tags=["admin"],
    dependencies=[Depends(require_administrator)],
)


@router.get("/status")
async def admin_status():
    """Admin health/status placeholder endpoint."""
    return {"status": "ok", "role_required": "ADMINISTRATOR"}

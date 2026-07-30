"""
Auth Dependencies — Module 07

FastAPI dependency functions for JWT authentication and role-based access control.
All role-checking logic lives exclusively here — never in service or repository layers.
"""
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer

from app.database.models import UserRecord
from app.database.session import get_db
from app.repositories.user_repository import UserRepository
from app.services.auth.auth_service import auth_service
from sqlalchemy.ext.asyncio import AsyncSession
from types import SimpleNamespace
from app.core.config import settings

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login", auto_error=False)


async def get_current_user(
    token: str | None = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> UserRecord:
    # In mock/development mode, allow anonymous access for tests and local dev.
    if not token:
        if settings.mock_mode:
            return SimpleNamespace(username="mock", role="DISPATCHER", is_active=True)
        raise HTTPException(status_code=401, detail="UNAUTHORIZED")
    payload = auth_service.decode_token(token)  # raises 401 on invalid
    username: str | None = payload.get("sub")
    if not username:
        raise HTTPException(status_code=401, detail="UNAUTHORIZED")
    role: str | None = payload.get("role")
    if role not in {"DISPATCHER", "SUPERVISOR", "ADMINISTRATOR"}:
        raise HTTPException(status_code=403, detail="FORBIDDEN")
    repo = UserRepository(db)
    user = await repo.get_by_username(username)
    if user is None or not user.is_active:
        raise HTTPException(status_code=401, detail="UNAUTHORIZED")
    return user


async def require_authenticated(
    user: UserRecord = Depends(get_current_user),
) -> UserRecord:
    return user


async def require_dispatcher(
    user: UserRecord = Depends(get_current_user),
) -> UserRecord:
    """Allow DISPATCHER, SUPERVISOR, and ADMINISTRATOR to submit decisions."""
    if user.role not in {"DISPATCHER", "SUPERVISOR", "ADMINISTRATOR"}:
        raise HTTPException(status_code=403, detail="FORBIDDEN")
    return user


async def require_administrator(
    user: UserRecord = Depends(get_current_user),
) -> UserRecord:
    if user.role != "ADMINISTRATOR":
        raise HTTPException(status_code=403, detail="FORBIDDEN")
    return user

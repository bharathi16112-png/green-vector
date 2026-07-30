"""
Auth Router — Module 07

POST /api/v1/auth/login   — Issues a JWT for valid credentials
GET  /api/v1/auth/me      — Returns the current user profile
"""
import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.auth import get_current_user
from app.database.models import UserRecord
from app.database.session import get_db
from app.repositories.user_repository import UserRepository
from app.schemas.auth import LoginRequest, TokenResponse, UserProfile
from app.services.auth.auth_service import auth_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
async def login(request: LoginRequest, db: AsyncSession = Depends(get_db)):
    repo = UserRepository(db)
    user = await repo.get_by_username(request.username)
    if user is None or not auth_service.verify_password(request.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="UNAUTHORIZED")
    token = auth_service.create_access_token(sub=user.username, role=user.role)
    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserProfile)
async def get_me(current_user: UserRecord = Depends(get_current_user)):
    return UserProfile(sub=current_user.username, role=current_user.role, username=current_user.username)

"""
Auth Service — Module 07

Handles JWT creation/verification and password hashing/verification.
"""
import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import HTTPException
from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings

logger = logging.getLogger(__name__)

# bcrypt context
_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class AuthService:
    def verify_password(self, plain: str, hashed: str) -> bool:
        return _pwd_context.verify(plain, hashed)

    def hash_password(self, plain: str) -> str:
        return _pwd_context.hash(plain)

    def create_access_token(self, sub: str, role: str) -> str:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expiry_minutes)
        payload = {
            "sub": sub,
            "role": role,
            "exp": int(expire.timestamp()),
        }
        return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)

    def decode_token(self, token: str) -> dict:
        try:
            payload = jwt.decode(
                token,
                settings.jwt_secret_key,
                algorithms=[settings.jwt_algorithm],
            )
            return payload
        except JWTError as exc:
            logger.warning("JWT decode failed", extra={"error": str(exc)})
            raise HTTPException(status_code=401, detail="UNAUTHORIZED") from exc


auth_service = AuthService()

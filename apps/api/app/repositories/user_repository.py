"""
UserRepository — Module 07

Owns all SQLAlchemy interactions for UserRecord.
"""
import logging
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import UserRecord

logger = logging.getLogger(__name__)


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_username(self, username: str) -> Optional[UserRecord]:
        stmt = select(UserRecord).where(UserRecord.username == username)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def create_user(self, username: str, hashed_password: str, role: str) -> UserRecord:
        record = UserRecord(
            username=username,
            hashed_password=hashed_password,
            role=role,
        )
        self._session.add(record)
        await self._session.flush()
        logger.info("UserRepository: user created", extra={"username": username, "role": role})
        return record

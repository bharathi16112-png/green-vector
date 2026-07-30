"""
Database Session — Module 06

Provides the SQLAlchemy async engine, session factory, and Base for ORM models.

Design decisions:
- Uses SQLAlchemy 2.x async API throughout (AsyncSession / AsyncEngine).
- DATABASE_URL comes from settings.database_url — defaults to SQLite for local
  development, Supabase Postgres in production (already in .env.example).
- SQLite async requires the aiosqlite driver. Postgres requires asyncpg.
  Both are optional — add to pyproject.toml when deploying against Supabase.
- `get_db()` is a FastAPI dependency generator. Routers receive it via
  Depends(get_db) — this is the ONLY way sessions reach service/repo layers,
  keeping session lifetime bound to the HTTP request.
- `Base` is the shared declarative base for all ORM models in this app.
  Importing it here (instead of from each model file) avoids circular imports.
- `create_all_tables()` is called from main.py lifespan to auto-create tables
  in development. Production uses Alembic migrations (already in pyproject.toml).
"""

import logging
from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Async engine
# ---------------------------------------------------------------------------
# SQLite requires the +aiosqlite driver scheme.
# Postgres requires +asyncpg: postgresql+asyncpg://user:pass@host/db
# We normalise the URL here so callers use a plain DATABASE_URL in .env.

def _async_url(url: str) -> str:
    """Converts a sync database URL to its async driver equivalent."""
    if url.startswith("sqlite:///") and "+aiosqlite" not in url:
        return url.replace("sqlite:///", "sqlite+aiosqlite:///", 1)
    if url.startswith("postgresql://") and "+asyncpg" not in url:
        return url.replace("postgresql://", "postgresql+asyncpg://", 1)
    if url.startswith("postgres://") and "+asyncpg" not in url:
        return url.replace("postgres://", "postgresql+asyncpg://", 1)
    return url


_engine_url = _async_url(settings.database_url)

# Build engine kwargs — pool settings only apply to PostgreSQL.
# SQLite uses NullPool (single-writer, no connection sharing).
_engine_kwargs: dict = {
    "echo": False,
    "pool_pre_ping": True,
}

if "sqlite" in _engine_url:
    _engine_kwargs["connect_args"] = {"check_same_thread": False}
else:
    # PostgreSQL — use configurable pool settings from Settings (Module 07)
    _engine_kwargs["pool_size"] = settings.db_pool_size
    _engine_kwargs["max_overflow"] = settings.db_max_overflow
    _engine_kwargs["pool_timeout"] = settings.db_pool_timeout
    _engine_kwargs["pool_recycle"] = 1800  # Recycle stale connections every 30 min

engine = create_async_engine(_engine_url, **_engine_kwargs)

# ---------------------------------------------------------------------------
# Session factory
# ---------------------------------------------------------------------------

SessionLocal: async_sessionmaker[AsyncSession] = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,  # Pydantic models outlive the session without lazy-load errors
    autoflush=False,
    autocommit=False,
)


# ---------------------------------------------------------------------------
# Declarative base — shared by all ORM models
# ---------------------------------------------------------------------------

class Base(DeclarativeBase):
    pass


# ---------------------------------------------------------------------------
# FastAPI dependency — yields a session per HTTP request
# ---------------------------------------------------------------------------

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency that provides a database session for the duration of
    one HTTP request. Always commits on success, rolls back on exception.

    Usage in a router:
        @router.get("/")
        async def handler(db: AsyncSession = Depends(get_db)):
            ...
    """
    async with SessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


# ---------------------------------------------------------------------------
# Table initialisation (development only — use Alembic in production)
# ---------------------------------------------------------------------------

async def create_all_tables() -> None:
    """
    Creates all tables defined on Base metadata if they do not exist.
    Called from app lifespan on startup.

    In production, tables are managed by Alembic. This function is safe to
    call in both environments — SQLAlchemy's CREATE TABLE IF NOT EXISTS
    semantics prevent destructive operations on existing data.
    """
    # Import all models so their metadata is registered on Base before create_all
    import app.database.models  # noqa: F401

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables initialised", extra={"url": _engine_url})

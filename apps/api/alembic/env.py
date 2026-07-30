"""
Alembic env.py — Module 07

Wired to Base.metadata so `alembic revision --autogenerate` captures
all ORM model changes automatically.

Usage:
    cd apps/api
    alembic revision --autogenerate -m "description"
    alembic upgrade head
"""

import asyncio
import os
from logging.config import fileConfig

from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from alembic import context

# ---------------------------------------------------------------------------
# Load Alembic ini config
# ---------------------------------------------------------------------------
config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# ---------------------------------------------------------------------------
# Import all models so their metadata is registered on Base
# ---------------------------------------------------------------------------
from app.database.session import Base  # noqa: E402
import app.database.models  # noqa: E402, F401 — registers all ORM models

target_metadata = Base.metadata

# ---------------------------------------------------------------------------
# Database URL: prefer environment variable, fall back to alembic.ini
# ---------------------------------------------------------------------------

def get_url() -> str:
    url = os.environ.get("DATABASE_URL", "")
    if not url:
        raise RuntimeError("DATABASE_URL environment variable is not set")
    # Normalise to sync URL for Alembic (uses synchronous engine for migrations)
    url = url.replace("postgresql+asyncpg://", "postgresql://")
    url = url.replace("postgres+asyncpg://", "postgresql://")
    url = url.replace("sqlite+aiosqlite:///", "sqlite:///")
    return url


# ---------------------------------------------------------------------------
# Offline migrations (generate SQL script without live DB)
# ---------------------------------------------------------------------------

def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = get_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


# ---------------------------------------------------------------------------
# Online migrations (connect to DB and apply)
# ---------------------------------------------------------------------------

def do_run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """Run migrations against a live database using asyncpg."""
    url = get_url()

    # For SQLite we use a sync engine; for PostgreSQL we use async
    if url.startswith("sqlite"):
        from sqlalchemy import create_engine
        sync_engine = create_engine(url)
        with sync_engine.connect() as conn:
            do_run_migrations(conn)
        sync_engine.dispose()
        return

    configuration = config.get_section(config.config_ini_section, {})
    configuration["sqlalchemy.url"] = url

    connectable = async_engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


def run_migrations_online() -> None:
    """Entry point for online migrations."""
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

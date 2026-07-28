"""
Database package — Module 06.

Exports:
    engine       — SQLAlchemy async engine (shared across app lifetime)
    SessionLocal — async session factory
    Base         — declarative base for all ORM models
    get_db       — FastAPI dependency that yields a session per request
"""

from .session import Base, SessionLocal, engine, get_db

__all__ = ["Base", "SessionLocal", "engine", "get_db"]

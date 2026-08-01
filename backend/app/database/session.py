"""SQLAlchemy engine and session management.

The engine is created lazily so the application can start (and unit tests
can run) even when PostgreSQL/SQLAlchemy is unavailable — the DB layer is
only exercised when a route that needs persistence is called.
"""
from __future__ import annotations

from typing import Optional

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings

_engine = None
_session_local: Optional[sessionmaker] = None


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


def get_engine():
    """Create (once) and return the SQLAlchemy engine."""
    global _engine
    if _engine is None:
        settings = get_settings()
        _engine = create_engine(
            settings.database_url,
            pool_pre_ping=True,
            echo=settings.debug,
        )
    return _engine


def get_session_factory():
    """Create (once) and return a session factory bound to the engine."""
    global _session_local
    if _session_local is None:
        _session_local = sessionmaker(
            bind=get_engine(), autocommit=False, autoflush=False
        )
    return _session_local


def get_db():
    """FastAPI dependency that yields a database session."""
    db: Session = get_session_factory()()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create all tables (idempotent)."""
    from app.database import models  # noqa: F401 — register models

    Base.metadata.create_all(bind=get_engine())


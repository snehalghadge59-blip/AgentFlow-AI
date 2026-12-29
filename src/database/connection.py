"""Database connection and session management for PostgreSQL and SQLite."""

import logging
import os
from collections.abc import AsyncGenerator
from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from .models import Base

logger = logging.getLogger(__name__)

# Default database URL (use /tmp on Vercel since /var/task is read-only)
_DEFAULT_SQLITE = (
    "sqlite+aiosqlite:////tmp/agentflow.db"
    if os.environ.get("VERCEL")
    else "sqlite+aiosqlite:///./agentflow.db"
)
DATABASE_URL = os.environ.get("DATABASE_URL", _DEFAULT_SQLITE)

# If pointing to docker host 'db' when running outside docker, use SQLite
if "@db:" in DATABASE_URL or "localhost:5432" in DATABASE_URL:
    if os.environ.get("USE_POSTGRES", "false").lower() != "true":
        DATABASE_URL = _DEFAULT_SQLITE

# Convert URL for asyncpg if PostgreSQL
if DATABASE_URL.startswith("postgresql://"):
    ASYNC_DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://", 1)
    SYNC_DATABASE_URL = DATABASE_URL
elif DATABASE_URL.startswith("sqlite+aiosqlite://"):
    ASYNC_DATABASE_URL = DATABASE_URL
    SYNC_DATABASE_URL = DATABASE_URL.replace("sqlite+aiosqlite://", "sqlite://", 1)
elif DATABASE_URL.startswith("sqlite://"):
    ASYNC_DATABASE_URL = DATABASE_URL.replace("sqlite://", "sqlite+aiosqlite://", 1)
    SYNC_DATABASE_URL = DATABASE_URL
else:
    ASYNC_DATABASE_URL = DATABASE_URL
    SYNC_DATABASE_URL = DATABASE_URL

engine_args = {"echo": False}
if "sqlite" in ASYNC_DATABASE_URL:
    engine_args["connect_args"] = {"check_same_thread": False}
else:
    engine_args["pool_pre_ping"] = True

engine = create_async_engine(ASYNC_DATABASE_URL, **engine_args)

async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

sync_engine_args = {"echo": False}
if "sqlite" in SYNC_DATABASE_URL:
    sync_engine_args["connect_args"] = {"check_same_thread": False}
else:
    sync_engine_args["pool_pre_ping"] = True

sync_engine = create_engine(SYNC_DATABASE_URL, **sync_engine_args)

sync_session_maker = sessionmaker(
    sync_engine,
    class_=Session,
    expire_on_commit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency providing an async database session."""
    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


@contextmanager
def get_sync_db():
    """Context manager for sync database sessions (for Celery workers)."""
    session = sync_session_maker()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


async def init_db() -> None:
    """Initialize database tables."""
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    except Exception as e:
        logger.warning(f"Database init warning: {e}")


async def close_db() -> None:
    """Close database connections."""
    try:
        await engine.dispose()
    except Exception:
        pass

"""SQLAlchemy models for AgentFlow AI multi-agent platform."""

import enum
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import Float, Integer, String, Text, TypeDecorator, func, text, JSON
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class TaskStatus(str, enum.Enum):
    """Possible lifecycle states for a task."""
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    SUPERVISING = "SUPERVISING"
    RESEARCHING = "RESEARCHING"
    ANALYZING = "ANALYZING"
    RAG_RETRIEVING = "RAG_RETRIEVING"
    FACT_CHECKING = "FACT_CHECKING"
    REVIEWING = "REVIEWING"
    AWAITING_APPROVAL = "AWAITING_APPROVAL"
    RESUMED = "RESUMED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class GUID(TypeDecorator):
    """Platform-independent GUID/UUID type supporting PostgreSQL, SQLite, and MySQL."""
    impl = String(36)
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return value
        elif isinstance(value, uuid.UUID):
            return str(value)
        return str(value)

    def process_result_value(self, value, dialect):
        if value is None:
            return value
        return uuid.UUID(str(value))


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models."""
    pass


class Task(Base):
    """
    Task entity representing an end-to-end multi-agent workflow session.
    """
    __tablename__ = "tasks"

    id: Mapped[uuid.UUID] = mapped_column(
        GUID(),
        primary_key=True,
        default=uuid.uuid4,
    )
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=TaskStatus.PENDING.value,
    )
    task_type: Mapped[str] = mapped_column(String(50), nullable=True, default="summary")
    risk_level: Mapped[str] = mapped_column(String(50), nullable=True, default="low")
    
    result: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    agent_logs: Mapped[Optional[List[Dict[str, Any]]]] = mapped_column(
        JSON, nullable=True, default=list
    )
    
    # Telemetry and Cost Tracking
    total_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    estimated_cost: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    execution_time_ms: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    
    citations: Mapped[Optional[List[Dict[str, Any]]]] = mapped_column(
        JSON, nullable=True, default=list
    )
    
    created_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    def __repr__(self) -> str:
        return f"<Task(id={self.id}, status={self.status}, tokens={self.total_tokens}, cost=${self.estimated_cost:.4f})>"

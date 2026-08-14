"""CRUD operations for Task model with telemetry and metrics."""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import Task, TaskStatus


async def create_task(
    db: AsyncSession,
    prompt: str,
    task_type: str = "summary",
    risk_level: str = "low",
) -> Task:
    """Create a new Task with PENDING status."""
    task = Task(
        prompt=prompt,
        status=TaskStatus.PENDING.value,
        task_type=task_type,
        risk_level=risk_level,
        agent_logs=[],
        citations=[],
    )
    db.add(task)
    await db.flush()
    await db.refresh(task)
    return task


async def get_task(db: AsyncSession, task_id: uuid.UUID) -> Task | None:
    """Retrieve a task by UUID."""
    result = await db.execute(select(Task).where(Task.id == task_id))
    return result.scalar_one_or_none()


async def list_tasks(db: AsyncSession, limit: int = 20, offset: int = 0) -> List[Task]:
    """List recent tasks ordered by creation date descending."""
    result = await db.execute(
        select(Task).order_by(desc(Task.created_at)).limit(limit).offset(offset)
    )
    return list(result.scalars().all())


async def update_task_status(
    db: AsyncSession,
    task_id: uuid.UUID,
    status: TaskStatus,
) -> Task | None:
    """Update status of a task."""
    task = await get_task(db, task_id)
    if task is None:
        return None

    task.status = status.value
    task.updated_at = datetime.now(timezone.utc)
    await db.flush()
    await db.refresh(task)
    return task


async def update_task_result(
    db: AsyncSession,
    task_id: uuid.UUID,
    result: str,
    status: TaskStatus = TaskStatus.COMPLETED,
    total_tokens: int = 0,
    estimated_cost: float = 0.0,
    execution_time_ms: float = 0.0,
    confidence_score: float = 1.0,
    citations: Optional[List[Dict[str, Any]]] = None,
) -> Task | None:
    """Update task final result with full telemetry metrics."""
    task = await get_task(db, task_id)
    if task is None:
        return None

    task.result = result
    task.status = status.value
    if total_tokens > 0:
        task.total_tokens = total_tokens
    if estimated_cost > 0.0:
        task.estimated_cost = round(estimated_cost, 6)
    if execution_time_ms > 0.0:
        task.execution_time_ms = round(execution_time_ms, 2)
    if confidence_score > 0.0:
        task.confidence_score = confidence_score
    if citations:
        task.citations = citations

    task.updated_at = datetime.now(timezone.utc)
    await db.flush()
    await db.refresh(task)
    return task


async def append_agent_log(
    db: AsyncSession,
    task_id: uuid.UUID,
    agent: str,
    action: str,
    metadata: Optional[Dict[str, Any]] = None,
) -> Task | None:
    """Append a structured audit log entry."""
    task = await get_task(db, task_id)
    if task is None:
        return None

    log_entry: Dict[str, Any] = {
        "agent": agent,
        "action": action,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    if metadata:
        log_entry["metadata"] = metadata

    if task.agent_logs is None:
        task.agent_logs = []

    task.agent_logs = [*task.agent_logs, log_entry]
    task.updated_at = datetime.now(timezone.utc)

    await db.flush()
    await db.refresh(task)
    return task


async def get_system_metrics(db: AsyncSession) -> Dict[str, Any]:
    """Compute aggregate system metrics across all tasks."""
    total_res = await db.execute(select(func.count(Task.id)))
    total_tasks = total_res.scalar() or 0

    completed_res = await db.execute(
        select(func.count(Task.id)).where(Task.status == TaskStatus.COMPLETED.value)
    )
    completed_tasks = completed_res.scalar() or 0

    failed_res = await db.execute(
        select(func.count(Task.id)).where(Task.status == TaskStatus.FAILED.value)
    )
    failed_tasks = failed_res.scalar() or 0

    tokens_res = await db.execute(select(func.sum(Task.total_tokens)))
    total_tokens = tokens_res.scalar() or 0

    cost_res = await db.execute(select(func.sum(Task.estimated_cost)))
    total_cost = float(cost_res.scalar() or 0.0)

    latency_res = await db.execute(
        select(func.avg(Task.execution_time_ms)).where(Task.status == TaskStatus.COMPLETED.value)
    )
    avg_latency = float(latency_res.scalar() or 0.0)

    return {
        "total_tasks": total_tasks,
        "completed_tasks": completed_tasks,
        "failed_tasks": failed_tasks,
        "total_tokens": int(total_tokens),
        "total_cost_usd": round(total_cost, 4),
        "avg_latency_ms": round(avg_latency, 2),
    }

"""Tests for database CRUD operations and entity models."""

import uuid
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.crud import (
    create_task,
    get_task,
    list_tasks,
    update_task_status,
    update_task_result,
    append_agent_log,
    get_system_metrics,
)
from src.database.models import TaskStatus


class TestDatabaseCRUD:
    """Test async CRUD operations with SQLite/Postgres."""

    @pytest.mark.asyncio
    async def test_create_and_get_task(self, db_session: AsyncSession, sample_prompt: str):
        task = await create_task(db_session, sample_prompt, task_type="comparison", risk_level="low")

        assert task is not None
        assert task.id is not None
        assert task.prompt == sample_prompt
        assert task.status == TaskStatus.PENDING.value

        retrieved = await get_task(db_session, task.id)
        assert retrieved is not None
        assert retrieved.id == task.id
        assert retrieved.prompt == sample_prompt

    @pytest.mark.asyncio
    async def test_update_task_status_and_result(self, db_session: AsyncSession, sample_prompt: str):
        task = await create_task(db_session, sample_prompt)

        # Update status to RUNNING
        updated_status = await update_task_status(db_session, task.id, TaskStatus.RUNNING)
        assert updated_status.status == TaskStatus.RUNNING.value

        # Update result with telemetry
        final_text = "# Decision Report\nAWS offers extensive GPU availability."
        updated_result = await update_task_result(
            db_session,
            task.id,
            result=final_text,
            status=TaskStatus.COMPLETED,
            total_tokens=1500,
            estimated_cost=0.0025,
            execution_time_ms=1200.0,
            confidence_score=0.96,
        )

        assert updated_result.status == TaskStatus.COMPLETED.value
        assert updated_result.total_tokens == 1500
        assert updated_result.estimated_cost == 0.0025
        assert updated_result.confidence_score == 0.96

    @pytest.mark.asyncio
    async def test_append_agent_log(self, db_session: AsyncSession, sample_prompt: str):
        task = await create_task(db_session, sample_prompt)

        await append_agent_log(db_session, task.id, "SupervisorAgent", "Decomposed query into 3 subtasks")
        await append_agent_log(db_session, task.id, "ResearchAgent", "Gathered GPU pricing")

        updated = await get_task(db_session, task.id)
        assert len(updated.agent_logs) == 2
        assert updated.agent_logs[0]["agent"] == "SupervisorAgent"
        assert updated.agent_logs[1]["agent"] == "ResearchAgent"

    @pytest.mark.asyncio
    async def test_list_tasks_and_metrics(self, db_session: AsyncSession):
        t1 = await create_task(db_session, "Query 1")
        t2 = await create_task(db_session, "Query 2")
        await update_task_result(db_session, t1.id, "Result 1", TaskStatus.COMPLETED, total_tokens=500, estimated_cost=0.001)

        tasks = await list_tasks(db_session, limit=10)
        assert len(tasks) >= 2

        metrics = await get_system_metrics(db_session)
        assert metrics["total_tasks"] >= 2
        assert metrics["completed_tasks"] >= 1
        assert metrics["total_tokens"] >= 500

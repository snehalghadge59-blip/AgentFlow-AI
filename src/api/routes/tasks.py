"""Task management API endpoints with async/background execution support."""

import asyncio
from typing import List
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.schemas import (
    TaskApprove,
    TaskApproveResponse,
    TaskCreate,
    TaskCreateResponse,
    TaskResponse,
)
from src.database.connection import get_db
from src.database.crud import (
    append_agent_log,
    create_task,
    get_task,
    list_tasks,
    update_task_result,
    update_task_status,
)
from src.database.models import TaskStatus
from src.agents.workflow import run_workflow, get_interrupt_info

router = APIRouter(prefix="/api/v1/tasks", tags=["tasks"])


def _run_workflow_background(task_id: str, prompt: str):
    """Fallback local background task runner if Celery broker is unavailable."""
    from src.worker.celery_app import execute_workflow
    try:
        execute_workflow.delay(task_id, prompt)
    except Exception:
        # Fallback to direct synchronous execution in background thread
        execute_workflow(None, task_id, prompt)


def _resume_workflow_background(task_id: str, approved: bool, feedback: str):
    """Fallback local resume runner if Celery broker is unavailable."""
    from src.worker.celery_app import resume_workflow
    try:
        resume_workflow.delay(task_id, approved, feedback)
    except Exception:
        resume_workflow(None, task_id, approved, feedback)


@router.post(
    "",
    response_model=TaskCreateResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Start a new multi-agent research/decision task",
)
async def start_task(
    request: TaskCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
) -> TaskCreateResponse:
    """Create a new multi-agent collaborative task and initiate execution."""
    task = await create_task(
        db,
        prompt=request.prompt,
        task_type=request.task_type or "summary",
        risk_level=request.risk_level or "low",
    )

    # Dispatch to Celery / local background worker
    background_tasks.add_task(_run_workflow_background, str(task.id), request.prompt)

    return TaskCreateResponse(
        task_id=task.id,
        status=task.status,
        message="Task queued and multi-agent workflow started.",
    )


@router.get(
    "",
    response_model=List[TaskResponse],
    summary="List recent tasks",
)
async def get_recent_tasks(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> List[TaskResponse]:
    """Retrieve list of recent tasks with full state."""
    tasks = await list_tasks(db, limit=limit, offset=offset)
    return [TaskResponse.model_validate(t) for t in tasks]


@router.get(
    "/{task_id}",
    response_model=TaskResponse,
    summary="Get task status and details",
)
async def get_task_status(
    task_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> TaskResponse:
    """Retrieve task details, agent execution logs, and final intelligence report."""
    task = await get_task(db, task_id)
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with ID {task_id} not found",
        )
    return TaskResponse.model_validate(task)


@router.post(
    "/{task_id}/approve",
    response_model=TaskApproveResponse,
    summary="Approve or reject a paused task (Human-in-the-loop)",
)
async def approve_task(
    task_id: UUID,
    request: TaskApprove,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
) -> TaskApproveResponse:
    """Submit human approval or rejection to resume workflow execution."""
    task = await get_task(db, task_id)
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with ID {task_id} not found",
        )

    if task.status != TaskStatus.AWAITING_APPROVAL.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Task is not awaiting approval (current status: {task.status})",
        )

    if request.approved:
        new_status = TaskStatus.RESUMED
        background_tasks.add_task(
            _resume_workflow_background, str(task_id), True, request.feedback or ""
        )
        msg = "Task approved. Resuming workflow execution."
    else:
        new_status = TaskStatus.FAILED
        background_tasks.add_task(
            _resume_workflow_background, str(task_id), False, request.feedback or "Rejected by human."
        )
        msg = "Task rejected by human reviewer."

    await update_task_status(db, task_id, new_status)

    return TaskApproveResponse(
        task_id=task_id,
        status=new_status.value,
        message=msg,
    )

"""Celery worker for multi-agent background workflow processing."""

import os
import time
import uuid
from typing import Any, Dict

from celery import Celery

from src.agents.workflow import run_workflow, get_interrupt_info
from src.agents.state import WorkflowStatus
from src.shared.logger import log_agent_action
from src.database.connection import get_sync_db
from src.database.models import Task, TaskStatus


# Create Celery app
celery_app = Celery(
    "agent_worker",
    broker=os.environ.get("CELERY_BROKER_URL", "redis://localhost:6379/0"),
    backend=os.environ.get("CELERY_RESULT_BACKEND", "redis://localhost:6379/0"),
)

# Configure Celery
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
)


def _update_task_db(
    task_id: str,
    status: TaskStatus,
    result: str | None = None,
    total_tokens: int = 0,
    estimated_cost: float = 0.0,
    execution_time_ms: float = 0.0,
    confidence_score: float = 1.0,
    citations: list | None = None,
):
    """Update task in database (sync session for worker)."""
    with get_sync_db() as session:
        task = session.query(Task).filter(Task.id == uuid.UUID(task_id)).first()
        if task:
            task.status = status.value
            if result is not None:
                task.result = result
            if total_tokens > 0:
                task.total_tokens = total_tokens
            if estimated_cost > 0.0:
                task.estimated_cost = round(estimated_cost, 6)
            if execution_time_ms > 0.0:
                task.execution_time_ms = round(execution_time_ms, 2)
            if confidence_score > 0.0:
                task.confidence_score = confidence_score
            if citations is not None:
                task.citations = citations


def _append_log(task_id: str, agent: str, action: str):
    """Append audit log entry to task."""
    from datetime import datetime, timezone

    with get_sync_db() as session:
        task = session.query(Task).filter(Task.id == uuid.UUID(task_id)).first()
        if task:
            if task.agent_logs is None:
                task.agent_logs = []

            log_entry = {
                "agent": agent,
                "action": action,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            task.agent_logs = [*task.agent_logs, log_entry]


@celery_app.task(bind=True, max_retries=2)
def execute_workflow(self, task_id: str, prompt: str) -> Dict[str, Any]:
    """
    Execute the multi-agent workflow for a task.
    """
    start_time = time.time()
    try:
        _update_task_db(task_id, TaskStatus.RUNNING)
        log_agent_action(task_id, "SupervisorAgent", f"Initiating workflow for task '{prompt[:60]}...'")
        _append_log(task_id, "SupervisorAgent", "Workflow started")

        # Run dynamic LangGraph workflow
        result = run_workflow(task_id, prompt)
        elapsed_ms = (time.time() - start_time) * 1000

        # Check for interrupt (approval required)
        interrupt_info = get_interrupt_info(result)
        if interrupt_info:
            _update_task_db(
                task_id,
                TaskStatus.AWAITING_APPROVAL,
                total_tokens=result.get("total_tokens", 0),
                estimated_cost=result.get("estimated_cost", 0.0),
                execution_time_ms=elapsed_ms,
            )
            log_agent_action(task_id, "SupervisorAgent", "Workflow paused for human approval", "awaiting_approval")
            _append_log(task_id, "SupervisorAgent", "Awaiting human approval")
            return {
                "status": "AWAITING_APPROVAL",
                "task_id": task_id,
                "interrupt": interrupt_info,
            }

        # Completed
        final_status = result.get("status", WorkflowStatus.COMPLETED)
        final_result = result.get("result", "")
        tokens = result.get("total_tokens", 0)
        cost = result.get("estimated_cost", 0.0)
        confidence = result.get("confidence_score", 1.0)
        citations = result.get("citations", [])

        if final_status == WorkflowStatus.COMPLETED:
            _update_task_db(
                task_id,
                TaskStatus.COMPLETED,
                final_result,
                total_tokens=tokens,
                estimated_cost=cost,
                execution_time_ms=elapsed_ms,
                confidence_score=confidence,
                citations=citations,
            )
            log_agent_action(task_id, "SupervisorAgent", "Workflow completed successfully", "completed")
            _append_log(task_id, "SupervisorAgent", "Workflow completed")
        else:
            _update_task_db(task_id, TaskStatus.FAILED, result.get("error", ""))
            log_agent_action(task_id, "SupervisorAgent", f"Workflow failed: {result.get('error', '')}", "failed")

        return {
            "status": final_status,
            "task_id": task_id,
            "result": final_result,
            "total_tokens": tokens,
            "estimated_cost": cost,
            "execution_time_ms": elapsed_ms,
        }

    except Exception as e:
        elapsed_ms = (time.time() - start_time) * 1000
        error_msg = str(e)
        _update_task_db(task_id, TaskStatus.FAILED, error_msg, execution_time_ms=elapsed_ms)
        log_agent_action(task_id, "SupervisorAgent", f"Workflow error: {error_msg}", "error")

        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=2 ** self.request.retries)

        return {
            "status": "FAILED",
            "task_id": task_id,
            "error": error_msg,
        }


@celery_app.task(bind=True, max_retries=2)
def resume_workflow(self, task_id: str, approved: bool, feedback: str = "") -> Dict[str, Any]:
    """
    Resume a paused workflow after human approval.
    """
    start_time = time.time()
    try:
        _update_task_db(task_id, TaskStatus.RESUMED)
        log_agent_action(task_id, "SupervisorAgent", f"Resuming workflow (approved={approved})")
        _append_log(task_id, "SupervisorAgent", f"Human decision: {'Approved' if approved else 'Rejected'}")

        resume_value = {"approved": approved, "feedback": feedback}
        result = run_workflow(task_id, "", resume=True, resume_value=resume_value)
        elapsed_ms = (time.time() - start_time) * 1000

        final_status = result.get("status", WorkflowStatus.COMPLETED)
        final_result = result.get("result", "")
        tokens = result.get("total_tokens", 0)
        cost = result.get("estimated_cost", 0.0)
        confidence = result.get("confidence_score", 1.0)
        citations = result.get("citations", [])

        if final_status == WorkflowStatus.COMPLETED:
            _update_task_db(
                task_id,
                TaskStatus.COMPLETED,
                final_result,
                total_tokens=tokens,
                estimated_cost=cost,
                execution_time_ms=elapsed_ms,
                confidence_score=confidence,
                citations=citations,
            )
            log_agent_action(task_id, "SupervisorAgent", "Workflow completed after resume", "completed")
            _append_log(task_id, "SupervisorAgent", "Workflow completed")
        else:
            error = result.get("error", "Approval rejected")
            _update_task_db(task_id, TaskStatus.FAILED, error, execution_time_ms=elapsed_ms)
            log_agent_action(task_id, "SupervisorAgent", f"Workflow ended: {error}", "failed")

        return {
            "status": final_status,
            "task_id": task_id,
            "result": final_result,
        }

    except Exception as e:
        error_msg = str(e)
        _update_task_db(task_id, TaskStatus.FAILED, error_msg)
        log_agent_action(task_id, "SupervisorAgent", f"Resume error: {error_msg}", "error")
        return {
            "status": "FAILED",
            "task_id": task_id,
            "error": error_msg,
        }
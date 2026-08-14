"""Human-in-the-loop governance node using native LangGraph interrupt and Command resume."""

from typing import Any, Dict, Literal
from langgraph.types import interrupt, Command
from src.agents.state import WorkflowState, WorkflowStatus
from src.shared.logger import agent_logger


def failed_node(state: WorkflowState) -> WorkflowState:
    """Terminal failure node for rejected governance or error workflows."""
    return {
        "status": WorkflowStatus.FAILED,
        "error": state.get("error", "Workflow halted by governance review."),
    }


def approval_node(state: WorkflowState) -> Command[Literal["report", "failed"]]:
    """
    Human-in-the-loop governance gate.
    Pauses execution via native LangGraph interrupt and waits for human decision.
    """
    task_id = state.get("task_id", "")
    prompt = state.get("prompt", "")
    risk_level = state.get("risk_level", "low")
    draft = state.get("draft") or state.get("analysis_data", {}).get("markdown_analysis", "")

    approval_payload = {
        "task_id": task_id,
        "action_requested": f"Approve intelligence synthesis for: '{prompt[:80]}'",
        "requesting_agent": "SupervisorAgent",
        "risk_level": risk_level,
        "reason": "Automated governance gate triggered for critical decision tasks.",
        "evidence_preview": draft[:300] if draft else "Specialist research and trade-off analysis complete.",
    }

    agent_logger.workflow_step(
        task_id=task_id,
        agent_name="HumanGovernance",
        action=f"Workflow PAUSED. Awaiting human decision (Risk: {risk_level.upper()})",
        status="awaiting_approval",
    )

    # Genuine LangGraph interrupt
    human_response = interrupt(approval_payload)

    # Resume payload parsing
    if isinstance(human_response, dict):
        approved = human_response.get("approved", False)
        feedback = human_response.get("feedback", "")
    else:
        approved = bool(human_response)
        feedback = ""

    if approved:
        agent_logger.workflow_step(
            task_id=task_id,
            agent_name="HumanGovernance",
            action=f"Task APPROVED by user. Feedback: '{feedback or 'Approved'}'",
            status="running",
        )
        return Command(
            goto="report",
            update={
                "approved": True,
                "feedback": feedback,
                "status": WorkflowStatus.RESUMED,
            }
        )
    else:
        agent_logger.workflow_step(
            task_id=task_id,
            agent_name="HumanGovernance",
            action=f"Task REJECTED by user. Reason: '{feedback or 'Rejected'}'",
            status="failed",
        )
        return Command(
            goto="failed",
            update={
                "approved": False,
                "feedback": feedback or "Rejected during human review.",
                "status": WorkflowStatus.FAILED,
                "error": feedback or "Rejected by human reviewer.",
            }
        )

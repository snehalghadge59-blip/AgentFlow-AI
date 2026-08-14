"""Multi-agent workflow definition and graph compilation using LangGraph."""

import json
from typing import Any, Dict, Optional, Literal

from langchain_core.messages import HumanMessage
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

from src.agents.state import WorkflowState, WorkflowStatus
from src.agents.supervisor import supervisor_node
from src.agents.research_agent import research_node
from src.agents.analysis_agent import analysis_node
from src.agents.rag_agent import rag_node
from src.agents.fact_check_agent import fact_check_node
from src.agents.reviewer_agent import reviewer_node
from src.agents.approval import approval_node, failed_node
from src.agents.report_agent import report_node
from src.shared.logger import agent_logger as logger


# Conditional Routing Functions
def route_from_supervisor(state: WorkflowState) -> str:
    """Determine first specialist agent from supervisor's selected agents."""
    selected = state.get("selected_agents", [])
    if "research" in selected:
        return "research"
    elif "rag" in selected:
        return "rag"
    elif "analysis" in selected:
        return "analysis"
    elif "report" in selected:
        return "report"
    return "research"


# Backward compatibility alias
route_after_supervisor = route_from_supervisor


def route_after_research(state: WorkflowState) -> str:
    selected = state.get("selected_agents", [])
    if "analysis" in selected:
        return "analysis"
    elif "rag" in selected:
        return "rag"
    elif "fact_check" in selected:
        return "fact_check"
    return "report"


def route_after_analysis(state: WorkflowState) -> str:
    selected = state.get("selected_agents", [])
    if "rag" in selected:
        return "rag"
    elif "fact_check" in selected:
        return "fact_check"
    elif "reviewer" in selected:
        return "reviewer"
    return "report"


def route_after_rag(state: WorkflowState) -> str:
    selected = state.get("selected_agents", [])
    if "fact_check" in selected:
        return "fact_check"
    elif "reviewer" in selected:
        return "reviewer"
    elif "analysis" in selected:
        return "analysis"
    return "report"


def route_after_fact_check(state: WorkflowState) -> str:
    if state.get("approved") is not None:
        return "report"
    selected = state.get("selected_agents", [])
    if "reviewer" in selected:
        return "reviewer"
    elif "approval" in selected or state.get("risk_level") in ["high", "critical"]:
        return "approval"
    return "report"


def route_after_reviewer(state: WorkflowState) -> str:
    if state.get("approved") is not None:
        return "report"
    selected = state.get("selected_agents", [])
    risk = state.get("risk_level", "low")
    if "approval" in selected or risk in ["high", "critical"]:
        return "approval"
    return "report"


def create_workflow() -> Any:
    """Construct and compile the LangGraph StateGraph with checkpointing."""
    builder = StateGraph(WorkflowState)

    # Register Nodes
    builder.add_node("supervisor", supervisor_node)
    builder.add_node("research", research_node)
    builder.add_node("analysis", analysis_node)
    builder.add_node("rag", rag_node)
    builder.add_node("fact_check", fact_check_node)
    builder.add_node("reviewer", reviewer_node)
    builder.add_node("approval", approval_node)
    builder.add_node("report", report_node)
    builder.add_node("failed", failed_node)

    # Entrypoint
    builder.add_edge(START, "supervisor")

    # Dynamic Conditional Edges
    builder.add_conditional_edges(
        "supervisor",
        route_from_supervisor,
        {
            "research": "research",
            "rag": "rag",
            "analysis": "analysis",
            "report": "report",
        }
    )

    builder.add_conditional_edges(
        "research",
        route_after_research,
        {
            "analysis": "analysis",
            "rag": "rag",
            "fact_check": "fact_check",
            "report": "report",
        }
    )

    builder.add_conditional_edges(
        "analysis",
        route_after_analysis,
        {
            "rag": "rag",
            "fact_check": "fact_check",
            "reviewer": "reviewer",
            "report": "report",
        }
    )

    builder.add_conditional_edges(
        "rag",
        route_after_rag,
        {
            "fact_check": "fact_check",
            "reviewer": "reviewer",
            "analysis": "analysis",
            "report": "report",
        }
    )

    builder.add_conditional_edges(
        "fact_check",
        route_after_fact_check,
        {
            "reviewer": "reviewer",
            "approval": "approval",
            "report": "report",
        }
    )

    builder.add_conditional_edges(
        "reviewer",
        route_after_reviewer,
        {
            "approval": "approval",
            "report": "report",
        }
    )

    # Report and failed always transition to END
    builder.add_edge("report", END)
    builder.add_edge("failed", END)

    # In-memory checkpointer for genuine interrupt/resume state
    checkpointer = MemorySaver()
    return builder.compile(checkpointer=checkpointer)


# Global singleton workflow instance
_workflow_app = None


def get_workflow():
    global _workflow_app
    if _workflow_app is None:
        _workflow_app = create_workflow()
    return _workflow_app


def run_workflow(
    task_id: str,
    prompt: str,
    task_type: str = "comparison",
    risk_level: str = "low",
    resume: bool = False,
    resume_value: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Execute or resume workflow execution."""
    graph = get_workflow()
    config = {"configurable": {"thread_id": task_id}}

    if resume:
        from langgraph.types import Command
        result = graph.invoke(Command(resume=resume_value or {"approved": True}), config=config)
    else:
        initial_state: WorkflowState = {
            "task_id": task_id,
            "prompt": prompt,
            "task_type": task_type,
            "risk_level": risk_level,
            "status": WorkflowStatus.PENDING,
            "messages": [HumanMessage(content=prompt)],
            "total_tokens": 0,
            "estimated_cost": 0.0,
            "execution_time_ms": 0.0,
            "citations": [],
            "agent_logs": [],
        }
        result = graph.invoke(initial_state, config=config)

    return result


def get_interrupt_info(result: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Extract interrupt payload if workflow paused at an approval gate."""
    if isinstance(result, dict) and "__interrupt__" in result:
        interrupts = result["__interrupt__"]
        if interrupts and len(interrupts) > 0:
            return interrupts[0].value
    return None

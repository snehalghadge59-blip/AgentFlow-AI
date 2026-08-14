"""Workflow state definitions and schemas for the AgentFlow multi-agent system."""

from typing import Annotated, Any, Dict, List, Optional, TypedDict
from pydantic import BaseModel, Field


class AgentOutput(BaseModel):
    """Structured output record from an individual agent."""
    agent_name: str
    status: str
    summary: str
    data: Dict[str, Any] = Field(default_factory=dict)
    tokens_used: int = 0
    estimated_cost: float = 0.0
    latency_ms: float = 0.0


class WorkflowStatus:
    """Standardized lifecycle status constants."""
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
    GENERATING_REPORT = "GENERATING_REPORT"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class ApprovalRequest(BaseModel):
    """Structured payload for human-in-the-loop decision gating."""
    task_id: str
    action_requested: str
    requesting_agent: str
    risk_level: str  # "low", "medium", "high", "critical"
    reason: str
    evidence_preview: str
    approved: Optional[bool] = None
    feedback: Optional[str] = None


class WorkflowState(TypedDict, total=False):
    """
    Shared LangGraph workflow state across all specialist agents.
    
    Attributes:
        task_id: UUID of the task
        prompt: Original user query/instruction
        status: Current WorkflowStatus string
        task_type: "comparison" | "tutorial" | "analysis" | "summary" | "rag_qa" | "decision_matrix"
        risk_level: "low" | "medium" | "high" | "critical"
        selected_agents: List of agents chosen by Supervisor for this task
        current_agent: Name of currently executing agent
        
        # Specialist Agent Outputs
        subtasks: List[str]
        research_results: Dict[str, Any]
        analysis_data: Dict[str, Any]
        rag_results: List[Dict[str, Any]]
        fact_check_results: Dict[str, Any]
        review_status: str  # "passed" | "rework_needed"
        review_feedback: str
        
        # Human in the Loop
        approval_request: Dict[str, Any]
        approved: bool
        feedback: str
        
        # Final Output & Grounding
        draft: str
        result: str
        citations: List[Dict[str, Any]]
        confidence_score: float
        
        # Telemetry & Cost
        total_prompt_tokens: int
        total_completion_tokens: int
        total_tokens: int
        estimated_cost: float
        execution_time_ms: float
        agent_metrics: List[Dict[str, Any]]
        
        # Error tracking
        retry_count: int
        error: str
    """
    task_id: str
    prompt: str
    status: str
    task_type: str
    risk_level: str
    selected_agents: list[str]
    current_agent: str
    
    subtasks: list[str]
    research_results: dict[str, Any]
    analysis_data: dict[str, Any]
    rag_results: list[dict[str, Any]]
    fact_check_results: dict[str, Any]
    review_status: str
    review_feedback: str
    
    approval_request: dict[str, Any]
    approved: bool
    feedback: str
    
    draft: str
    result: str
    citations: list[dict[str, Any]]
    confidence_score: float
    
    total_prompt_tokens: int
    total_completion_tokens: int
    total_tokens: int
    estimated_cost: float
    execution_time_ms: float
    agent_metrics: list[dict[str, Any]]
    
    retry_count: int
    error: str

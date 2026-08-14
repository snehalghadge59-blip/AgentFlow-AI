"""Pydantic schemas for AgentFlow AI API."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID
from pydantic import BaseModel, Field


class TaskCreate(BaseModel):
    """Payload to create and launch a new agent task."""
    prompt: str = Field(..., min_length=1, description="Research or decision task prompt")
    task_type: Optional[str] = Field("summary", description="Optional prompt task classification")
    risk_level: Optional[str] = Field("low", description="Risk level (low/medium/high)")


class TaskCreateResponse(BaseModel):
    """Response returned upon task creation."""
    task_id: UUID
    status: str
    message: str = "Task queued for execution"


class TaskApprove(BaseModel):
    """Payload to provide human-in-the-loop decision."""
    approved: bool
    feedback: Optional[str] = ""


class TaskApproveResponse(BaseModel):
    """Response returned upon human approval submission."""
    task_id: UUID
    status: str
    message: str


class TaskResponse(BaseModel):
    """Full task state and telemetry details."""
    id: UUID
    prompt: str
    status: str
    task_type: Optional[str] = "summary"
    risk_level: Optional[str] = "low"
    result: Optional[str] = None
    agent_logs: Optional[List[Dict[str, Any]]] = Field(default_factory=list)
    total_tokens: int = 0
    estimated_cost: float = 0.0
    execution_time_ms: float = 0.0
    confidence_score: float = 1.0
    citations: Optional[List[Dict[str, Any]]] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class DocumentUploadResponse(BaseModel):
    """Response for uploaded and indexed document."""
    doc_id: str
    filename: str
    chunks_indexed: int
    char_count: int
    message: str = "Document successfully ingested and indexed for RAG."


class SystemMetricsResponse(BaseModel):
    """Summary metrics for executive dashboard."""
    total_tasks: int
    completed_tasks: int
    failed_tasks: int
    total_tokens: int
    total_cost_usd: float
    avg_latency_ms: float

"""Real-time token usage and cost calculation tracker."""

import time
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


# Pricing table per 1M tokens (USD) - Configurable and updated
# Source: Official OpenAI & Groq published developer pricing
MODEL_PRICING: Dict[str, Dict[str, float]] = {
    # OpenAI Models
    "gpt-4o": {"input": 2.50 / 1_000_000, "output": 10.00 / 1_000_000},
    "gpt-4o-mini": {"input": 0.15 / 1_000_000, "output": 0.60 / 1_000_000},
    "gpt-4-turbo": {"input": 10.00 / 1_000_000, "output": 30.00 / 1_000_000},
    "gpt-3.5-turbo": {"input": 0.50 / 1_000_000, "output": 1.50 / 1_000_000},
    
    # Groq Models
    "llama-3.3-70b-versatile": {"input": 0.59 / 1_000_000, "output": 0.79 / 1_000_000},
    "llama-3.1-8b-instant": {"input": 0.05 / 1_000_000, "output": 0.08 / 1_000_000},
    "mixtral-8x7b-32768": {"input": 0.24 / 1_000_000, "output": 0.24 / 1_000_000},
    
    # Fallback default
    "default": {"input": 0.50 / 1_000_000, "output": 1.00 / 1_000_000},
}


class AgentExecutionMetric(BaseModel):
    """Execution telemetry for an individual agent run."""
    agent_name: str
    model: str
    provider: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    estimated_cost_usd: float = 0.0
    latency_ms: float = 0.0
    timestamp: float = Field(default_factory=time.time)


class WorkflowCostSummary(BaseModel):
    """Aggregated token and cost summary for a complete workflow run."""
    task_id: str
    total_prompt_tokens: int = 0
    total_completion_tokens: int = 0
    total_tokens: int = 0
    total_cost_usd: float = 0.0
    total_latency_ms: float = 0.0
    agent_breakdown: List[AgentExecutionMetric] = Field(default_factory=list)


def calculate_llm_cost(model_name: str, prompt_tokens: int, completion_tokens: int) -> float:
    """
    Calculate dollar cost based on official provider pricing table.
    
    Args:
        model_name: Model identifier (e.g., 'gpt-4o-mini', 'llama-3.3-70b-versatile')
        prompt_tokens: Number of input tokens
        completion_tokens: Number of output tokens
        
    Returns:
        Estimated cost in USD
    """
    pricing = MODEL_PRICING.get(model_name)
    if not pricing:
        # Check for partial prefix matches (e.g. 'llama-3.3-70b' in 'llama-3.3-70b-versatile')
        for known_model, rates in MODEL_PRICING.items():
            if known_model in model_name or model_name in known_model:
                pricing = rates
                break
    
    if not pricing:
        pricing = MODEL_PRICING["default"]
        
    cost = (prompt_tokens * pricing["input"]) + (completion_tokens * pricing["output"])
    return round(cost, 6)


def extract_token_usage_from_response(response: Any, model_name: str = "default") -> tuple[int, int, int]:
    """
    Extract exact token usage from LangChain LLM response metadata.
    
    Args:
        response: LangChain BaseMessage / AIMessage
        model_name: Model identifier for fallback estimation
        
    Returns:
        (prompt_tokens, completion_tokens, total_tokens)
    """
    prompt_tokens = 0
    completion_tokens = 0
    total_tokens = 0

    # 1. Check response_metadata (LangChain standard)
    if hasattr(response, "response_metadata") and isinstance(response.response_metadata, dict):
        token_usage = response.response_metadata.get("token_usage") or response.response_metadata.get("usage")
        if isinstance(token_usage, dict):
            prompt_tokens = token_usage.get("prompt_tokens") or token_usage.get("input_tokens") or 0
            completion_tokens = token_usage.get("completion_tokens") or token_usage.get("output_tokens") or 0
            total_tokens = token_usage.get("total_tokens") or (prompt_tokens + completion_tokens)

    # 2. Check usage_metadata (LangChain 0.2+)
    if total_tokens == 0 and hasattr(response, "usage_metadata") and response.usage_metadata:
        usage = response.usage_metadata
        if isinstance(usage, dict):
            prompt_tokens = usage.get("input_tokens", 0)
            completion_tokens = usage.get("output_tokens", 0)
            total_tokens = usage.get("total_tokens", prompt_tokens + completion_tokens)

    # 3. Fallback: Word count heuristic only if provider gave zero metadata
    if total_tokens == 0:
        content = getattr(response, "content", "")
        if isinstance(content, str):
            completion_tokens = max(1, len(content.split()) * 4 // 3)
            prompt_tokens = 50  # estimated baseline prompt
            total_tokens = prompt_tokens + completion_tokens

    return prompt_tokens, completion_tokens, total_tokens

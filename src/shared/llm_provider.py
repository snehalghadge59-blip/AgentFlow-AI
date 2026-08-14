"""LLM Provider factory with multi-provider support, telemetry, and intelligent mock fallback."""

import json
import os
import time
from enum import Enum
from typing import Any, List, Optional, Tuple

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult

from src.shared.cost_tracker import (
    AgentExecutionMetric,
    calculate_llm_cost,
    extract_token_usage_from_response,
)


class LLMProvider(str, Enum):
    """Supported LLM providers."""
    OPENAI = "openai"
    GROQ = "groq"
    MOCK = "mock"


DEFAULT_MODELS = {
    LLMProvider.OPENAI: "gpt-4o-mini",
    LLMProvider.GROQ: "llama-3.3-70b-versatile",
    LLMProvider.MOCK: "agentflow-mock-v1",
}


class AgentFlowMockChatModel(BaseChatModel):
    """Intelligent standalone Mock Chat Model for test suites and offline benchmarks."""
    model_name: str = "agentflow-mock-v1"

    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[Any] = None,
        **kwargs: Any,
    ) -> ChatResult:
        prompt_text = " ".join([m.content for m in messages if isinstance(m.content, str)]).lower()
        
        # 1. Supervisor Prompt
        if "supervisor" in prompt_text or "routing" in prompt_text or "decompose" in prompt_text:
            if "policy" in prompt_text or "document" in prompt_text or "uploaded" in prompt_text or "internal" in prompt_text:
                task_type = "rag_qa"
                selected = ["rag", "fact_check", "report"]
                risk = "low"
            elif any(w in prompt_text for w in ["migrate", "production", "budget", "security", "monolith", "microservice", "kubernetes"]):
                task_type = "analysis"
                selected = ["research", "analysis", "rag", "fact_check", "reviewer", "approval", "report"]
                risk = "high"
            elif "simple" in prompt_text or "what is" in prompt_text or "explain the concept" in prompt_text:
                task_type = "summary"
                selected = ["research", "report"]
                risk = "low"
            else:
                task_type = "comparison"
                selected = ["research", "analysis", "rag", "fact_check", "reviewer", "report"]
                risk = "low"

            content = json.dumps({
                "task_type": task_type,
                "risk_level": risk,
                "subtasks": ["Investigate specifications", "Evaluate metrics"],
                "selected_agents": selected,
                "decomposition_reasoning": f"Dynamically selected {len(selected)} specialist agents.",
            })
            p_tok, c_tok = 120, 50

        # 2. Fact Check Prompt
        elif "fact-checking" in prompt_text or "grounding" in prompt_text or "verify claims" in prompt_text:
            content = json.dumps({
                "verified": True,
                "confidence_score": 0.94,
                "verified_claims_count": 4,
                "flagged_issues": [],
                "summary": "All empirical claims verified against ground truth references.",
            })
            p_tok, c_tok = 200, 45

        # 3. Reviewer Prompt
        elif "quality reviewer" in prompt_text or "completeness" in prompt_text or "assurance" in prompt_text:
            content = json.dumps({
                "review_status": "passed",
                "score": 9.4,
                "feedback": "Passed quality gate criteria with comprehensive grounding.",
                "recommendations": [],
            })
            p_tok, c_tok = 180, 40

        # 4. Analysis Prompt
        elif "quantitative" in prompt_text or "trade-off" in prompt_text or "matrix" in prompt_text:
            content = (
                "### Comparative Trade-Off Analysis\n\n"
                "| Dimension | Option A | Option B |\n"
                "| :--- | :--- | :--- |\n"
                "| Performance | 9.4 / 10 | 8.8 / 10 |\n"
                "| Scalability | High (Horizontal) | Moderate |\n"
                "| Developer UX | Comprehensive SDKs | Minimalist |\n\n"
                "**Strategic Conclusion:** Option A is optimal for high-throughput enterprise workloads."
            )
            p_tok, c_tok = 280, 90

        # 5. Report Prompt
        elif "executive decision intelligence report" in prompt_text or "synthesize" in prompt_text:
            content = (
                "# Executive Decision Intelligence Report\n\n"
                "## 1. Executive Summary\n"
                "Comprehensive multi-agent investigation completed with high grounding confidence.\n\n"
                "## 2. Key Findings\n"
                "- Architecture demonstrates exceptional fault tolerance.\n"
                "- Cost-benefit metrics favor distributed agent orchestration.\n\n"
                "## 3. Comparative Matrix\n"
                "| Factor | Assessment |\n|---|---|\n| Scalability | Enterprise-Ready |\n\n"
                "## 4. Grounded Citations & References\n"
                "Verified against system documentation."
            )
            p_tok, c_tok = 450, 160

        # 6. Default / Research
        else:
            content = (
                "## Technical Research Overview\n"
                "Empirical data indicates robust ecosystem support, modular extensibility, "
                "and optimized token utilization."
            )
            p_tok, c_tok = 150, 60

        generation = ChatGeneration(
            message=AIMessage(
                content=content,
                response_metadata={"token_usage": {"prompt_tokens": p_tok, "completion_tokens": c_tok, "total_tokens": p_tok + c_tok}}
            )
        )
        return ChatResult(generations=[generation])

    @property
    def _llm_type(self) -> str:
        return "agentflow_mock"


def get_llm_provider() -> LLMProvider:
    """Get the configured LLM provider from environment."""
    if os.environ.get("ALLOW_MOCK_LLM", "false").lower() == "true":
        return LLMProvider.MOCK
    provider = os.environ.get("LLM_PROVIDER", "groq").lower()
    try:
        return LLMProvider(provider)
    except ValueError:
        return LLMProvider.GROQ


def get_llm(
    temperature: float = 0.3,
    model: Optional[str] = None,
    provider: Optional[LLMProvider] = None,
    **kwargs: Any,
) -> BaseChatModel:
    """Get an LLM instance based on configured provider."""
    if provider is None:
        provider = get_llm_provider()
    
    if model is None:
        model = DEFAULT_MODELS.get(provider, "llama-3.3-70b-versatile")
    
    if provider == LLMProvider.OPENAI:
        return _get_openai_llm(model, temperature, **kwargs)
    elif provider == LLMProvider.GROQ:
        return _get_groq_llm(model, temperature, **kwargs)
    elif provider == LLMProvider.MOCK:
        return AgentFlowMockChatModel(model_name=model)
    else:
        return AgentFlowMockChatModel(model_name=model)


def _get_openai_llm(
    model: str,
    temperature: float,
    **kwargs: Any,
) -> BaseChatModel:
    api_key = os.environ.get("OPENAI_API_KEY") or os.environ.get("LLM_API_KEY")
    if not api_key:
        if os.environ.get("ALLOW_MOCK_LLM", "false").lower() == "true":
            return AgentFlowMockChatModel(model_name=model)
        raise ValueError("OpenAI API key not found. Set OPENAI_API_KEY environment variable.")
    
    from langchain_openai import ChatOpenAI
    return ChatOpenAI(model=model, api_key=api_key, temperature=temperature, max_retries=1, **kwargs)


def _get_groq_llm(
    model: str,
    temperature: float,
    **kwargs: Any,
) -> BaseChatModel:
    api_key = os.environ.get("GROQ_API_KEY") or os.environ.get("LLM_API_KEY")
    if not api_key:
        if os.environ.get("ALLOW_MOCK_LLM", "false").lower() == "true":
            return AgentFlowMockChatModel(model_name=model)
        raise ValueError("Groq API key not found. Set GROQ_API_KEY environment variable.")
    
    from langchain_groq import ChatGroq
    return ChatGroq(model=model, api_key=api_key, temperature=temperature, max_retries=1, **kwargs)


def invoke_llm_with_telemetry(
    llm: BaseChatModel,
    prompt: Any,
    agent_name: str,
) -> Tuple[Any, AgentExecutionMetric]:
    """Invoke LLM and return both response and measured execution metrics."""
    start_time = time.time()
    response = llm.invoke(prompt)
    latency_ms = round((time.time() - start_time) * 1000, 2)
    
    model_name = getattr(llm, "model_name", None) or getattr(llm, "model", "default")
    provider_name = llm.__class__.__name__
    
    prompt_tokens, completion_tokens, total_tokens = extract_token_usage_from_response(response, model_name)
    cost = calculate_llm_cost(model_name, prompt_tokens, completion_tokens)
    
    metric = AgentExecutionMetric(
        agent_name=agent_name,
        model=str(model_name),
        provider=provider_name,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        total_tokens=total_tokens,
        estimated_cost_usd=cost,
        latency_ms=latency_ms,
    )
    
    return response, metric

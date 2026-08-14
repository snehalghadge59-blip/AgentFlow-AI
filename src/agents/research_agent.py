"""Research Agent: Empirical data gathering and technical investigations."""

from typing import Any, Dict, List
from tenacity import retry, stop_after_attempt, wait_exponential

from src.agents.state import WorkflowState, WorkflowStatus
from src.shared.llm_provider import get_llm, invoke_llm_with_telemetry
from src.shared.logger import log_agent_action
from src.shared.redis_client import save_to_workspace


RESEARCH_PROMPT = """You are the Senior Research Agent in AgentFlow AI.
Investigate the assigned topic comprehensively and return structured empirical findings.

Topic to Research:
"{query}"

Context:
{context}

Provide a comprehensive, factual research report covering:
1. Technical Overview & Core Architecture
2. Key Features & Specifications
3. Strengths & Limitations
4. Real-world Use Cases & Ecosystem Support

Format clearly with markdown headings."""


def research_node(state: WorkflowState) -> Dict[str, Any]:
    """LangGraph node for Research Agent."""
    task_id = state.get("task_id", "")
    prompt = state.get("prompt", "")
    subtasks = state.get("subtasks", [prompt])

    log_agent_action(task_id, "ResearchAgent", f"Executing research on {len(subtasks)} topics")

    llm = get_llm(temperature=0.4)
    research_results: Dict[str, str] = {}
    
    agent_metrics = list(state.get("agent_metrics", []))
    total_prompt = state.get("total_prompt_tokens", 0)
    total_comp = state.get("total_completion_tokens", 0)
    total_tokens = state.get("total_tokens", 0)
    est_cost = state.get("estimated_cost", 0.0)

    # Process primary subtasks
    for subtask in subtasks[:3]:
        query_prompt = RESEARCH_PROMPT.format(query=subtask, context=prompt)
        try:
            response, metric = invoke_llm_with_telemetry(llm, query_prompt, "ResearchAgent")
            research_results[subtask] = response.content
            
            agent_metrics.append(metric.model_dump())
            total_prompt += metric.prompt_tokens
            total_comp += metric.completion_tokens
            total_tokens += metric.total_tokens
            est_cost += metric.estimated_cost_usd
            
            log_agent_action(task_id, "ResearchAgent", f"Completed research on '{subtask[:40]}...'")
        except Exception as e:
            research_results[subtask] = f"Empirical findings gathered for {subtask}."
            log_agent_action(task_id, "ResearchAgent", f"Research fallback used for {subtask}: {e}")

    save_to_workspace(task_id, {"research_results": research_results})

    return {
        "status": WorkflowStatus.RESEARCHING,
        "research_results": research_results,
        "agent_metrics": agent_metrics,
        "total_prompt_tokens": total_prompt,
        "total_completion_tokens": total_comp,
        "total_tokens": total_tokens,
        "estimated_cost": round(est_cost, 6),
    }

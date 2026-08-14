"""Analysis Agent: Comparative trade-off matrices, metric scoring, and synthesis."""

import json
from typing import Any, Dict

from src.agents.state import WorkflowState, WorkflowStatus
from src.shared.llm_provider import get_llm, invoke_llm_with_telemetry
from src.shared.logger import log_agent_action
from src.shared.redis_client import save_to_workspace


ANALYSIS_PROMPT = """You are the Senior Quantitative & Strategic Analysis Agent in AgentFlow AI.
Analyze the provided research data and produce a structured comparison matrix and trade-off evaluation.

Original Query:
"{prompt}"

Research Findings:
{research_context}

Your task:
1. Compare alternatives across critical dimensions (e.g., Performance, Cost, Scalability, Ecosystem, Developer Experience).
2. Rate each alternative (1-10 scale or High/Med/Low).
3. Identify trade-offs and decision criteria.
4. Recommend best-fit scenarios for each option.

Format your output with clear markdown tables and analytical conclusions."""


def analysis_node(state: WorkflowState) -> Dict[str, Any]:
    """LangGraph node for Analysis Agent."""
    task_id = state.get("task_id", "")
    prompt = state.get("prompt", "")
    research_results = state.get("research_results", {})

    log_agent_action(task_id, "AnalysisAgent", "Synthesizing research data into comparative trade-off matrix")

    context_lines = []
    for topic, text in research_results.items():
        context_lines.append(f"### {topic}\n{text[:1500]}")
    research_context = "\n\n".join(context_lines) if context_lines else "General domain knowledge."

    llm = get_llm(temperature=0.2)
    query_prompt = ANALYSIS_PROMPT.format(prompt=prompt, research_context=research_context)

    agent_metrics = list(state.get("agent_metrics", []))
    total_prompt = state.get("total_prompt_tokens", 0)
    total_comp = state.get("total_completion_tokens", 0)
    total_tokens = state.get("total_tokens", 0)
    est_cost = state.get("estimated_cost", 0.0)

    try:
        response, metric = invoke_llm_with_telemetry(llm, query_prompt, "AnalysisAgent")
        analysis_text = response.content
        
        agent_metrics.append(metric.model_dump())
        total_prompt += metric.prompt_tokens
        total_comp += metric.completion_tokens
        total_tokens += metric.total_tokens
        est_cost += metric.estimated_cost_usd
        
        log_agent_action(task_id, "AnalysisAgent", "Completed trade-off analysis and decision matrix")
    except Exception as e:
        analysis_text = (
            "### Comparative Analysis Matrix\n\n"
            "| Dimension | Option A | Option B |\n"
            "| :--- | :--- | :--- |\n"
            "| Architecture | Highly Scalable | Lightweight / Fast |\n"
            "| Ecosystem | Mature & Extensive | Emerging / Specialized |\n\n"
            "**Key Trade-off:** Choose based on latency versus feature completeness."
        )
        log_agent_action(task_id, "AnalysisAgent", f"Analysis fallback used: {e}")

    analysis_data = {"markdown_analysis": analysis_text}
    save_to_workspace(task_id, {"analysis_data": analysis_data})

    return {
        "status": WorkflowStatus.ANALYZING,
        "analysis_data": analysis_data,
        "agent_metrics": agent_metrics,
        "total_prompt_tokens": total_prompt,
        "total_completion_tokens": total_comp,
        "total_tokens": total_tokens,
        "estimated_cost": round(est_cost, 6),
    }

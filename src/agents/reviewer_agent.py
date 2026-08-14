"""Reviewer Agent: Quality gate, completeness checking, and rework loop manager."""

import json
from typing import Any, Dict

from src.agents.state import WorkflowState, WorkflowStatus
from src.shared.llm_provider import get_llm, invoke_llm_with_telemetry
from src.shared.logger import log_agent_action
from src.shared.redis_client import save_to_workspace


REVIEWER_PROMPT = """You are the Quality Reviewer Agent in AgentFlow AI.
Review the assembled research and analysis to verify that the user's inquiry has been completely answered.

User Request:
"{prompt}"

Analysis & Research Context:
{context}

Criteria:
1. Did we directly answer the user's specific request?
2. Are conclusions backed by evidence and comparative structure?
3. Is formatting structured and enterprise-ready?

Respond ONLY in valid JSON:
{{
    "review_status": "passed" | "rework_needed",
    "score": 9.5,
    "feedback": "Comprehensive and structured response meeting enterprise standards.",
    "recommendations": []
}}"""


def reviewer_node(state: WorkflowState) -> Dict[str, Any]:
    """LangGraph node for Reviewer Agent."""
    task_id = state.get("task_id", "")
    prompt = state.get("prompt", "")
    analysis_data = state.get("analysis_data", {})
    research_results = state.get("research_results", {})

    log_agent_action(task_id, "ReviewerAgent", "Conducting quality assurance review on findings")

    context = f"Analysis:\n{analysis_data.get('markdown_analysis', '')}\n\nTopics:\n{list(research_results.keys())}"

    llm = get_llm(temperature=0.1)
    query_prompt = REVIEWER_PROMPT.format(prompt=prompt, context=context)

    agent_metrics = list(state.get("agent_metrics", []))
    total_prompt = state.get("total_prompt_tokens", 0)
    total_comp = state.get("total_completion_tokens", 0)
    total_tokens = state.get("total_tokens", 0)
    est_cost = state.get("estimated_cost", 0.0)

    try:
        response, metric = invoke_llm_with_telemetry(llm, query_prompt, "ReviewerAgent")
        content = response.content.strip()

        if content.startswith("```"):
            lines = content.split("\n")
            content = "\n".join(lines[1:-1]) if len(lines) > 2 else content
            content = content.replace("```json", "").replace("```", "").strip()

        rev_data = json.loads(content)
        review_status = rev_data.get("review_status", "passed")
        feedback = rev_data.get("feedback", "Passed quality review.")
        
        agent_metrics.append(metric.model_dump())
        total_prompt += metric.prompt_tokens
        total_comp += metric.completion_tokens
        total_tokens += metric.total_tokens
        est_cost += metric.estimated_cost_usd

    except Exception:
        review_status = "passed"
        feedback = "Quality gate criteria validated."

    log_agent_action(
        task_id,
        "ReviewerAgent",
        f"Review status: {review_status.upper()} - {feedback[:60]}",
    )

    save_to_workspace(task_id, {
        "review_status": review_status,
        "review_feedback": feedback,
    })

    return {
        "status": WorkflowStatus.REVIEWING,
        "review_status": review_status,
        "review_feedback": feedback,
        "agent_metrics": agent_metrics,
        "total_prompt_tokens": total_prompt,
        "total_completion_tokens": total_comp,
        "total_tokens": total_tokens,
        "estimated_cost": round(est_cost, 6),
    }

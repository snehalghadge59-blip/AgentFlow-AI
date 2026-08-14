"""Supervisor Agent: Task decomposition, risk assessment, and dynamic multi-agent routing."""

import json
from typing import Any, Dict, List

from src.agents.state import WorkflowState, WorkflowStatus
from src.shared.llm_provider import get_llm, invoke_llm_with_telemetry
from src.shared.logger import log_agent_action
from src.shared.redis_client import save_to_workspace


SUPERVISOR_SYSTEM_PROMPT = """You are the Supervisor Agent of AgentFlow AI, an enterprise decision intelligence platform.
Your job is to analyze the user's request, assess risk, decompose the query into focused subtasks, and select the optimal specialist agents to execute.

Available Specialist Agents:
1. "research": Gathers technical specifications, web findings, and factual background.
2. "analysis": Performs comparative trade-off analysis, feature matrices, and metric evaluations.
3. "rag": Searches uploaded internal/uploaded documents for grounded knowledge and citations.
4. "fact_check": Verifies claims, detects potential hallucinations, and tags confidence.
5. "reviewer": Quality assurance gate checking completeness, coherence, and accuracy.
6. "report": Synthesizes all findings into a structured decision intelligence report.

Routing Patterns:
- Simple Fact / Quick Summary: ["research", "report"]
- Document Q&A / Policy Review: ["rag", "fact_check", "report"]
- Deep Technical Comparison / Cloud Evaluation: ["research", "analysis", "rag", "fact_check", "reviewer", "report"]
- High-Risk Architecture or Migration Decision: ["research", "analysis", "rag", "fact_check", "reviewer", "approval", "report"]

Provide your decision in pure JSON format:
{
    "task_type": "comparison" | "rag_qa" | "analysis" | "summary" | "decision_matrix",
    "risk_level": "low" | "medium" | "high",
    "subtasks": ["subtask 1", "subtask 2", ...],
    "selected_agents": ["agent1", "agent2", ...],
    "decomposition_reasoning": "Explanation of routing strategy"
}
"""


class SupervisorAgent:
    """Supervisor Agent for dynamic workflow planning and agent delegation."""

    def __init__(self, llm=None):
        self.llm = llm or get_llm(temperature=0.1)

    def plan_workflow(self, prompt: str) -> Dict[str, Any]:
        """Decompose prompt and return structured routing plan with telemetry."""
        planning_prompt = f"""{SUPERVISOR_SYSTEM_PROMPT}

User Request:
"{prompt}"

Respond ONLY with valid JSON:"""

        try:
            response, metric = invoke_llm_with_telemetry(self.llm, planning_prompt, "SupervisorAgent")
            content = response.content.strip()

            if content.startswith("```"):
                lines = content.split("\n")
                content = "\n".join(lines[1:-1]) if len(lines) > 2 else content
                content = content.replace("```json", "").replace("```", "").strip()

            plan = json.loads(content)
            
            # Sanitize and validate
            if not isinstance(plan.get("selected_agents"), list) or not plan["selected_agents"]:
                plan["selected_agents"] = self._heuristic_agents(prompt)
            if not plan.get("task_type"):
                plan["task_type"] = self._heuristic_task_type(prompt)
            if not plan.get("risk_level"):
                plan["risk_level"] = "high" if any(w in prompt.lower() for w in ["migrate", "production", "delete", "purchase", "budget"]) else "low"
            if not plan.get("subtasks"):
                plan["subtasks"] = [f"Investigate: {prompt}"]

            return {"plan": plan, "metric": metric}

        except Exception:
            # Deterministic heuristic fallback
            fallback_plan = {
                "task_type": self._heuristic_task_type(prompt),
                "risk_level": "high" if any(w in prompt.lower() for w in ["production", "budget", "security", "deploy"]) else "low",
                "subtasks": [f"Decompose query: {prompt}"],
                "selected_agents": self._heuristic_agents(prompt),
                "decomposition_reasoning": "Determined via deterministic supervisor heuristics.",
            }
            return {"plan": fallback_plan, "metric": None}

    def _heuristic_task_type(self, prompt: str) -> str:
        p = prompt.lower()
        if any(w in p for w in ["compare", "vs", "versus", "difference", "benchmark"]):
            return "comparison"
        if any(w in p for w in ["document", "pdf", "file", "upload", "policy", "internal"]):
            return "rag_qa"
        if any(w in p for w in ["analyze", "evaluate", "architecture", "tradeoff"]):
            return "analysis"
        return "summary"

    def _heuristic_agents(self, prompt: str) -> List[str]:
        p = prompt.lower()
        if any(w in p for w in ["compare", "vs", "versus", "aws", "azure", "google cloud", "cloud"]):
            return ["research", "analysis", "rag", "fact_check", "reviewer", "report"]
        if any(w in p for w in ["document", "pdf", "file", "uploaded", "chunk"]):
            return ["rag", "fact_check", "report"]
        if any(w in p for w in ["simple", "brief", "what is", "define", "explain"]):
            return ["research", "report"]
        return ["research", "analysis", "fact_check", "reviewer", "report"]


def supervisor_node(state: WorkflowState) -> Dict[str, Any]:
    """LangGraph node for Supervisor planning."""
    task_id = state.get("task_id", "")
    prompt = state.get("prompt", "")

    log_agent_action(task_id, "SupervisorAgent", f"Decomposing task: '{prompt[:60]}...'")

    supervisor = SupervisorAgent()
    result = supervisor.plan_workflow(prompt)
    plan = result["plan"]
    metric = result.get("metric")

    agent_metrics = list(state.get("agent_metrics", []))
    total_prompt = state.get("total_prompt_tokens", 0)
    total_comp = state.get("total_completion_tokens", 0)
    total_tokens = state.get("total_tokens", 0)
    est_cost = state.get("estimated_cost", 0.0)

    if metric:
        agent_metrics.append(metric.model_dump())
        total_prompt += metric.prompt_tokens
        total_comp += metric.completion_tokens
        total_tokens += metric.total_tokens
        est_cost += metric.estimated_cost_usd

    selected = plan.get("selected_agents", ["research", "report"])
    task_type = plan.get("task_type", "summary")
    risk_level = plan.get("risk_level", "low")
    subtasks = plan.get("subtasks", [prompt])

    log_agent_action(
        task_id,
        "SupervisorAgent",
        f"Selected routing: {' -> '.join(selected)} (Type: {task_type}, Risk: {risk_level})",
        status="running",
    )

    save_to_workspace(task_id, {
        "plan": plan,
        "selected_agents": selected,
        "task_type": task_type,
        "risk_level": risk_level,
    })

    return {
        "status": WorkflowStatus.SUPERVISING,
        "task_type": task_type,
        "risk_level": risk_level,
        "selected_agents": selected,
        "subtasks": subtasks,
        "agent_metrics": agent_metrics,
        "total_prompt_tokens": total_prompt,
        "total_completion_tokens": total_comp,
        "total_tokens": total_tokens,
        "estimated_cost": round(est_cost, 6),
    }

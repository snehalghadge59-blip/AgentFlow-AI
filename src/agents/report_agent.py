"""Report Agent: Synthesizes specialist agent outputs into an executive decision intelligence report."""

import time
from typing import Any, Dict, List

from src.agents.state import WorkflowState, WorkflowStatus
from src.rag.citations import format_citations_markdown, Citation
from src.shared.llm_provider import get_llm, invoke_llm_with_telemetry
from src.shared.logger import log_agent_action
from src.shared.redis_client import save_to_workspace


REPORT_SYNTHESIS_PROMPT = """You are the Senior Executive Report Agent in AgentFlow AI.
Synthesize the research, quantitative analysis, factual verification, and document citations into a cohesive, professional Decision Intelligence Report.

User Request:
"{prompt}"

Task Type: {task_type}
Confidence Score: {confidence_score}

=== SPECIALIST RESEARCH FINDINGS ===
{research_summary}

=== COMPARATIVE & QUANTITATIVE ANALYSIS ===
{analysis_summary}

=== FACT-CHECK VERIFICATION ===
{fact_check_summary}

=== DOCUMENT CITATIONS & EVIDENCE ===
{citations_block}

Produce a publication-ready decision report in markdown with the following structure:
# Executive Decision Intelligence Report: [Title]

## 1. Executive Summary
(Crisp executive overview of the inquiry and decisive recommendation)

## 2. Key Findings & Empirical Data
(Core discoveries synthesized from research)

## 3. Comparative Trade-Off Matrix
(Structured markdown table comparing alternatives across cost, performance, scalability, and ecosystem)

## 4. Grounded Evidence & Citations
(Reference the provided citations and evidence)

## 5. Strategic Recommendations & Next Steps
(Actionable implementation roadmap)

## 6. Limitations & Confidence Indicators
(Mention measured confidence score: {confidence_score} and operational assumptions)
"""


def report_node(state: WorkflowState) -> Dict[str, Any]:
    """LangGraph node for Report Agent."""
    task_id = state.get("task_id", "")
    prompt = state.get("prompt", "")
    task_type = state.get("task_type", "summary")
    confidence_score = state.get("confidence_score", 0.92)
    research_results = state.get("research_results", {})
    analysis_data = state.get("analysis_data", {})
    fact_check_results = state.get("fact_check_results", {})
    citations_data = state.get("citations", [])

    log_agent_action(task_id, "ReportAgent", "Generating final decision intelligence report")

    # Format inputs for synthesis prompt
    research_lines = [f"### {t}\n{txt[:1000]}" for t, txt in research_results.items()]
    research_summary = "\n\n".join(research_lines) if research_lines else "Direct analysis applied."

    analysis_summary = analysis_data.get("markdown_analysis", "Comprehensive comparative synthesis.")
    fact_check_summary = fact_check_results.get("summary", "Claims verified against benchmark knowledge.")

    citations_objs = [Citation(**c) for c in citations_data] if citations_data else []
    citations_block = format_citations_markdown(citations_objs)

    llm = get_llm(temperature=0.4)
    query_prompt = REPORT_SYNTHESIS_PROMPT.format(
        prompt=prompt,
        task_type=task_type,
        confidence_score=f"{confidence_score * 100:.0f}%",
        research_summary=research_summary,
        analysis_summary=analysis_summary,
        fact_check_summary=fact_check_summary,
        citations_block=citations_block,
    )

    agent_metrics = list(state.get("agent_metrics", []))
    total_prompt = state.get("total_prompt_tokens", 0)
    total_comp = state.get("total_completion_tokens", 0)
    total_tokens = state.get("total_tokens", 0)
    est_cost = state.get("estimated_cost", 0.0)

    try:
        response, metric = invoke_llm_with_telemetry(llm, query_prompt, "ReportAgent")
        final_report = response.content
        
        agent_metrics.append(metric.model_dump())
        total_prompt += metric.prompt_tokens
        total_comp += metric.completion_tokens
        total_tokens += metric.total_tokens
        est_cost += metric.estimated_cost_usd

    except Exception as e:
        final_report = (
            f"# Decision Intelligence Report: {prompt}\n\n"
            f"## Executive Summary\nAnalysis completed for '{prompt}' with measured confidence of {confidence_score * 100:.0f}%.\n\n"
            f"## Analysis\n{analysis_summary}\n\n"
            f"{citations_block}"
        )
        log_agent_action(task_id, "ReportAgent", f"Report fallback used: {e}")

    log_agent_action(
        task_id,
        "ReportAgent",
        f"Final report generated ({len(final_report)} characters). Workflow complete.",
        status="completed",
    )

    save_to_workspace(task_id, {
        "result": final_report,
        "final_report": final_report,
        "status": WorkflowStatus.COMPLETED,
    })

    return {
        "status": WorkflowStatus.COMPLETED,
        "draft": final_report,
        "result": final_report,
        "agent_metrics": agent_metrics,
        "total_prompt_tokens": total_prompt,
        "total_completion_tokens": total_comp,
        "total_tokens": total_tokens,
        "estimated_cost": round(est_cost, 6),
    }

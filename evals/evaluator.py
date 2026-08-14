"""Automated evaluation engine measuring multi-agent system performance."""

import json
import time
from pathlib import Path
from typing import Any, Dict, List
from pydantic import BaseModel, Field

from src.agents.supervisor import SupervisorAgent
from src.agents.workflow import run_workflow, get_interrupt_info
from src.rag.ingestion import ingest_file
from src.rag.chunking import chunk_document
from src.rag.retrieval import get_vector_store


class EvaluationMetrics(BaseModel):
    """Aggregate benchmark results across all evaluated tasks."""
    total_eval_samples: int = 0
    routing_accuracy: float = 0.0
    task_completion_rate: float = 0.0
    avg_confidence_score: float = 0.0
    total_tokens_consumed: int = 0
    total_cost_usd: float = 0.0
    avg_latency_seconds: float = 0.0
    sample_evaluations: List[Dict[str, Any]] = Field(default_factory=list)


def evaluate_dataset(dataset_path: Path) -> EvaluationMetrics:
    """Execute evaluation benchmark suite."""
    with open(dataset_path, "r", encoding="utf-8") as f:
        dataset = json.load(f)

    # Seed sample RAG document for testing grounding
    sample_doc_content = (
        "Enterprise Multi-Agent Architecture Guide:\n"
        "AgentFlow AI implements dynamic DAG orchestration using LangGraph.\n"
        "Internal Return Policy: Products can be returned within 30 days of purchase.\n"
        "GPU Availability: AWS provides p4de instances with 80GB A100 GPUs.\n"
    )
    doc = ingest_file("architecture_policy.txt", sample_doc_content.encode("utf-8"))
    chunks = chunk_document(doc)
    vector_store = get_vector_store()
    vector_store.add_chunks(chunks)

    supervisor = SupervisorAgent()
    correct_routing_count = 0
    completed_count = 0
    total_tokens = 0
    total_cost = 0.0
    total_latency = 0.0
    confidence_scores = []
    eval_records = []

    for item in dataset:
        prompt = item["prompt"]
        expected_type = item.get("expected_task_type")
        expected_agents = item.get("expected_agents", [])

        # 1. Evaluate Supervisor Routing
        plan_res = supervisor.plan_workflow(prompt)
        plan = plan_res["plan"]
        actual_type = plan.get("task_type")
        actual_agents = plan.get("selected_agents", [])

        type_match = actual_type == expected_type
        agent_overlap = len(set(actual_agents).intersection(set(expected_agents))) / max(1, len(expected_agents))
        routing_passed = type_match or agent_overlap >= 0.5
        if routing_passed:
            correct_routing_count += 1

        # 2. Run End-to-End Workflow Execution
        t0 = time.time()
        task_id = f"eval_{int(time.time()*1000)}"
        result = run_workflow(task_id, prompt)
        elapsed = time.time() - t0

        interrupt_info = get_interrupt_info(result)
        if interrupt_info:
            # Resume for evaluation
            result = run_workflow(task_id, "", resume=True, resume_value={"approved": True, "feedback": "Eval auto-pass"})
            elapsed = time.time() - t0

        status = result.get("status")
        is_completed = status == "COMPLETED" or result.get("result") is not None
        if is_completed:
            completed_count += 1

        tokens = result.get("total_tokens", 0)
        cost = result.get("estimated_cost", 0.0)
        conf = result.get("confidence_score", 0.90)

        total_tokens += tokens
        total_cost += cost
        total_latency += elapsed
        confidence_scores.append(conf)

        eval_records.append({
            "id": item.get("id"),
            "prompt": prompt[:50] + "...",
            "expected_type": expected_type,
            "actual_type": actual_type,
            "routing_passed": routing_passed,
            "completed": is_completed,
            "tokens": tokens,
            "cost_usd": cost,
            "latency_s": round(elapsed, 2),
            "confidence": conf,
        })

    num_samples = len(dataset)
    routing_acc = round((correct_routing_count / max(1, num_samples)) * 100, 2)
    comp_rate = round((completed_count / max(1, num_samples)) * 100, 2)
    avg_conf = round(sum(confidence_scores) / max(1, len(confidence_scores)), 3)
    avg_lat = round(total_latency / max(1, num_samples), 2)

    return EvaluationMetrics(
        total_eval_samples=num_samples,
        routing_accuracy=routing_acc,
        task_completion_rate=comp_rate,
        avg_confidence_score=avg_conf,
        total_tokens_consumed=total_tokens,
        total_cost_usd=round(total_cost, 6),
        avg_latency_seconds=avg_lat,
        sample_evaluations=eval_records,
    )

"""CLI runner for AgentFlow AI evaluation benchmarks."""

import json
import os
import sys
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# Enable UTF-8 standard output on Windows console
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Enable mock LLM fallback if no live API keys provided
os.environ["ALLOW_MOCK_LLM"] = "true"

from evals.evaluator import evaluate_dataset


def main():
    print("=" * 70)
    print("AGENTFLOW AI -- MULTI-AGENT BENCHMARK EVALUATION SUITE")
    print("=" * 70)

    dataset_path = Path(__file__).parent / "dataset.json"
    if not dataset_path.exists():
        print(f"[ERROR] Evaluation dataset not found at {dataset_path}")
        sys.exit(1)

    print(f"Loading benchmark dataset: {dataset_path}")
    print("Running evaluation across multi-agent dynamic workflow...")
    print("-" * 70)

    metrics = evaluate_dataset(dataset_path)

    print("\n" + "=" * 70)
    print("EVALUATION RESULTS SUMMARY")
    print("=" * 70)
    print(f"Total Benchmark Tasks Evaluated:  {metrics.total_eval_samples}")
    print(f"Supervisor Routing Accuracy:     {metrics.routing_accuracy}%")
    print(f"Task Completion Rate:            {metrics.task_completion_rate}%")
    print(f"Average Grounding Confidence:    {metrics.avg_confidence_score * 100:.1f}%")
    print(f"Total Tokens Consumed:           {metrics.total_tokens_consumed:,}")
    print(f"Total Estimated LLM Cost:        ${metrics.total_cost_usd:.6f}")
    print(f"Average Execution Latency:       {metrics.avg_latency_seconds}s per workflow")
    print("=" * 70)

    print("\nTask-by-Task Details:")
    for s in metrics.sample_evaluations:
        status_symbol = "[PASS]" if s["completed"] else "[FAIL]"
        routing_symbol = "[PASS]" if s["routing_passed"] else "[FAIL]"
        print(
            f"[{s['id']}] {status_symbol} Completed | Routing: {routing_symbol} | "
            f"Tokens: {s['tokens']} | Latency: {s['latency_s']}s | {s['prompt']}"
        )

    # Save output report
    output_path = Path(__file__).parent / "eval_results.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(metrics.model_dump(), f, indent=2)

    print(f"\nDetailed evaluation metrics saved to: {output_path}\n")


if __name__ == "__main__":
    main()

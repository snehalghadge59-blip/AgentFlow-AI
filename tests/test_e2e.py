"""End-to-end multi-agent workflow tests."""

import pytest
from src.agents.workflow import run_workflow, get_interrupt_info
from src.agents.state import WorkflowStatus
from src.rag.ingestion import ingest_file
from src.rag.chunking import chunk_document
from src.rag.retrieval import get_vector_store


class TestEndToEndWorkflow:
    """Test full multi-agent orchestration end-to-end."""

    def test_e2e_comparison_workflow(self):
        prompt = "Compare AWS vs Google Cloud for deploying an AI inference service"
        task_id = "test_e2e_comp_01"

        result = run_workflow(task_id, prompt)

        assert result is not None
        assert result.get("status") in [WorkflowStatus.COMPLETED, WorkflowStatus.AWAITING_APPROVAL]
        assert result.get("total_tokens") >= 0
        assert result.get("estimated_cost") >= 0.0

    def test_e2e_rag_grounded_workflow(self):
        # 1. Ingest document
        doc_content = "Internal Guidelines: All GPU nodes must use TensorRT-LLM for optimization."
        doc = ingest_file("guidelines.txt", doc_content.encode("utf-8"))
        chunks = chunk_document(doc)
        get_vector_store().add_chunks(chunks)

        # 2. Query
        prompt = "What optimization must be used for GPU nodes according to guidelines?"
        task_id = "test_e2e_rag_02"
        result = run_workflow(task_id, prompt)

        assert result is not None
        assert result.get("status") in [WorkflowStatus.COMPLETED, WorkflowStatus.AWAITING_APPROVAL]
        if result.get("result"):
            assert len(result.get("result")) > 20

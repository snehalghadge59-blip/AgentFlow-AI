"""Tests for workflow state, graph compilation, and nodes."""

import pytest
from src.agents.state import WorkflowState, WorkflowStatus
from src.agents.workflow import create_workflow, get_workflow


class TestWorkflowGraph:
    """Test StateGraph compilation and state schemas."""

    def test_workflow_state_initialization(self):
        state: WorkflowState = {
            "task_id": "state-test-1",
            "prompt": "Test query",
            "status": WorkflowStatus.PENDING,
            "total_tokens": 0,
            "estimated_cost": 0.0,
        }
        assert state["task_id"] == "state-test-1"
        assert state["status"] == WorkflowStatus.PENDING

    def test_workflow_compilation(self):
        graph = create_workflow()
        assert graph is not None
        assert hasattr(graph, "invoke")

    def test_get_workflow_singleton(self):
        w1 = get_workflow()
        w2 = get_workflow()
        assert w1 is w2

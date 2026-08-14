"""Tests for Human-in-the-loop genuine interrupt and resume."""

import pytest
from src.agents.workflow import run_workflow, get_interrupt_info
from src.agents.state import WorkflowStatus


class TestHumanInTheLoop:
    """Test genuine pause and resume behavior of Human-in-the-Loop governance."""

    def test_workflow_interrupt_on_high_risk(self):
        task_id = "test_hitl_pause_01"
        prompt = "Evaluate migrating our production database with critical security budget implications"

        result = run_workflow(task_id, prompt)
        interrupt_info = get_interrupt_info(result)

        assert interrupt_info is not None
        assert "action_requested" in interrupt_info
        assert interrupt_info["risk_level"] in ["high", "critical"]

    def test_workflow_resume_on_approval(self):
        task_id = "test_hitl_resume_02"
        prompt = "Evaluate migrating our production infrastructure with critical budget impact"

        # 1. First run triggers pause
        res1 = run_workflow(task_id, prompt)
        interrupt_info = get_interrupt_info(res1)
        assert interrupt_info is not None

        # 2. Resume with approval
        res2 = run_workflow(
            task_id,
            prompt="",
            resume=True,
            resume_value={"approved": True, "feedback": "Approved by senior architect."},
        )

        assert res2["status"] == WorkflowStatus.COMPLETED
        assert res2["approved"] is True
        assert res2["result"] is not None

    def test_workflow_resume_on_rejection(self):
        task_id = "test_hitl_reject_03"
        prompt = "Evaluate migrating our production infrastructure with critical budget impact"

        # 1. First run triggers pause
        res1 = run_workflow(task_id, prompt)
        assert get_interrupt_info(res1) is not None

        # 2. Resume with rejection
        res2 = run_workflow(
            task_id,
            prompt="",
            resume=True,
            resume_value={"approved": False, "feedback": "Rejected: Cost exceeds quarterly cap."},
        )

        assert res2["status"] == WorkflowStatus.FAILED
        assert res2["approved"] is False
        assert "Rejected" in res2["error"]

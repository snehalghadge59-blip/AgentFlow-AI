"""Unit tests for individual specialist agent nodes."""

from unittest.mock import patch, MagicMock
from langchain_core.messages import AIMessage

from src.agents.research_agent import research_node
from src.agents.analysis_agent import analysis_node
from src.agents.fact_check_agent import fact_check_node
from src.agents.reviewer_agent import reviewer_node
from src.agents.report_agent import report_node
from src.agents.state import WorkflowState, WorkflowStatus


class TestSpecialistAgents:
    """Test individual specialist agent execution nodes."""

    @patch("src.agents.research_agent.invoke_llm_with_telemetry")
    def test_research_node(self, mock_invoke):
        mock_metric = MagicMock(prompt_tokens=100, completion_tokens=50, total_tokens=150, estimated_cost_usd=0.0001, model_dump=lambda: {})
        mock_invoke.return_value = (AIMessage(content="Empirical research findings on topic."), mock_metric)

        state: WorkflowState = {
            "task_id": "test-123",
            "prompt": "Investigate distributed caching",
            "subtasks": ["Investigate distributed caching"],
        }
        res = research_node(state)

        assert res["status"] == WorkflowStatus.RESEARCHING
        assert "research_results" in res
        assert res["total_tokens"] >= 0

    @patch("src.agents.analysis_agent.invoke_llm_with_telemetry")
    def test_analysis_node(self, mock_invoke):
        mock_metric = MagicMock(prompt_tokens=100, completion_tokens=50, total_tokens=150, estimated_cost_usd=0.0001, model_dump=lambda: {})
        mock_invoke.return_value = (AIMessage(content="| Metric | A | B |\n|---|---|---|"), mock_metric)

        state: WorkflowState = {
            "task_id": "test-123",
            "prompt": "Compare Redis vs Memcached",
            "research_results": {"Redis": "In-memory datastore", "Memcached": "Simple cache"},
        }
        res = analysis_node(state)

        assert res["status"] == WorkflowStatus.ANALYZING
        assert "analysis_data" in res

    @patch("src.agents.fact_check_agent.invoke_llm_with_telemetry")
    def test_fact_check_node(self, mock_invoke):
        mock_metric = MagicMock(prompt_tokens=100, completion_tokens=50, total_tokens=150, estimated_cost_usd=0.0001, model_dump=lambda: {})
        mock_invoke.return_value = (AIMessage(content='{"verified": true, "confidence_score": 0.95}'), mock_metric)

        state: WorkflowState = {
            "task_id": "test-123",
            "prompt": "Verify cloud specs",
            "research_results": {"AWS": "Cloud specs"},
        }
        res = fact_check_node(state)

        assert res["status"] == WorkflowStatus.FACT_CHECKING
        assert res["confidence_score"] >= 0.8

    @patch("src.agents.reviewer_agent.invoke_llm_with_telemetry")
    def test_reviewer_node(self, mock_invoke):
        mock_metric = MagicMock(prompt_tokens=100, completion_tokens=50, total_tokens=150, estimated_cost_usd=0.0001, model_dump=lambda: {})
        mock_invoke.return_value = (AIMessage(content='{"review_status": "passed", "feedback": "Criteria met."}'), mock_metric)

        state: WorkflowState = {
            "task_id": "test-123",
            "prompt": "Review architecture",
            "analysis_data": {"markdown_analysis": "Comprehensive matrix"},
        }
        res = reviewer_node(state)

        assert res["status"] == WorkflowStatus.REVIEWING
        assert res["review_status"] == "passed"

    @patch("src.agents.report_agent.invoke_llm_with_telemetry")
    def test_report_node(self, mock_invoke):
        mock_metric = MagicMock(prompt_tokens=100, completion_tokens=50, total_tokens=150, estimated_cost_usd=0.0001, model_dump=lambda: {})
        mock_invoke.return_value = (AIMessage(content="# Decision Intelligence Report\nExecutive Summary"), mock_metric)

        state: WorkflowState = {
            "task_id": "test-123",
            "prompt": "Synthesize report",
            "research_results": {"Topic": "Data"},
            "analysis_data": {"markdown_analysis": "Matrix"},
            "confidence_score": 0.95,
        }
        res = report_node(state)

        assert res["status"] == WorkflowStatus.COMPLETED
        assert "Executive Summary" in res["result"]

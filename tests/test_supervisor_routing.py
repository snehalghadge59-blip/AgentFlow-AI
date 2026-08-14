"""Tests for Supervisor Agent dynamic task decomposition and routing."""

import pytest
from src.agents.supervisor import SupervisorAgent, supervisor_node
from src.agents.workflow import (
    route_after_supervisor,
    route_after_research,
    route_after_analysis,
    route_after_rag,
    route_after_fact_check,
    route_after_reviewer,
)


class TestSupervisorAgent:
    """Test dynamic routing intelligence of Supervisor Agent."""

    def test_comparison_query_routing(self):
        supervisor = SupervisorAgent()
        prompt = "Compare AWS vs Azure for AI GPU workloads"
        res = supervisor.plan_workflow(prompt)
        plan = res["plan"]

        assert plan["task_type"] == "comparison"
        assert "research" in plan["selected_agents"]
        assert "analysis" in plan["selected_agents"]
        assert "report" in plan["selected_agents"]

    def test_rag_document_routing(self):
        supervisor = SupervisorAgent()
        prompt = "What is mentioned in the uploaded company policy PDF document?"
        res = supervisor.plan_workflow(prompt)
        plan = res["plan"]

        assert plan["task_type"] == "rag_qa"
        assert "rag" in plan["selected_agents"]
        assert "report" in plan["selected_agents"]

    def test_simple_summary_routing(self):
        supervisor = SupervisorAgent()
        prompt = "What is a neural network in simple terms?"
        res = supervisor.plan_workflow(prompt)
        plan = res["plan"]

        assert plan["task_type"] == "summary"
        assert "research" in plan["selected_agents"]
        assert "report" in plan["selected_agents"]

    def test_high_risk_migration_detection(self):
        supervisor = SupervisorAgent()
        prompt = "Evaluate migrating our production Kubernetes cluster to AWS EKS with critical budget impact"
        res = supervisor.plan_workflow(prompt)
        plan = res["plan"]

        assert plan["risk_level"] == "high"

    def test_dynamic_conditional_edges(self):
        """Test LangGraph edge routing functions."""
        state_comparison = {"selected_agents": ["research", "analysis", "rag", "fact_check", "reviewer", "report"]}
        assert route_after_supervisor(state_comparison) == "research"
        assert route_after_research(state_comparison) == "analysis"
        assert route_after_analysis(state_comparison) == "rag"
        assert route_after_rag(state_comparison) == "fact_check"
        assert route_after_fact_check(state_comparison) == "reviewer"
        assert route_after_reviewer(state_comparison) == "report"

        state_rag = {"selected_agents": ["rag", "fact_check", "report"]}
        assert route_after_supervisor(state_rag) == "rag"
        assert route_after_rag(state_rag) == "fact_check"
        assert route_after_fact_check(state_rag) == "report"

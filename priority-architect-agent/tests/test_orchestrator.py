"""
Integration Test for Orchestrator (Full Pipeline)
===================================================
Tests the complete pipeline: Problem → Analysis → Tasks → Priorities → Prompts.
Runs in demo mode — no API key needed.
"""

import pytest
from agent.models import Problem
from agent.orchestrator import DEMO_SCENARIOS, Orchestrator


@pytest.fixture
def orchestrator():
    """Create orchestrator in demo mode."""
    return Orchestrator(use_llm=False)


class TestOrchestrator:
    """Integration test suite for the full pipeline."""

    def test_full_pipeline_crypto(self, orchestrator):
        """Run full pipeline on crypto trading scenario."""
        problem = DEMO_SCENARIOS[0]
        plan = orchestrator.run(problem)

        assert plan.analysis is not None
        assert plan.analysis.core_problem
        assert len(plan.tasks) > 0
        assert len(plan.phases) > 0
        assert len(plan.prompts) > 0
        assert len(plan.mvp_tasks) > 0
        assert plan.total_score > 0

    def test_full_pipeline_saas(self, orchestrator):
        """Run full pipeline on SaaS analytics scenario."""
        problem = DEMO_SCENARIOS[1]
        plan = orchestrator.run(problem)

        assert plan.analysis is not None
        assert len(plan.tasks) > 0
        assert plan.total_score > 0

    def test_full_pipeline_seo(self, orchestrator):
        """Run full pipeline on SEO research scenario."""
        problem = DEMO_SCENARIOS[2]
        plan = orchestrator.run(problem)

        assert plan.analysis is not None
        assert len(plan.tasks) > 0
        assert plan.total_score > 0

    def test_tasks_are_prioritized(self, orchestrator):
        """Verify tasks come back sorted by priority."""
        plan = orchestrator.run(DEMO_SCENARIOS[0])
        ranked = plan.ranked_tasks()
        for i in range(len(ranked) - 1):
            assert ranked[i].priority.total >= ranked[i + 1].priority.total

    def test_prompts_match_tasks(self, orchestrator):
        """Verify every task has a corresponding prompt."""
        plan = orchestrator.run(DEMO_SCENARIOS[0])
        task_ids = {t.id for t in plan.tasks}
        prompt_ids = {p.task_id for p in plan.prompts}
        assert task_ids == prompt_ids

    def test_pipeline_timing_metrics(self, orchestrator):
        """Verify pipeline produces timing metrics."""
        orchestrator.run(DEMO_SCENARIOS[0])
        metrics = orchestrator.metrics.to_dict()

        assert "stage_times_seconds" in metrics
        assert "total_time_seconds" in metrics
        assert metrics["total_time_seconds"] > 0
        assert "analysis" in metrics["stage_times_seconds"]
        assert "priority_scoring" in metrics["stage_times_seconds"]

    def test_custom_problem(self, orchestrator):
        """Verify pipeline works with a custom problem."""
        problem = Problem(
            title="Weather App",
            description="Build a weather forecast application that shows current weather and 5-day forecast.",
        )
        plan = orchestrator.run(problem)
        assert plan.analysis is not None
        assert len(plan.tasks) > 0

    def test_minimal_problem(self, orchestrator):
        """Verify pipeline handles minimal input."""
        problem = Problem(
            title="App",
            description="Build an app.",
        )
        plan = orchestrator.run(problem)
        assert plan.analysis is not None
        assert len(plan.tasks) > 0

    def test_execution_plan_methods(self, orchestrator):
        """Test ExecutionPlan utility methods."""
        plan = orchestrator.run(DEMO_SCENARIOS[0])

        first_task = plan.tasks[0]
        found = plan.get_task(first_task.id)
        assert found is not None
        assert found.id == first_task.id

        assert plan.get_task("INVALID") is None

        ranked = plan.ranked_tasks()
        assert len(ranked) == len(plan.tasks)

        assert plan.task_count > 0
        assert plan.mvp_task_count >= 0

    def test_all_demo_scenarios_complete(self, orchestrator):
        """Verify all built-in scenarios run without errors."""
        for scenario in DEMO_SCENARIOS:
            plan = orchestrator.run(scenario)
            assert plan is not None
            assert plan.total_score > 0

"""
Unit Tests for Task Planner
============================
Tests task generation, phase grouping, dependency chains,
and domain-specific template selection.
"""

import pytest
from agent.analyzer import ProblemAnalyzer
from agent.models import DomainType, Problem, ScopeTag
from agent.planner import TaskPlanner


@pytest.fixture
def planner():
    """Create planner in demo mode."""
    return TaskPlanner(use_llm=False)


@pytest.fixture
def analyzer():
    return ProblemAnalyzer(use_llm=False)


@pytest.fixture
def crypto_problem():
    return Problem(
        title="Crypto Trading Dashboard",
        description=(
            "Build a real-time cryptocurrency trading dashboard using Binance API. "
            "Stream live price data, display charts, implement price alerts, "
            "and track portfolio positions."
        ),
    )


@pytest.fixture
def generic_problem():
    return Problem(
        title="Project Management Tool",
        description=(
            "Create a project management tool that allows teams to create tasks, "
            "assign them to members, track progress, and generate reports."
        ),
    )


class TestTaskPlanner:
    """Test suite for TaskPlanner."""

    def test_generates_tasks(self, planner, analyzer, crypto_problem):
        """Verify tasks are generated from analysis."""
        analysis = analyzer.analyze(crypto_problem)
        tasks = planner.generate_tasks(crypto_problem, analysis)
        assert len(tasks) > 0

    def test_tasks_have_unique_ids(self, planner, analyzer, crypto_problem):
        """Verify all tasks have unique IDs."""
        analysis = analyzer.analyze(crypto_problem)
        tasks = planner.generate_tasks(crypto_problem, analysis)
        ids = [t.id for t in tasks]
        assert len(ids) == len(set(ids))

    def test_fintech_template_used(self, planner, analyzer, crypto_problem):
        """Verify fintech domain uses fintech template."""
        analysis = analyzer.analyze(crypto_problem)
        assert analysis.domain == DomainType.FINTECH
        tasks = planner.generate_tasks(crypto_problem, analysis)
        assert any("api" in t.title.lower() for t in tasks)

    def test_generic_fallback(self, planner, analyzer, generic_problem):
        """Verify generic template is used for unknown domains."""
        analysis = analyzer.analyze(generic_problem)
        tasks = planner.generate_tasks(generic_problem, analysis)
        assert len(tasks) > 0
        assert "setup" in tasks[0].title.lower() or "setup" in tasks[0].description.lower()

    def test_tasks_have_dependencies(self, planner, analyzer, crypto_problem):
        """Verify at least some tasks have dependencies."""
        analysis = analyzer.analyze(crypto_problem)
        tasks = planner.generate_tasks(crypto_problem, analysis)
        has_deps = any(t.dependencies for t in tasks)
        assert has_deps

    def test_first_tasks_have_no_dependencies(self, planner, analyzer, crypto_problem):
        """Verify at least one task has no dependencies (can start immediately)."""
        analysis = analyzer.analyze(crypto_problem)
        tasks = planner.generate_tasks(crypto_problem, analysis)
        foundation = [t for t in tasks if not t.dependencies]
        assert len(foundation) >= 1

    def test_mvp_tasks_exist(self, planner, analyzer, crypto_problem):
        """Verify MVP-scoped tasks exist."""
        analysis = analyzer.analyze(crypto_problem)
        tasks = planner.generate_tasks(crypto_problem, analysis)
        mvp_tasks = [t for t in tasks if t.scope == ScopeTag.MVP]
        assert len(mvp_tasks) >= 1

    def test_phase_generation(self, planner, analyzer, crypto_problem):
        """Verify phases are generated from tasks."""
        analysis = analyzer.analyze(crypto_problem)
        tasks = planner.generate_tasks(crypto_problem, analysis)
        phases = planner.generate_phases(tasks)
        assert len(phases) >= 1

    def test_phase_1_is_foundation(self, planner, analyzer, crypto_problem):
        """Phase 1 should contain tasks with no dependencies."""
        analysis = analyzer.analyze(crypto_problem)
        tasks = planner.generate_tasks(crypto_problem, analysis)
        phases = planner.generate_phases(tasks)
        if phases:
            assert phases[0].name == "Foundation"

    def test_all_tasks_in_phases(self, planner, analyzer, crypto_problem):
        """Verify every task appears in exactly one phase."""
        analysis = analyzer.analyze(crypto_problem)
        tasks = planner.generate_tasks(crypto_problem, analysis)
        phases = planner.generate_phases(tasks)

        phase_task_ids = []
        for phase in phases:
            phase_task_ids.extend(phase.task_ids)

        task_ids = {t.id for t in tasks}
        phase_ids = set(phase_task_ids)

        assert task_ids == phase_ids

    def test_effort_estimates(self, planner, analyzer, crypto_problem):
        """Verify tasks have effort estimates."""
        analysis = analyzer.analyze(crypto_problem)
        tasks = planner.generate_tasks(crypto_problem, analysis)
        for task in tasks:
            assert task.effort is not None

    def test_llm_fallback(self):
        """Verify LLM mode falls back when no API key."""
        planner = TaskPlanner(use_llm=True, api_key=None)
        assert planner.use_llm is False

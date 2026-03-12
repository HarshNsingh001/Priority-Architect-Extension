"""
Unit Tests for Priority Scoring Engine
=======================================
Tests the weighted priority algorithm, dependency graph analysis,
critical path detection, and Pareto analysis.
"""

import pytest
from agent.models import EffortLevel, PriorityScore, ScopeTag, Task
from agent.priority_engine import PriorityEngine


@pytest.fixture
def engine():
    """Create engine with default weights."""
    return PriorityEngine()


@pytest.fixture
def sample_tasks():
    """Create a set of sample tasks with dependencies."""
    return [
        Task(
            id="T001",
            title="API Client Setup",
            description="Create core API client with authentication",
            effort=EffortLevel.SMALL,
            scope=ScopeTag.MVP,
            dependencies=[],
        ),
        Task(
            id="T002",
            title="WebSocket Data Stream",
            description="Implement real-time data streaming via WebSocket",
            effort=EffortLevel.MEDIUM,
            scope=ScopeTag.MVP,
            dependencies=["T001"],
        ),
        Task(
            id="T003",
            title="Data Processing Pipeline",
            description="Build data normalization and transformation layer",
            effort=EffortLevel.MEDIUM,
            scope=ScopeTag.MVP,
            dependencies=["T001"],
        ),
        Task(
            id="T004",
            title="Alert System",
            description="Create configurable alert engine with notifications",
            effort=EffortLevel.MEDIUM,
            scope=ScopeTag.MVP,
            dependencies=["T002", "T003"],
        ),
        Task(
            id="T005",
            title="Dashboard UI Polish",
            description="Style and polish the dashboard interface",
            effort=EffortLevel.LARGE,
            scope=ScopeTag.NICE_TO_HAVE,
            dependencies=["T004"],
        ),
    ]


@pytest.fixture
def independent_tasks():
    """Tasks with no dependencies."""
    return [
        Task(
            id="T001",
            title="Core Feature A",
            description="Build the primary feature",
            effort=EffortLevel.MEDIUM,
        ),
        Task(
            id="T002",
            title="Core Feature B",
            description="Build the secondary feature",
            effort=EffortLevel.SMALL,
        ),
    ]


class TestPriorityEngine:
    """Test suite for PriorityEngine."""

    def test_score_tasks_returns_scored_tasks(self, engine, sample_tasks):
        """Verify all tasks get scored."""
        scored = engine.score_tasks(sample_tasks)
        assert len(scored) == len(sample_tasks)
        for task in scored:
            assert task.priority is not None
            assert task.priority.total > 0

    def test_scores_within_valid_range(self, engine, sample_tasks):
        """Verify all scores are within 1-10000 range."""
        engine.score_tasks(sample_tasks)
        for task in sample_tasks:
            p = task.priority
            assert 0 < p.total <= 10000
            assert 0 < p.impact <= 10000
            assert 0 < p.urgency <= 10000
            assert 0 <= p.complexity_inverse <= 10000
            assert 0 <= p.dependency_weight <= 10000

    def test_tasks_sorted_by_priority(self, engine, sample_tasks):
        """Verify tasks are sorted descending by total score."""
        scored = engine.score_tasks(sample_tasks)
        for i in range(len(scored) - 1):
            assert scored[i].priority.total >= scored[i + 1].priority.total

    def test_foundation_task_ranks_high(self, engine, sample_tasks):
        """Foundation tasks (no deps) should rank higher."""
        scored = engine.score_tasks(sample_tasks)
        t001_rank = next(i for i, t in enumerate(scored) if t.id == "T001")
        assert t001_rank <= 2

    def test_ui_polish_ranks_lower(self, engine, sample_tasks):
        """Nice-to-have UI tasks should rank lower."""
        scored = engine.score_tasks(sample_tasks)
        t005_rank = next(i for i, t in enumerate(scored) if t.id == "T005")
        assert t005_rank >= 3

    def test_dependency_weight_rewards_unblocking(self, engine, sample_tasks):
        """T001 unblocks T002, T003 → should have higher dependency weight."""
        engine.score_tasks(sample_tasks)
        t001 = next(t for t in sample_tasks if t.id == "T001")
        t005 = next(t for t in sample_tasks if t.id == "T005")
        assert t001.priority.dependency_weight > t005.priority.dependency_weight

    def test_complexity_inverse_favors_simple_tasks(self, engine, sample_tasks):
        """Simpler (lower effort) tasks should have higher complexity_inverse."""
        engine.score_tasks(sample_tasks)
        small_task = next(t for t in sample_tasks if t.effort == EffortLevel.SMALL)
        large_task = next(t for t in sample_tasks if t.effort == EffortLevel.LARGE)
        assert small_task.priority.complexity_inverse > large_task.priority.complexity_inverse

    def test_empty_task_list(self, engine):
        """Verify engine handles empty input gracefully."""
        result = engine.score_tasks([])
        assert result == []

    def test_custom_weights(self):
        """Verify custom weights are accepted."""
        custom = {"impact": 0.5, "urgency": 0.2, "complexity_inverse": 0.2, "dependency_weight": 0.1}
        engine = PriorityEngine(weights=custom)
        assert engine.weights == custom

    def test_invalid_weights_raise_error(self):
        """Weights not summing to 1.0 should raise ValueError."""
        bad_weights = {"impact": 0.5, "urgency": 0.5, "complexity_inverse": 0.5, "dependency_weight": 0.5}
        with pytest.raises(ValueError, match="sum to 1.0"):
            PriorityEngine(weights=bad_weights)

    def test_mvp_auto_tagging(self, engine, sample_tasks):
        """Verify high-scoring tasks are auto-tagged as MVP."""
        engine.score_tasks(sample_tasks)
        for task in sample_tasks:
            if task.priority.total >= engine.mvp_threshold:
                assert task.scope == ScopeTag.MVP

    def test_critical_path(self, engine, sample_tasks):
        """Critical path should be the longest dependency chain."""
        path = engine.get_critical_path(sample_tasks)
        assert len(path) >= 2
        assert path[0] == "T001"
        assert path[-1] == "T005"

    def test_pareto_tasks(self, engine, sample_tasks):
        """Pareto selection should return top 20% of tasks."""
        engine.score_tasks(sample_tasks)
        pareto = engine.get_pareto_tasks(sample_tasks)
        assert len(pareto) >= 1
        pareto_ids = {t.id for t in pareto}
        non_pareto = [t for t in sample_tasks if t.id not in pareto_ids]
        if pareto and non_pareto:
            min_pareto = min(t.priority.total for t in pareto)
            max_non_pareto = max(t.priority.total for t in non_pareto)
            assert min_pareto >= max_non_pareto

    def test_independent_tasks_scored(self, engine, independent_tasks):
        """Tasks without dependencies should all be scored."""
        scored = engine.score_tasks(independent_tasks)
        assert len(scored) == 2
        for task in scored:
            assert task.priority is not None

    def test_priority_score_to_dict(self):
        """Verify PriorityScore serialization."""
        score = PriorityScore(
            impact=8500.5,
            urgency=7200.3,
            complexity_inverse=9000.0,
            dependency_weight=4000.0,
            total=7500.0,
        )
        d = score.to_dict()
        assert d["impact"] == 8500  # round(8500.5) = 8500 (banker's rounding)
        assert d["urgency"] == 7200
        assert d["total"] == 7500

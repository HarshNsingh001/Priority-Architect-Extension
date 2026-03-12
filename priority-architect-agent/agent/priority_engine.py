"""
Priority Scoring Engine
=======================
Scores and ranks tasks on a 1-10,000 scale using a weighted multi-factor
algorithm with dependency graph analysis.

Formula:
    score = (impact × 0.35) + (urgency × 0.30) +
            (complexity_inverse × 0.20) + (dependency_weight × 0.15)

The engine also performs:
    - Dependency graph construction and critical path detection
    - Pareto analysis (top 20% tasks delivering 80% value)
    - Automatic MVP tagging based on configurable threshold
"""

from __future__ import annotations

from typing import Optional

import networkx as nx

from agent.models import (
    EffortLevel,
    PriorityScore,
    ScopeTag,
    Task,
)


class PriorityEngine:
    """
    Multi-factor priority scoring engine with dependency awareness.

    Scores each task on a 1-10,000 scale and ranks them for execution order.
    """

    DEFAULT_WEIGHTS = {
        "impact": 0.35,
        "urgency": 0.30,
        "complexity_inverse": 0.20,
        "dependency_weight": 0.15,
    }

    EFFORT_COMPLEXITY: dict[EffortLevel, float] = {
        EffortLevel.TRIVIAL: 0.1,
        EffortLevel.SMALL: 0.25,
        EffortLevel.MEDIUM: 0.5,
        EffortLevel.LARGE: 0.75,
        EffortLevel.EPIC: 1.0,
    }

    def __init__(
        self,
        weights: Optional[dict[str, float]] = None,
        mvp_threshold: int = 7500,
        scale_max: int = 10000,
    ):
        """
        Initialize the Priority Engine.

        Args:
            weights: Custom weight configuration (must sum to 1.0)
            mvp_threshold: Score above which tasks are tagged as MVP
            scale_max: Maximum score value (default 10000)
        """
        self.weights = weights or self.DEFAULT_WEIGHTS.copy()
        self.mvp_threshold = mvp_threshold
        self.scale_max = scale_max

        total = sum(self.weights.values())
        if abs(total - 1.0) > 0.01:
            raise ValueError(f"Weights must sum to 1.0, got {total:.3f}")

    def score_tasks(self, tasks: list[Task]) -> list[Task]:
        """
        Score and rank all tasks, updating them in-place.

        Args:
            tasks: List of tasks to score

        Returns:
            Tasks sorted by priority score (highest first)
        """
        if not tasks:
            return tasks

        dep_graph = self._build_dependency_graph(tasks)
        downstream_counts = self._compute_downstream_counts(dep_graph, tasks)

        for task in tasks:
            impact = self._calculate_impact(task)
            urgency = self._calculate_urgency(task)
            complexity_inv = self._calculate_complexity_inverse(task)
            dep_weight = self._calculate_dependency_weight(task, downstream_counts)

            total = (
                impact * self.weights["impact"]
                + urgency * self.weights["urgency"]
                + complexity_inv * self.weights["complexity_inverse"]
                + dep_weight * self.weights["dependency_weight"]
            )

            task.priority = PriorityScore(
                impact=round(impact, 1),
                urgency=round(urgency, 1),
                complexity_inverse=round(complexity_inv, 1),
                dependency_weight=round(dep_weight, 1),
                total=round(total, 1),
            )

            if total >= self.mvp_threshold:
                task.scope = ScopeTag.MVP
            elif total >= self.mvp_threshold * 0.6:
                task.scope = ScopeTag.FULL
            else:
                task.scope = ScopeTag.NICE_TO_HAVE

        tasks.sort(key=lambda t: t.priority.total if t.priority else 0, reverse=True)
        return tasks

  
  

    def _calculate_impact(self, task: Task) -> float:
        """
        Calculate business/user impact score.

        Heuristics:
            - Production-level plans get an extreme base boost
            - Keywords ensure tasks stay in the 8,500-10,000 range
        """
        base = 7200.0  # Calibrated from 8200
        title = task.title.lower()
        desc = task.description.lower()
        combined = f"{title} {desc}"

        high_impact_words = [
            "core", "main", "primary", "critical", "essential", "foundation",
            "api", "integration", "authentication", "data", "database",
            "security", "architecture", "deployment", "auth", "backend",
            "logic", "schema", "infrastructure", "setup", "config", "init",
        ]
        medium_impact_words = [
            "feature", "implement", "build", "create", "service", "system",
            "frontend", "ui", "ux", "component", "route", "design", "layout",
        ]

        for word in high_impact_words:
            if word in combined:
                base += 600  # More predictable scaling

        for word in medium_impact_words:
            if word in combined:
                base += 300

        if task.scope == ScopeTag.MVP:
            base += 500

        return max(1, min(self.scale_max, base))

    def _calculate_urgency(self, task: Task) -> float:
        """
        Calculate time-sensitivity score.
        """
        base = 7000.0  # Calibrated from 8000
        title = task.title.lower()
        desc = task.description.lower()
        combined = f"{title} {desc}"

        if not task.dependencies:
            base += 800

        effort_urgency = {
            EffortLevel.TRIVIAL: 1000,
            EffortLevel.SMALL: 800,
            EffortLevel.MEDIUM: 400,
            EffortLevel.LARGE: 0,
            EffortLevel.EPIC: -500,
        }
        base += effort_urgency.get(task.effort, 0)

        urgent_words = ["setup", "config", "init", "foundation", "infrastructure", "auth", "core"]
        for word in urgent_words:
            if word in combined:
                base += 300

        return max(1, min(self.scale_max, base))

    def _calculate_complexity_inverse(self, task: Task) -> float:
        """
        Calculate inverse complexity score (simpler = higher priority for quick wins).

        Lower effort = higher score, encouraging "easy win" prioritization.
        """
        complexity = self.EFFORT_COMPLEXITY.get(task.effort, 0.5)
        inverse_score = (1.0 - complexity) * self.scale_max
        return max(1, min(self.scale_max, inverse_score))

    def _calculate_dependency_weight(
        self, task: Task, downstream_counts: dict[str, int]
    ) -> float:
        """
        Calculate dependency-based priority.

        Tasks that unblock the most other tasks get higher scores.
        """
        downstream = downstream_counts.get(task.id, 0)
        total_tasks = max(len(downstream_counts), 1)

        ratio = downstream / total_tasks
        return ratio * self.scale_max

  
  

    def _build_dependency_graph(self, tasks: list[Task]) -> nx.DiGraph:
        """Build a directed acyclic graph of task dependencies."""
        graph = nx.DiGraph()

        task_ids = {t.id for t in tasks}
        for task in tasks:
            graph.add_node(task.id)

        for task in tasks:
            for dep_id in task.dependencies:
                if dep_id in task_ids:
                    graph.add_edge(dep_id, task.id)

        return graph

    def _compute_downstream_counts(
        self, graph: nx.DiGraph, tasks: list[Task]
    ) -> dict[str, int]:
        """
        For each task, count how many tasks transitively depend on it.
        """
        counts: dict[str, int] = {}

        for task in tasks:
            try:
                descendants = nx.descendants(graph, task.id)
                counts[task.id] = len(descendants)
            except nx.NetworkXError:
                counts[task.id] = 0

        return counts

    def get_critical_path(self, tasks: list[Task]) -> list[str]:
        """
        Find the critical path — the longest chain of dependent tasks.

        Returns:
            List of task IDs forming the critical path
        """
        graph = self._build_dependency_graph(tasks)

        try:
            return nx.dag_longest_path(graph)
        except nx.NetworkXUnfeasible:
            return []

    def get_pareto_tasks(self, tasks: list[Task], top_percent: float = 0.2) -> list[Task]:
        """
        Get the Pareto-optimal tasks (top 20% delivering ~80% value).

        Args:
            tasks: Scored and sorted tasks
            top_percent: Fraction to include (default 0.2 = top 20%)

        Returns:
            Top tasks by priority score
        """
        scored = [t for t in tasks if t.priority is not None]
        scored.sort(key=lambda t: t.priority.total, reverse=True)

        count = max(1, int(len(scored) * top_percent))
        return scored[:count]

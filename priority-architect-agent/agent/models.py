"""
Data Models for Priority Architect Agent.

All structured data flows through Pydantic models for type safety,
validation, and clean serialization. These models form the contract
between all agent modules.
"""

from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


# =============================================================================
# =============================================================================

class DomainType(str, Enum):
    """Classification of problem domains."""
    FINTECH = "fintech"
    SAAS = "saas"
    ECOMMERCE = "ecommerce"
    DEVTOOLS = "devtools"
    AI_ML = "ai_ml"
    ANALYTICS = "analytics"
    MARKETING = "marketing"
    INFRASTRUCTURE = "infrastructure"
    PORTFOLIO = "portfolio"
    OTHER = "other"


class TaskStatus(str, Enum):
    """Lifecycle status of a task."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    BLOCKED = "blocked"


class ScopeTag(str, Enum):
    """Whether a task is required for MVP or deferred to full scope."""
    MVP = "mvp"
    FULL = "full"
    NICE_TO_HAVE = "nice_to_have"


class EffortLevel(str, Enum):
    """Estimated development effort."""
    TRIVIAL = "trivial"     
    SMALL = "small"         
    MEDIUM = "medium"       
    LARGE = "large"         
    EPIC = "epic"           


# =============================================================================
# =============================================================================

class Problem(BaseModel):
    """Raw problem input from the user."""
    title: str = Field(description="Short problem title")
    description: str = Field(description="Full problem description text")
    domain: Optional[DomainType] = Field(default=None, description="Auto-detected or specified domain")


class Constraint(BaseModel):
    """A constraint or limitation of the problem."""
    description: str
    severity: str = Field(default="medium", description="low, medium, high")


class SuccessCriterion(BaseModel):
    """A measurable criterion for success."""
    description: str
    measurable: bool = Field(default=True)


class AnalysisResult(BaseModel):
    """Output of the Problem Analyzer module."""
    core_problem: str = Field(description="Distilled one-line problem statement")
    objectives: list[str] = Field(default_factory=list, description="Key goals to achieve")
    stakeholders: list[str] = Field(default_factory=list, description="Users and affected parties")
    constraints: list[Constraint] = Field(default_factory=list)
    success_criteria: list[SuccessCriterion] = Field(default_factory=list)
    domain: DomainType = Field(default=DomainType.OTHER)
    assumptions: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)


class PriorityScore(BaseModel):
    """Priority score breakdown for a single task."""
    impact: float = Field(ge=0, le=10000, description="Business/user impact score")
    urgency: float = Field(ge=0, le=10000, description="Time-sensitivity score")
    complexity_inverse: float = Field(ge=0, le=10000, description="Simpler = higher score")
    dependency_weight: float = Field(ge=0, le=10000, description="Unblocking potential score")
    total: float = Field(ge=0, le=10000, description="Weighted composite score")

    def to_dict(self) -> dict:
        return {
            "impact": round(self.impact),
            "urgency": round(self.urgency),
            "complexity_inverse": round(self.complexity_inverse),
            "dependency_weight": round(self.dependency_weight),
            "total": round(self.total),
        }


class Task(BaseModel):
    """A single actionable task derived from problem analysis."""
    id: str = Field(description="Unique task identifier, e.g., T001")
    title: str = Field(description="Short task title")
    description: str = Field(description="Detailed task description")
    effort: EffortLevel = Field(default=EffortLevel.MEDIUM)
    scope: ScopeTag = Field(default=ScopeTag.MVP)
    dependencies: list[str] = Field(default_factory=list, description="IDs of tasks this depends on")
    status: TaskStatus = Field(default=TaskStatus.PENDING)
    priority: Optional[PriorityScore] = Field(default=None)

    @property
    def is_mvp(self) -> bool:
        return self.scope == ScopeTag.MVP

    @property
    def is_blocked(self) -> bool:
        return self.status == TaskStatus.BLOCKED


class Phase(BaseModel):
    """A development phase/sprint grouping of tasks."""
    phase_number: int
    name: str
    description: str
    task_ids: list[str] = Field(default_factory=list)
    estimated_duration: str = Field(default="1-2 days")


class ExecutionPrompt(BaseModel):
    """AI-ready prompt generated for a specific task."""
    task_id: str
    task_title: str
    prompt: str = Field(description="The actual prompt for Cursor/Claude")
    context: str = Field(default="", description="Background context for the AI")
    acceptance_criteria: list[str] = Field(default_factory=list)
    priority_score: int = Field(default=0)


class ExecutionPlan(BaseModel):
    """Complete execution plan — the final output of the pipeline."""
    problem: Problem
    analysis: AnalysisResult
    tasks: list[Task] = Field(default_factory=list)
    phases: list[Phase] = Field(default_factory=list)
    prompts: list[ExecutionPrompt] = Field(default_factory=list)
    mvp_tasks: list[str] = Field(default_factory=list, description="Task IDs for MVP")
    total_score: float = Field(default=0, description="Aggregate quality score")

    @property
    def task_count(self) -> int:
        return len(self.tasks)

    @property
    def mvp_task_count(self) -> int:
        return len(self.mvp_tasks)

    def get_task(self, task_id: str) -> Optional[Task]:
        for task in self.tasks:
            if task.id == task_id:
                return task
        return None

    def ranked_tasks(self) -> list[Task]:
        """Return tasks sorted by priority score (highest first)."""
        return sorted(
            self.tasks,
            key=lambda t: t.priority.total if t.priority else 0,
            reverse=True,
        )

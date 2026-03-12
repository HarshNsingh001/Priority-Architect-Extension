"""
Priority Architect Agent
========================
AI agent that converts messy real-world problems into structured,
prioritized execution plans for AI-driven development.

Modules:
    - analyzer: Problem analysis and decomposition
    - priority_engine: Task priority scoring (1-10000 scale)
    - planner: Structured task planning with dependency management
    - executor: AI-ready execution prompt generation
    - orchestrator: Multi-agent pipeline orchestration
    - visualizer: Dependency graphs, heatmaps, and Mermaid diagrams
    - report_generator: Professional markdown report generation
"""

from agent.models import (
    Problem,
    Task,
    PriorityScore,
    AnalysisResult,
    ExecutionPlan,
    ExecutionPrompt,
    Phase,
)
from agent.analyzer import ProblemAnalyzer
from agent.priority_engine import PriorityEngine
from agent.planner import TaskPlanner
from agent.executor import ExecutionPromptGenerator
from agent.orchestrator import Orchestrator
from agent.visualizer import PlanVisualizer
from agent.report_generator import ReportGenerator

__version__ = "1.0.0"
__author__ = "Harsh Singh"

__all__ = [
    "Problem",
    "Task",
    "PriorityScore",
    "AnalysisResult",
    "ExecutionPlan",
    "ExecutionPrompt",
    "Phase",
    "ProblemAnalyzer",
    "PriorityEngine",
    "TaskPlanner",
    "ExecutionPromptGenerator",
    "Orchestrator",
    "PlanVisualizer",
    "ReportGenerator",
]

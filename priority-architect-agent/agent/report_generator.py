"""
Markdown Report Generator
=========================
Generates comprehensive, professional markdown reports from ExecutionPlans.

Reports include:
  - Executive summary
  - Problem analysis
  - Priority ranking table
  - Dependency flow diagram (Mermaid)
  - Execution roadmap
  - AI-ready prompts
  - Performance analytics

Output is a standalone .md file ready for GitHub or documentation.
"""

from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

from agent.models import ExecutionPlan
from agent.visualizer import PlanVisualizer


class ReportGenerator:
    """
    Generates polished markdown reports from execution plans.

    Usage:
        generator = ReportGenerator()
        markdown = generator.generate(plan)
        generator.save(plan, "output/report.md")
    """

    def __init__(self):
        self.visualizer = PlanVisualizer()

    def generate(self, plan: ExecutionPlan, include_prompts: bool = True) -> str:
        """
        Generate a complete markdown report.

        Args:
            plan: The execution plan to report on
            include_prompts: Whether to include AI execution prompts

        Returns:
            Complete markdown string
        """
        sections = [
            self._header(plan),
            self._executive_summary(plan),
            self._problem_analysis(plan),
            self._priority_table(plan),
            self._dependency_diagram(plan),
            self._execution_roadmap(plan),
            self._analytics(plan),
        ]

        if include_prompts:
            sections.append(self._execution_prompts(plan))

        sections.append(self._footer())

        return "\n\n".join(sections)

    def save(
        self,
        plan: ExecutionPlan,
        output_path: str,
        include_prompts: bool = True,
    ) -> str:
        """
        Generate and save the report to a file.

        Args:
            plan: The execution plan
            output_path: Path to save the markdown file
            include_prompts: Whether to include prompts

        Returns:
            Absolute path of saved file
        """
        content = self.generate(plan, include_prompts)

        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

        return str(path.resolve())

  
  

    def _header(self, plan: ExecutionPlan) -> str:
        """Generate report header."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return f"""#  Priority Architect Report

> **Problem:** {plan.problem.title}
> **Generated:** {timestamp}
> **Agent Version:** 1.0.0

---"""

    def _executive_summary(self, plan: ExecutionPlan) -> str:
        """Generate executive summary."""
        stats = self.visualizer.generate_stats_summary(plan)

        return f"""##  Executive Summary

| Metric | Value |
|--------|-------|
| Total Tasks | **{stats.get('total_tasks', 0)}** |
| MVP Tasks | **{stats.get('mvp_tasks', 0)}** ({stats.get('mvp_to_full_ratio', 0)}%) |
| Estimated Hours (MVP) | **{stats.get('mvp_estimated_hours', 0)}h** |
| Estimated Hours (Full) | **{stats.get('total_estimated_hours', 0)}h** |
| Development Phases | **{stats.get('phases', 0)}** |
| Avg Priority Score | **{stats.get('avg_score', 0)}/10,000** |
| Plan Quality Score | **{int(plan.total_score)}/10,000** |"""

    def _problem_analysis(self, plan: ExecutionPlan) -> str:
        """Generate problem analysis section."""
        analysis = plan.analysis

        lines = [
            "##  Problem Analysis",
            "",
            f"**Core Problem:** {analysis.core_problem}",
            f"**Domain:** `{analysis.domain.value}`",
            "",
        ]

        if analysis.objectives:
            lines.append("### Objectives")
            for i, obj in enumerate(analysis.objectives, 1):
                lines.append(f"{i}. {obj}")
            lines.append("")

        if analysis.constraints:
            lines.append("### Constraints")
            for c in analysis.constraints:
                icon = "" if c.severity == "high" else (
                    "" if c.severity == "medium" else ""
                )
                lines.append(f"- {icon} {c.description} *({c.severity})*")
            lines.append("")

        if analysis.risks:
            lines.append("### Risks")
            for risk in analysis.risks:
                lines.append(f"-  {risk}")
            lines.append("")

        if analysis.stakeholders:
            lines.append(
                f"### Stakeholders\n{', '.join(analysis.stakeholders)}"
            )

        return "\n".join(lines)

    def _priority_table(self, plan: ExecutionPlan) -> str:
        """Generate priority ranking table."""
        lines = [
            "##  Task Priority Ranking",
            "",
            "| Rank | ID | Task | Impact | Urgency | Simplicity | Unblocking | **TOTAL** | Scope | Effort |",
            "|:----:|:--:|------|-------:|--------:|-----------:|-----------:|----------:|:-----:|:------:|",
        ]

        for rank, task in enumerate(plan.ranked_tasks(), 1):
            p = task.priority
            if not p:
                continue

            score = int(p.total)
            icon = "" if score >= 8000 else (
                "" if score >= 6000 else ""
            )

            scope_badge = {
                "mvp": " MVP",
                "full": " Full",
                "nice_to_have": " Extra",
            }

            lines.append(
                f"| {icon} #{rank} | {task.id} | {task.title} | "
                f"{int(p.impact)} | {int(p.urgency)} | "
                f"{int(p.complexity_inverse)} | "
                f"{int(p.dependency_weight)} | "
                f"**{score}** | "
                f"{scope_badge.get(task.scope.value, task.scope.value)} | "
                f"{task.effort.value} |"
            )

        return "\n".join(lines)

    def _dependency_diagram(self, plan: ExecutionPlan) -> str:
        """Generate dependency diagram using Mermaid."""
        mermaid = self.visualizer.generate_mermaid_flowchart(plan)

        return f"""##  Dependency Flow

```mermaid
{mermaid}
```"""

    def _execution_roadmap(self, plan: ExecutionPlan) -> str:
        """Generate execution roadmap."""
        lines = [
            "##  Execution Roadmap",
            "",
        ]

        for phase in plan.phases:
            lines.append(
                f"### Phase {phase.phase_number}: {phase.name} "
                f"*({phase.estimated_duration})*"
            )
            lines.append(f"> {phase.description}")
            lines.append("")

            for tid in phase.task_ids:
                task = plan.get_task(tid)
                if task:
                    score = int(task.priority.total) if task.priority else 0
                    check = "" if task.scope.value == "mvp" else ""
                    lines.append(
                        f"- {check} **{tid}** {task.title} "
                        f"(Score: {score} | Effort: {task.effort.value})"
                    )
                    if task.dependencies:
                        deps = ", ".join(task.dependencies)
                        lines.append(f"  - *Depends on: {deps}*")

            lines.append("")

        return "\n".join(lines)

    def _analytics(self, plan: ExecutionPlan) -> str:
        """Generate analytics section."""
        stats = self.visualizer.generate_stats_summary(plan)
        gantt = self.visualizer.generate_mermaid_gantt(plan)

        return f"""##  Analytics


| Metric | Value |
|--------|------:|
| Highest Score | {stats.get('max_score', 0)} |
| Lowest Score | {stats.get('min_score', 0)} |
| Average Score | {stats.get('avg_score', 0)} |
| Score Spread | {stats.get('score_spread', 0)} |


```mermaid
{gantt}
```"""

    def _execution_prompts(self, plan: ExecutionPlan) -> str:
        """Generate execution prompts section."""
        lines = [
            "##  AI Execution Prompts",
            "",
            "These prompts are optimized for Cursor / Claude. "
            "Copy and paste directly into your AI coding assistant.",
            "",
        ]

        for prompt in plan.prompts:
            score = prompt.priority_score
            border = "" if score >= 8000 else "" if score >= 6000 else ""

            lines.append(f"### {border} {prompt.task_id}: {prompt.task_title}")
            lines.append(f"**Priority:** {score}/10,000\n")
            lines.append("<details>")
            lines.append(f"<summary>Click to expand prompt</summary>\n")
            lines.append(prompt.prompt)
            lines.append("\n</details>\n")

        return "\n".join(lines)

    def _footer(self) -> str:
        """Generate report footer."""
        return """---

*Generated by [Priority Architect Agent](https://github.com/) v1.0.0*
*Powered by AI-first engineering principles*"""

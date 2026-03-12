"""
Visualization Module
====================
Generates visual representations of the execution plan:
  - Dependency graph as Mermaid diagram
  - Priority heatmap as ASCII art
  - Timeline visualization

These visualizations can be embedded in markdown reports
and displayed in the terminal.
"""

from __future__ import annotations

from agent.models import ExecutionPlan, Phase, Task


class PlanVisualizer:
    """
    Generates rich visualizations from an ExecutionPlan.

    Outputs:
      - Mermaid flowchart diagrams (for GitHub README / Markdown)
      - ASCII dependency trees (for terminal)
      - Priority heatmaps
    """

    PRIORITY_COLORS = {
        "critical": "#ff4444", 
        "high": "#ff8c00",     
        "medium": "#ffd700",   
        "low": "#90ee90",      
        "minimal": "#87ceeb",  
    }

    @staticmethod
    def _priority_level(score: float) -> str:
        """Classify a score into a priority level."""
        if score >= 8000:
            return "critical"
        elif score >= 6000:
            return "high"
        elif score >= 4000:
            return "medium"
        elif score >= 2000:
            return "low"
        return "minimal"

    def generate_mermaid_flowchart(self, plan: ExecutionPlan) -> str:
        """
        Generate a Mermaid flowchart showing task dependencies and priorities.

        Output can be embedded in Markdown:
            ```mermaid
            <output>
            ```
        """
        lines = [
            "graph TD",
            "    %% Priority Architect - Task Dependency Graph",
            "",
        ]

        lines.append("    %% Style classes for priority levels")
        lines.append("    classDef critical fill:#ff4444,stroke:#cc0000,color:#fff")
        lines.append("    classDef high fill:#ff8c00,stroke:#cc6600,color:#fff")
        lines.append("    classDef medium fill:#ffd700,stroke:#ccaa00,color:#000")
        lines.append("    classDef low fill:#90ee90,stroke:#228b22,color:#000")
        lines.append("    classDef minimal fill:#87ceeb,stroke:#4682b4,color:#000")
        lines.append("")

        for task in plan.tasks:
            score = int(task.priority.total) if task.priority else 0
            level = self._priority_level(score)
            label = f"{task.id}: {task.title}\\n[{score}]"
            label = label.replace('"', '\\"')
            lines.append(f'    {task.id}["{label}"]')
            lines.append(f"    class {task.id} {level}")

        lines.append("")

        for task in plan.tasks:
            for dep_id in task.dependencies:
                dep_task = plan.get_task(dep_id)
                if dep_task:
                    lines.append(f"    {dep_id} --> {task.id}")

        lines.append("")

        for phase in plan.phases:
            lines.append(
                f"    subgraph Phase{phase.phase_number}"
                f'["{phase.name} ({phase.estimated_duration})"]'
            )
            for tid in phase.task_ids:
                lines.append(f"        {tid}")
            lines.append("    end")
            lines.append("")

        return "\n".join(lines)

    def generate_mermaid_gantt(self, plan: ExecutionPlan) -> str:
        """
        Generate a Mermaid Gantt chart showing execution timeline.
        """
        lines = [
            "gantt",
            "    title Priority Architect - Execution Timeline",
            "    dateFormat  YYYY-MM-DD",
            "    axisFormat %d %b",
            "",
        ]

        effort_days = {
            "trivial": "1d",
            "small": "2d",
            "medium": "3d",
            "large": "5d",
            "epic": "8d",
        }

        for phase in plan.phases:
            lines.append(f"    section {phase.name}")
            for tid in phase.task_ids:
                task = plan.get_task(tid)
                if task:
                    duration = effort_days.get(task.effort.value, "3d")
                    scope_tag = "crit, " if task.scope.value == "mvp" else ""
                    deps = ", ".join(task.dependencies) if task.dependencies else ""
                    after = f"after {deps}, " if deps else ""
                    lines.append(
                        f"    {task.title} :{scope_tag}{after}{tid}, {duration}"
                    )

        return "\n".join(lines)

    def generate_priority_heatmap(self, plan: ExecutionPlan) -> str:
        """
        Generate an ASCII priority heatmap for terminal display.

        Uses block characters to visualize relative priority scores.
        """
        if not plan.tasks:
            return "No tasks to visualize."

        max_score = max(
            (t.priority.total for t in plan.tasks if t.priority),
            default=10000,
        )
        bar_width = 40

        lines = [
            "╔══════════════════════════════════════════════════════════════╗",
            "║              PRIORITY HEATMAP                              ║",
            "╠══════════════════════════════════════════════════════════════╣",
        ]

        for task in plan.ranked_tasks():
            score = task.priority.total if task.priority else 0
            filled = int((score / max_score) * bar_width)
            empty = bar_width - filled

            level = self._priority_level(score)
            block = {"critical": "█", "high": "▓", "medium": "▒", "low": "░", "minimal": "·"}
            char = block.get(level, "▒")

            bar = char * filled + "·" * empty
            lines.append(
                f"║ {task.id} {task.title[:20]:<20s} │{bar}│ {int(score):>5} ║"
            )

        lines.append(
            "╚══════════════════════════════════════════════════════════════╝"
        )
        return "\n".join(lines)

    def generate_stats_summary(self, plan: ExecutionPlan) -> dict:
        """
        Generate statistical summary of the execution plan.

        Returns:
            Dictionary with plan analytics
        """
        tasks = plan.tasks
        scores = [t.priority.total for t in tasks if t.priority]

        if not scores:
            return {"error": "No scored tasks"}

        mvp_tasks = [t for t in tasks if t.scope.value == "mvp"]
        total_effort_map = {
            "trivial": 0.5, "small": 2, "medium": 8,
            "large": 24, "epic": 40,
        }
        total_hours = sum(
            total_effort_map.get(t.effort.value, 8) for t in tasks
        )
        mvp_hours = sum(
            total_effort_map.get(t.effort.value, 8) for t in mvp_tasks
        )

        return {
            "total_tasks": len(tasks),
            "mvp_tasks": len(mvp_tasks),
            "full_tasks": len([t for t in tasks if t.scope.value == "full"]),
            "nice_to_have_tasks": len(
                [t for t in tasks if t.scope.value == "nice_to_have"]
            ),
            "phases": len(plan.phases),
            "avg_score": round(sum(scores) / len(scores), 1),
            "max_score": round(max(scores), 1),
            "min_score": round(min(scores), 1),
            "score_spread": round(max(scores) - min(scores), 1),
            "total_estimated_hours": total_hours,
            "mvp_estimated_hours": mvp_hours,
            "mvp_to_full_ratio": (
                round(len(mvp_tasks) / len(tasks) * 100, 1) if tasks else 0
            ),
        }

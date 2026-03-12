"""
Priority Architect Agent — CLI Entry Point
===========================================
Interactive command-line interface with Rich terminal output.

Usage:
    python main.py --demo                  
    python main.py --demo --scenario 1     
    python main.py --problem "Build a ..." 
    python main.py --file problem.txt      
    python main.py --help                  
"""

from __future__ import annotations

import json
import sys
import os
from pathlib import Path
from typing import Optional

import click
from dotenv import load_dotenv
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.prompt import Confirm, Prompt
from rich.table import Table
from rich.tree import Tree
from rich import box

from agent.models import ExecutionPlan, Problem
from agent.orchestrator import DEMO_SCENARIOS, Orchestrator
from agent.report_generator import ReportGenerator
from agent.visualizer import PlanVisualizer

load_dotenv()

console = Console()


# =============================================================================
# =============================================================================

def render_banner():
    """Display the agent banner."""
    banner = """
╔═══════════════════════════════════════════════════════════════╗
║                                                               ║
║     PRIORITY ARCHITECT AGENT  v1.0.0                       ║
║                                                               ║
║   Messy Problem → Structured Priorities → AI Execution Plan   ║
║                                                               ║
║   Author: Harsh Singh | AI-First Engineering                  ║
║                                                               ║
╚═══════════════════════════════════════════════════════════════╝
"""
    console.print(banner, style="bold cyan")


def render_analysis(plan: ExecutionPlan):
    """Render the analysis results."""
    analysis = plan.analysis

    console.print("\n")
    console.print(Panel(
        f"[bold white]{analysis.core_problem}[/bold white]",
        title=" Problem Analysis",
        border_style="blue",
        padding=(1, 2),
    ))

    console.print(f"\n  [bold]Domain:[/bold] [cyan]{analysis.domain.value}[/cyan]")

    if analysis.objectives:
        console.print("\n  [bold]Objectives:[/bold]")
        for i, obj in enumerate(analysis.objectives, 1):
            console.print(f"    {i}. {obj}")

    if analysis.stakeholders:
        stakeholders_str = ", ".join(analysis.stakeholders)
        console.print(f"\n  [bold]Stakeholders:[/bold] {stakeholders_str}")

    if analysis.constraints:
        console.print("\n  [bold]Constraints:[/bold]")
        for c in analysis.constraints:
            severity_color = {"high": "red", "medium": "yellow", "low": "green"}.get(c.severity, "white")
            console.print(f"    • {c.description} [{severity_color}][{c.severity}][/{severity_color}]")

    if analysis.risks:
        console.print("\n  [bold yellow]Risks:[/bold yellow]")
        for risk in analysis.risks:
            console.print(f"     {risk}")


def render_priority_table(plan: ExecutionPlan):
    """Render the priority scoring table."""
    console.print("\n")

    table = Table(
        title=" Task Priority Ranking",
        box=box.ROUNDED,
        show_lines=True,
        title_style="bold magenta",
        header_style="bold white on dark_blue",
    )

    table.add_column("Rank", style="bold", justify="center", width=5)
    table.add_column("ID", style="cyan", width=5)
    table.add_column("Task", style="white", min_width=25)
    table.add_column("Impact", justify="right", width=7)
    table.add_column("Urgency", justify="right", width=8)
    table.add_column("Simple", justify="right", width=7)
    table.add_column("Unblock", justify="right", width=8)
    table.add_column("TOTAL", justify="right", style="bold", width=7)
    table.add_column("Scope", justify="center", width=8)
    table.add_column("Effort", justify="center", width=8)

    for rank, task in enumerate(plan.ranked_tasks(), 1):
        p = task.priority
        score = int(p.total) if p else 0

        if score >= 8000:
            score_str = f"[bold green]{score}[/bold green]"
        elif score >= 6000:
            score_str = f"[yellow]{score}[/yellow]"
        else:
            score_str = f"[dim]{score}[/dim]"

        scope_style = {
            "mvp": "[bold green]MVP[/bold green]",
            "full": "[yellow]FULL[/yellow]",
            "nice_to_have": "[dim]EXTRA[/dim]",
        }

        table.add_row(
            f"#{rank}",
            task.id,
            task.title[:40],
            str(int(p.impact)) if p else "—",
            str(int(p.urgency)) if p else "—",
            str(int(p.complexity_inverse)) if p else "—",
            str(int(p.dependency_weight)) if p else "—",
            score_str,
            scope_style.get(task.scope.value, task.scope.value),
            task.effort.value,
        )

    console.print(table)


def render_phases(plan: ExecutionPlan):
    """Render the execution phases as a tree."""
    console.print("\n")
    tree = Tree(" [bold]Execution Roadmap[/bold]", guide_style="cyan")

    for phase in plan.phases:
        phase_node = tree.add(
            f"[bold yellow]Phase {phase.phase_number}:[/bold yellow] "
            f"{phase.name} [dim]({phase.estimated_duration})[/dim]"
        )
        phase_node.add(f"[dim italic]{phase.description}[/dim italic]")

        for tid in phase.task_ids:
            task = plan.get_task(tid)
            if task:
                score = int(task.priority.total) if task.priority else 0
                phase_node.add(
                    f"[cyan]{tid}[/cyan] {task.title} "
                    f"[dim](score: {score})[/dim]"
                )

    console.print(tree)


def render_prompts(plan: ExecutionPlan, show_all: bool = False):
    """Render execution prompts."""
    console.print("\n")
    console.print("[bold magenta] AI Execution Prompts[/bold magenta]\n")

    prompts_to_show = plan.prompts if show_all else plan.prompts[:3]

    for prompt in prompts_to_show:
        console.print(Panel(
            Markdown(prompt.prompt),
            title=f"[cyan]{prompt.task_id}[/cyan] — {prompt.task_title}",
            subtitle=f"Priority: {prompt.priority_score}/10000",
            border_style="green" if prompt.priority_score >= 8000 else "yellow",
            padding=(1, 2),
        ))

    remaining = len(plan.prompts) - len(prompts_to_show)
    if remaining > 0:
        console.print(f"  [dim]... and {remaining} more prompts (use --verbose to see all)[/dim]\n")


def render_summary(plan: ExecutionPlan, metrics: dict):
    """Render the execution summary."""
    console.print("\n")

    summary_table = Table(
        title=" Execution Summary",
        box=box.SIMPLE_HEAVY,
        show_lines=False,
        title_style="bold",
    )

    summary_table.add_column("Metric", style="bold")
    summary_table.add_column("Value", justify="right")

    summary_table.add_row("Total Tasks", str(plan.task_count))
    summary_table.add_row("MVP Tasks", f"[green]{plan.mvp_task_count}[/green]")
    summary_table.add_row("Phases", str(len(plan.phases)))
    summary_table.add_row("Prompts Generated", str(len(plan.prompts)))
    summary_table.add_row("Aggregate Score", f"[bold cyan]{int(plan.total_score)}/10000[/bold cyan]")

    total_time = metrics.get("total_time_seconds", 0)
    summary_table.add_row("Pipeline Time", f"{total_time:.3f}s")

    console.print(summary_table)


def export_json(plan: ExecutionPlan, output_path: str):
    """Export the execution plan as JSON."""
    data = {
        "problem": plan.problem.model_dump(),
        "analysis": plan.analysis.model_dump(),
        "tasks": [t.model_dump() for t in plan.tasks],
        "phases": [p.model_dump() for p in plan.phases],
        "prompts": [p.model_dump() for p in plan.prompts],
        "mvp_tasks": plan.mvp_tasks,
        "total_score": plan.total_score,
    }

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, default=str)

    console.print(f"\n  [green][/green] Plan exported to [bold]{output_path}[/bold]")


# =============================================================================
# =============================================================================

@click.command()
@click.option("--demo", is_flag=True, help="Run built-in demo scenarios (no API key needed)")
@click.option("--scenario", type=int, default=0, help="Run specific demo scenario (1, 2, or 3)")
@click.option("--problem", type=str, default=None, help="Problem description text")
@click.option("--title", type=str, default=None, help="Problem title (used with --problem)")
@click.option("--file", "input_file", type=click.Path(exists=True), default=None, help="Load problem from file")
@click.option("--output", type=click.Path(), default=None, help="Export plan as JSON to this path")
@click.option("--report", type=click.Path(), default=None, help="Generate professional Markdown report to this path")
@click.option("--llm", is_flag=True, help="Enable LLM mode (requires API key in .env)")
@click.option("--verbose", is_flag=True, help="Show all prompts and details")
def main(
    demo: bool,
    scenario: int,
    problem: str | None,
    title: str | None,
    input_file: str | None,
    output: str | None,
    report: str | None,
    llm: bool,
    verbose: bool,
):
    """
     Priority Architect Agent — Transform messy problems into AI-ready execution plans.
    """
    if not output:
        render_banner()

    use_llm = llm and os.getenv("OPENAI_API_KEY", "your-api-key-here") != "your-api-key-here"

    if not output:
        if use_llm:
            console.print("  [green][/green] LLM mode enabled\n")
        else:
            console.print("  [yellow][/yellow] Demo mode (rule-based analysis, no API key needed)\n")

    problems: list[Problem] = []

    if demo:
        if 1 <= scenario <= len(DEMO_SCENARIOS):
            problems = [DEMO_SCENARIOS[scenario - 1]]
        else:
            problems = DEMO_SCENARIOS
    elif problem:
        problems = [Problem(
            title=title or "Custom Problem",
            description=problem,
        )]
    elif input_file:
        text = Path(input_file).read_text(encoding="utf-8")
        problems = [Problem(
            title=title or Path(input_file).stem.replace("_", " ").title(),
            description=text,
        )]
    else:
        console.print("[red]Error:[/red] Provide --demo, --problem, or --file\n")
        console.print("Usage examples:")
        console.print('  priority-architect --demo')
        console.print('  priority-architect --demo --scenario 1')
        console.print('  priority-architect --problem "Build a crypto trading bot" --report output.md')
        console.print('  priority-architect --file my_problem.txt')
        sys.exit(1)

    orchestrator = Orchestrator(use_llm=use_llm)
    report_gen = ReportGenerator()

    for i, prob in enumerate(problems):
        if not output and len(problems) > 1:
            console.rule(f"[bold cyan]Scenario {i + 1}: {prob.title}[/bold cyan]")

        if not output:
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
            ) as progress:
                task = progress.add_task("Running pipeline...", total=None)
                progress.update(task, description="[cyan]Analyzing problem...[/cyan]")
                plan = orchestrator.run(prob)
                progress.update(task, description="[green]Pipeline complete![/green]")
        else:
            plan = orchestrator.run(prob)

        if output:
            out_path = output if len(problems) == 1 else f"{output.rsplit('.', 1)[0]}_{i+1}.json"
            export_json(plan, out_path)
            continue # Skip rendering UI to terminal if outputting JSON for the extension

        render_analysis(plan)
        render_priority_table(plan)
        render_phases(plan)
        render_prompts(plan, show_all=verbose)
        render_summary(plan, orchestrator.metrics.to_dict())

        if report:
            rep_path = report if len(problems) == 1 else f"{report.rsplit('.', 1)[0]}_{i+1}.md"
            saved_path = report_gen.save(plan, rep_path, include_prompts=True)
            console.print(f"\n  [green][/green] Markdown report compiled to [bold]{saved_path}[/bold]")

        console.print()

    if not output:
        console.print(Panel(
            "[bold green]Pipeline complete![/bold green]\n\n"
            "Your prioritized execution plan is ready. "
            "Use the generated prompts directly in Cursor to start building.\n\n"
            "[dim]Tip: Use --llm flag with an API key for deeper AI-powered analysis.[/dim]",
            title=" Done",
            border_style="green",
        ))


if __name__ == "__main__":
    main()

"""
Execution Prompt Generator
==========================
Generates AI-ready prompts optimized for Cursor / Claude execution.

Each task gets a structured prompt that includes:
  - Clear objective
  - Technical context
  - Acceptance criteria
  - Constraints and guidelines
"""

from __future__ import annotations

import os
import json
import re
from typing import Optional

from agent.models import (
    AnalysisResult,
    ExecutionPrompt,
    Task,
)


class ExecutionPromptGenerator:
    """
    Converts prioritized tasks into structured prompts for AI coding assistants.

    Each generated prompt is designed to be directly usable in Cursor,
    Claude, or any LLM-powered development tool.
    """

    CURSOR_TEMPLATE = """## Task: {title}
**Priority Score:** {score}/10000 | **Effort:** {effort} | **Scope:** {scope}

{description}

{context}

{requirements}

{acceptance_criteria}

{constraints}

- Follow existing project patterns and conventions
- Write clean, well-documented code with type hints
- Include error handling for edge cases
- Keep it simple — MVP first, optimize later
"""

    def __init__(
        self,
        style: str = "cursor",
        include_context: bool = True,
        include_acceptance: bool = True,
        use_llm: bool = False,
        api_key: Optional[str] = None,
    ):
        self.style = style
        self.include_context = include_context
        self.include_acceptance = include_acceptance
        self.use_llm = use_llm
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")

        if self.use_llm and (not self.api_key or self.api_key == "your-api-key-here"):
            self.use_llm = False

    def generate_prompts(
        self,
        tasks: list[Task],
        analysis: AnalysisResult,
    ) -> list[ExecutionPrompt]:
        """
        Generate execution prompts for all tasks.

        Args:
            tasks: Prioritized task list
            analysis: Problem analysis for context

        Returns:
            List of ExecutionPrompt objects
        """
        if self.use_llm:
            return self._generate_with_llm(tasks, analysis)
        return self._generate_rule_based(tasks, analysis)

  
  

    def _generate_rule_based(
        self,
        tasks: list[Task],
        analysis: AnalysisResult,
    ) -> list[ExecutionPrompt]:
        """Generate prompts using templates and heuristics."""
        prompts = []

        for task in tasks:
            context = self._build_context(task, analysis)
            requirements = self._derive_requirements(task, analysis)
            criteria = self._derive_acceptance_criteria(task)
            constraints = self._derive_constraints(task, analysis)

            prompt_text = self.CURSOR_TEMPLATE.format(
                title=task.title,
                score=int(task.priority.total) if task.priority else 0,
                effort=task.effort.value,
                scope=task.scope.value,
                description=task.description,
                context=context,
                requirements=requirements,
                acceptance_criteria=criteria,
                constraints=constraints,
            )

            prompts.append(ExecutionPrompt(
                task_id=task.id,
                task_title=task.title,
                prompt=prompt_text.strip(),
                context=context,
                acceptance_criteria=self._criteria_list(task),
                priority_score=int(task.priority.total) if task.priority else 0,
            ))

        return prompts

    def _build_context(self, task: Task, analysis: AnalysisResult) -> str:
        """Build contextual background for the task."""
        parts = [
            f"This task is part of a {analysis.domain.value} project.",
            f"Core problem: {analysis.core_problem}",
        ]

        if task.dependencies:
            deps_str = ", ".join(task.dependencies)
            parts.append(f"This task depends on: {deps_str} (ensure those are complete first).")

        if analysis.stakeholders:
            parts.append(f"Key stakeholders: {', '.join(analysis.stakeholders[:3])}.")

        return "\n".join(parts)

    def _derive_requirements(self, task: Task, analysis: AnalysisResult) -> str:
        """Derive specific requirements from the task and analysis."""
        reqs = []
        title_lower = task.title.lower()
        desc_lower = task.description.lower()
        combined = f"{title_lower} {desc_lower}"

        if any(w in combined for w in ["api", "client", "endpoint", "rest"]):
            reqs.extend([
                "- Implement proper error handling for API failures",
                "- Add rate limiting support",
                "- Use environment variables for API credentials",
                "- Include request/response logging",
            ])

        if any(w in combined for w in ["data", "database", "model", "schema"]):
            reqs.extend([
                "- Define clear data models with validation",
                "- Include database migration support",
                "- Handle data edge cases (null, empty, malformed)",
            ])

        if any(w in combined for w in ["real-time", "websocket", "stream", "live"]):
            reqs.extend([
                "- Implement reconnection logic for dropped connections",
                "- Add heartbeat/ping mechanism",
                "- Buffer messages during reconnection",
            ])

        if any(w in combined for w in ["dashboard", "ui", "interface", "display"]):
            reqs.extend([
                "- Responsive design that works on different screen sizes",
                "- Clean, intuitive layout",
                "- Loading states and error displays",
            ])

        if not reqs:
            reqs = [
                "- Follow project conventions and patterns",
                "- Write clean, maintainable code",
                "- Include inline documentation",
            ]

        return "\n".join(reqs)

    def _derive_acceptance_criteria(self, task: Task) -> str:
        """Generate acceptance criteria checklist."""
        criteria = self._criteria_list(task)
        return "\n".join(f"- [ ] {c}" for c in criteria)

    def _criteria_list(self, task: Task) -> list[str]:
        """Generate acceptance criteria as a list."""
        criteria = [
            f"{task.title} is implemented and functional",
            "Code passes linting and type checks",
            "Error handling covers common failure modes",
        ]

        if task.scope.value == "mvp":
            criteria.append("Meets minimum viable functionality")
        if task.effort in ("large", "epic"):
            criteria.append("Unit tests cover core logic")

        criteria.append("Code is documented with clear docstrings")
        return criteria

    def _derive_constraints(self, task: Task, analysis: AnalysisResult) -> str:
        """Extract relevant constraints for this task."""
        constraints = []

        for c in analysis.constraints:
            constraints.append(f"- {c.description} (severity: {c.severity})")

        if not constraints:
            constraints.append("- Follow standard engineering best practices")

        return "\n".join(constraints)

  
  

    def _generate_with_llm(
        self,
        tasks: list[Task],
        analysis: AnalysisResult,
    ) -> list[ExecutionPrompt]:
        """Use LLM to generate richer, more contextual prompts."""
        try:
            from openai import OpenAI

            client = OpenAI(
                api_key=self.api_key,
                base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
            )

            prompts = []

            for task in tasks:
                system_prompt = """You are a **world-class prompt engineer** who writes prompts that AI coding assistants (Cursor, Copilot, Windsurf) can execute perfectly on the first try.

Your generated prompt MUST be so specific that an AI coding assistant can implement the entire task without asking a single clarifying question.

PROMPT STRUCTURE (follow this EXACTLY):
1. **Objective** — One sentence stating exactly what to build
2. **Tech Stack** — Exact frameworks, libraries, and versions to use
3. **File Structure** — List the exact files to create/modify with their paths
4. **Step-by-Step Implementation** — Numbered steps with specific code patterns, function signatures, and data structures
5. **Acceptance Criteria** — Checkboxes with testable outcomes (e.g., "[ ] GET /api/todos returns 200 with JSON array")
6. **Edge Cases** — Specific edge cases to handle (e.g., "Handle empty todo title with 400 response")

CRITICAL RULES:
- NEVER write vague instructions like "implement the feature" or "follow best practices"
- ALWAYS specify exact file paths (e.g., `src/app/api/todos/route.ts`)
- ALWAYS mention specific npm packages with install commands (e.g., `npm install @dnd-kit/core @dnd-kit/sortable`)
- ALWAYS include example function signatures and type definitions
- ALWAYS include sample API request/response shapes
- The prompt should be 200-400 words — detailed but focused

Return the prompt as plain markdown text (no JSON wrapping, no code fences around the entire output)."""

                task_info = (
                    f"Task: {task.title}\n"
                    f"Description: {task.description}\n"
                    f"Effort: {task.effort.value}\n"
                    f"Domain: {analysis.domain.value}\n"
                    f"Core Problem: {analysis.core_problem}\n"
                    f"Dependencies: {', '.join(task.dependencies) if task.dependencies else 'None'}"
                )

                response = client.chat.completions.create(
                    model=os.getenv("OPENAI_MODEL", "gpt-4o"),
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": task_info},
                    ],
                    temperature=float(os.getenv("LLM_TEMPERATURE", "0.4")),
                    max_tokens=1500,
                )

                prompt_text = response.choices[0].message.content.strip()
                context = self._build_context(task, analysis)

                prompts.append(ExecutionPrompt(
                    task_id=task.id,
                    task_title=task.title,
                    prompt=prompt_text,
                    context=context,
                    acceptance_criteria=self._criteria_list(task),
                    priority_score=int(task.priority.total) if task.priority else 0,
                ))

            return prompts

        except Exception:
            return self._generate_rule_based(tasks, analysis)

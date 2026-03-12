"""
Task Planner Module
===================
Converts analyzed problem data into a structured task list with dependency
tracking, effort estimation, phase grouping, and MVP tagging.

Supports two modes:
  - LLM Mode: Uses AI to generate intelligent task breakdowns
  - Demo Mode: Rule-based task generation using domain templates
"""

from __future__ import annotations

import json
import os
import re
from typing import Optional

from agent.models import (
    AnalysisResult,
    DomainType,
    EffortLevel,
    Phase,
    Problem,
    ScopeTag,
    Task,
)


class TaskPlanner:
    """
    Generates a structured task list from a problem analysis.

    Creates tasks with:
      - Unique IDs and clear titles
      - Effort estimates
      - Dependency relationships
      - MVP vs Full scope tagging
      - Phase/sprint grouping
    """

    DOMAIN_TEMPLATES: dict[DomainType, list[dict]] = {
        DomainType.FINTECH: [
            {"title": "API Client Setup", "desc": "Create API client module with authentication and rate limiting", "effort": "small", "scope": "mvp", "deps": []},
            {"title": "Real-Time Data Stream", "desc": "Implement WebSocket connection for real-time price/data feeds", "effort": "medium", "scope": "mvp", "deps": ["T001"]},
            {"title": "Data Processing Pipeline", "desc": "Build data normalization and transformation layer", "effort": "medium", "scope": "mvp", "deps": ["T001"]},
            {"title": "Alert & Notification System", "desc": "Create configurable alert engine with threshold-based triggers", "effort": "medium", "scope": "mvp", "deps": ["T002", "T003"]},
            {"title": "Portfolio/Position Tracking", "desc": "Implement portfolio state management and P&L calculations", "effort": "large", "scope": "full", "deps": ["T003"]},
            {"title": "Dashboard Interface", "desc": "Build responsive dashboard with real-time charts and controls", "effort": "large", "scope": "full", "deps": ["T002", "T004"]},
            {"title": "Risk Management Module", "desc": "Implement position sizing, stop-loss, and risk metrics", "effort": "medium", "scope": "full", "deps": ["T005"]},
            {"title": "Backtesting Engine", "desc": "Build historical data analysis and strategy backtesting", "effort": "epic", "scope": "nice_to_have", "deps": ["T003", "T005"]},
        ],
        DomainType.SAAS: [
            {"title": "Authentication System", "desc": "Implement user authentication with JWT/OAuth2", "effort": "medium", "scope": "mvp", "deps": []},
            {"title": "Database Schema Design", "desc": "Design and implement core database models and migrations", "effort": "medium", "scope": "mvp", "deps": []},
            {"title": "Core API Layer", "desc": "Build RESTful API endpoints for primary resources", "effort": "medium", "scope": "mvp", "deps": ["T001", "T002"]},
            {"title": "Data Ingestion Pipeline", "desc": "Create pipeline for importing and processing user data", "effort": "large", "scope": "mvp", "deps": ["T002"]},
            {"title": "Analytics Engine", "desc": "Build aggregation and metrics computation layer", "effort": "large", "scope": "mvp", "deps": ["T004"]},
            {"title": "Dashboard & Visualization", "desc": "Create interactive dashboard with charts and filters", "effort": "large", "scope": "full", "deps": ["T005"]},
            {"title": "Multi-Tenant Support", "desc": "Implement org/team-based access control and data isolation", "effort": "large", "scope": "full", "deps": ["T001", "T003"]},
            {"title": "Export & Reporting", "desc": "Build report generation and data export functionality", "effort": "medium", "scope": "nice_to_have", "deps": ["T005"]},
        ],
        DomainType.MARKETING: [
            {"title": "SEO Data Collector", "desc": "Build web scraper and API integrations for SEO data collection", "effort": "medium", "scope": "mvp", "deps": []},
            {"title": "Keyword Research Engine", "desc": "Implement keyword analysis with volume, difficulty, and opportunity scoring", "effort": "large", "scope": "mvp", "deps": ["T001"]},
            {"title": "Content Analysis Module", "desc": "Build NLP-based content quality and optimization analyzer", "effort": "large", "scope": "mvp", "deps": ["T001"]},
            {"title": "Competitor Tracker", "desc": "Implement competitor monitoring and ranking comparison", "effort": "medium", "scope": "mvp", "deps": ["T001"]},
            {"title": "Backlink Analyzer", "desc": "Build backlink profile analysis and opportunity detection", "effort": "medium", "scope": "full", "deps": ["T001"]},
            {"title": "Report Generator", "desc": "Create automated SEO report generation with actionable insights", "effort": "medium", "scope": "full", "deps": ["T002", "T003", "T004"]},
            {"title": "Campaign Tracker", "desc": "Build campaign performance tracking and ROI analysis", "effort": "large", "scope": "nice_to_have", "deps": ["T006"]},
        ],
        DomainType.PORTFOLIO: [
            {"title": "Site Structure & Architecture", "desc": "Define sitemap, component hierarchy, and navigation flow", "effort": "small", "scope": "mvp", "deps": []},
            {"title": "Core UI Components", "desc": "Build hero, projects gallery, and about sections with glassmorphism design", "effort": "medium", "scope": "mvp", "deps": ["T001"]},
            {"title": "Responsive Layout Engine", "desc": "Implement CSS Grid logic for flawless mobile/desktop transitions", "effort": "medium", "scope": "mvp", "deps": ["T002"]},
            {"title": "SEO & Meta Optimization", "desc": "Inject high-performance meta tags, OpenGraph data, and sitemap generation", "effort": "small", "scope": "full", "deps": ["T001"]},
            {"title": "Contact & Lead Integration", "desc": "Develop contact form with SMTP/API notification service", "effort": "medium", "scope": "full", "deps": ["T002"]},
            {"title": "Performance Optimization", "desc": "Implement image lazy-loading, asset minification, and caching strategies", "effort": "medium", "scope": "full", "deps": ["T003"]},
            {"title": "Vercel/Netlify Deployment", "desc": "Configure CI/CD pipeline for automated edge deployments", "effort": "small", "scope": "full", "deps": ["T006"]},
        ],
    }

    def __init__(self, use_llm: bool = False, api_key: Optional[str] = None):
        self.use_llm = use_llm
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")

        if self.use_llm and (not self.api_key or self.api_key == "your-api-key-here"):
            self.use_llm = False

    def generate_tasks(
        self, problem: Problem, analysis: AnalysisResult
    ) -> list[Task]:
        """
        Generate a structured task list from the problem analysis.

        Args:
            problem: Original problem input
            analysis: Structured analysis result

        Returns:
            List of tasks with dependencies, effort estimates, and scope tags
        """
        if self.use_llm:
            return self._generate_with_llm(problem, analysis)
        return self._generate_rule_based(problem, analysis)

    def generate_phases(self, tasks: list[Task]) -> list[Phase]:
        """
        Group tasks into execution phases/sprints.

        Phase 1: Foundation (no dependencies, high priority)
        Phase 2: Core features (MVP tasks)
        Phase 3: Extended features (full scope)
        Phase 4: Polish & optimization (nice-to-have)
        """
        phases: list[Phase] = []

        foundation_ids = [t.id for t in tasks if not t.dependencies]
        if foundation_ids:
            phases.append(Phase(
                phase_number=1,
                name="Foundation",
                description="Setup and core infrastructure — no blocking dependencies",
                task_ids=foundation_ids,
                estimated_duration="1-2 days",
            ))

        mvp_ids = [
            t.id for t in tasks
            if t.scope == ScopeTag.MVP and t.id not in foundation_ids
        ]
        if mvp_ids:
            phases.append(Phase(
                phase_number=2,
                name="MVP Core",
                description="Critical MVP features that deliver primary user value",
                task_ids=mvp_ids,
                estimated_duration="2-3 days",
            ))

        full_ids = [t.id for t in tasks if t.scope == ScopeTag.FULL]
        if full_ids:
            phases.append(Phase(
                phase_number=3,
                name="Extended Features",
                description="Full-scope features for complete product experience",
                task_ids=full_ids,
                estimated_duration="3-5 days",
            ))

        nice_ids = [t.id for t in tasks if t.scope == ScopeTag.NICE_TO_HAVE]
        if nice_ids:
            phases.append(Phase(
                phase_number=4,
                name="Polish & Extras",
                description="Nice-to-have enhancements and optimizations",
                task_ids=nice_ids,
                estimated_duration="2-4 days",
            ))

        return phases

  
  

    def _generate_rule_based(
        self, problem: Problem, analysis: AnalysisResult
    ) -> list[Task]:
        """Generate tasks using domain templates and problem analysis."""

        template = self.DOMAIN_TEMPLATES.get(analysis.domain)

        if template:
            return self._tasks_from_template(template)

        return self._tasks_from_analysis(problem, analysis)

    def _tasks_from_template(self, template: list[dict]) -> list[Task]:
        """Convert a domain template into Task objects."""
        tasks = []
        for i, item in enumerate(template, start=1):
            task_id = f"T{i:03d}"
            tasks.append(Task(
                id=task_id,
                title=item["title"],
                description=item["desc"],
                effort=EffortLevel(item["effort"]),
                scope=ScopeTag(item["scope"]),
                dependencies=item.get("deps", []),
            ))
        return tasks

    def _tasks_from_analysis(
        self, problem: Problem, analysis: AnalysisResult
    ) -> list[Task]:
        """Generate generic tasks from analysis objectives."""
        tasks = []

        tasks.append(Task(
            id="T001",
            title="Project Setup & Configuration",
            description="Initialize project structure, dependencies, and configuration files",
            effort=EffortLevel.SMALL,
            scope=ScopeTag.MVP,
            dependencies=[],
        ))

        tasks.append(Task(
            id="T002",
            title="Core Data Models",
            description="Design and implement core data structures and database schema",
            effort=EffortLevel.MEDIUM,
            scope=ScopeTag.MVP,
            dependencies=["T001"],
        ))

        for i, objective in enumerate(analysis.objectives[:4], start=3):
            task_id = f"T{i:03d}"

            obj_lower = objective.lower()
            if any(w in obj_lower for w in ["complex", "advanced", "engine", "pipeline"]):
                effort = EffortLevel.LARGE
            elif any(w in obj_lower for w in ["simple", "basic", "setup", "config"]):
                effort = EffortLevel.SMALL
            else:
                effort = EffortLevel.MEDIUM

            tasks.append(Task(
                id=task_id,
                title=objective[:80],
                description=objective,
                effort=effort,
                scope=ScopeTag.MVP if i <= 4 else ScopeTag.FULL,
                dependencies=["T002"],
            ))

        last_id = f"T{len(tasks) + 1:03d}"
        tasks.append(Task(
            id=last_id,
            title="Testing & Documentation",
            description="Write tests, documentation, and deployment instructions",
            effort=EffortLevel.MEDIUM,
            scope=ScopeTag.FULL,
            dependencies=[t.id for t in tasks[-2:]],
        ))

        return tasks

  
  

    def _generate_with_llm(
        self, problem: Problem, analysis: AnalysisResult
    ) -> list[Task]:
        """Use LLM to generate an intelligent task breakdown."""
        try:
            from openai import OpenAI

            client = OpenAI(
                api_key=self.api_key,
                base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
            )

            system_prompt = """You are a **Staff Software Engineer** and technical lead who has shipped 50+ production apps. Your job is to decompose a project into hyper-specific, immediately actionable development tasks.

CRITICAL RULES FOR TASK GENERATION:
1. **Task titles MUST mention specific technologies** — NEVER write "Project Setup". Instead write "Initialize Next.js 14 project with TypeScript, Tailwind CSS, and ESLint config".
2. **Task titles MUST be implementation-specific** — NEVER write "Core Data Models". Instead write "Define Prisma schema with User, Todo, and Category models + seed script".
3. **Every task must be independently executable** — A developer should be able to read just the title and know EXACTLY what to build.
4. **Include specific files/folders** in descriptions — e.g., "Create `src/components/TodoList.tsx` with drag-and-drop via `@dnd-kit/core`".
5. **MVP tasks deliver a working, deployable feature** — Not just "setup". A real MVP task is "Build todo CRUD API with GET/POST/PUT/DELETE endpoints at `/api/todos`".
6. **Dependencies must form a realistic DAG** — UI tasks depend on API tasks, API depends on database schema, etc.

Return a JSON array of tasks. Each task object:
{
    "id": "T001",
    "title": "Specific, tech-aware task title (e.g., 'Set up PostgreSQL with Prisma ORM and migration scripts')",
    "description": "2-3 sentence description mentioning exact files, libraries, and implementation approach",
    "effort": "trivial|small|medium|large|epic",
    "scope": "mvp|full|nice_to_have",
    "dependencies": ["T00X"]
}

TASK DISTRIBUTION RULES:
- Generate exactly 8-12 tasks
- At least 4 tasks must be scope: "mvp"
- First 2 tasks must have NO dependencies (foundation/setup)
- Include at least 1 "nice_to_have" task (e.g., dark mode, animations, analytics)
- Effort distribution: ~2 trivial/small, ~5 medium, ~2 large, ~1 epic

EXAMPLE GOOD TASK TITLES:
- "Initialize Vite + React 18 project with TypeScript strict mode and path aliases"
- "Design PostgreSQL schema: users(id, email, hash), todos(id, title, completed, user_id, position)"
- "Build REST API with Express.js: CRUD endpoints for /api/todos with Zod validation"
- "Create responsive TodoList component with checkbox toggle, inline editing, and swipe-to-delete"
- "Implement JWT authentication flow with refresh tokens and HTTP-only cookies"
- "Add drag-and-drop reordering with @dnd-kit and optimistic UI updates"
- "Write Vitest unit tests for API routes with 80%+ coverage target"
- "Configure CI/CD pipeline with GitHub Actions: lint → test → build → deploy to Vercel"

Return ONLY a valid JSON array. No markdown fences, no extra text."""

            analysis_summary = (
                f"Core Problem: {analysis.core_problem}\n"
                f"Domain: {analysis.domain.value}\n"
                f"Objectives: {', '.join(analysis.objectives[:5])}\n"
                f"Constraints: {', '.join(c.description for c in analysis.constraints[:3])}"
            )

            response = client.chat.completions.create(
                model=os.getenv("OPENAI_MODEL", "gpt-4o"),
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Problem: {problem.title}\n\n{problem.description}\n\nAnalysis:\n{analysis_summary}"},
                ],
                temperature=float(os.getenv("LLM_TEMPERATURE", "0.3")),
                max_tokens=3000,
            )

            content = response.choices[0].message.content.strip()
            if content.startswith("```"):
                content = re.sub(r'^```\w*\n?', '', content)
                content = re.sub(r'\n?```$', '', content)

            data = json.loads(content)

            return [
                Task(
                    id=t["id"],
                    title=t["title"],
                    description=t["description"],
                    effort=EffortLevel(t.get("effort", "medium")),
                    scope=ScopeTag(t.get("scope", "mvp")),
                    dependencies=t.get("dependencies", []),
                )
                for t in data
            ]

        except Exception:
            return self._generate_rule_based(problem, analysis)

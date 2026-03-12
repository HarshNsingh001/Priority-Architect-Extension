"""
Problem Analyzer Module
=======================
Extracts structured insights from raw, messy problem descriptions.

Supports two modes:
  - LLM Mode: Uses OpenAI-compatible API for deep analysis
  - Demo Mode: Rule-based NLP heuristics (works without API keys)
"""

from __future__ import annotations

import json
import os
import re
from typing import Optional

from agent.models import (
    AnalysisResult,
    Constraint,
    DomainType,
    Problem,
    SuccessCriterion,
)


class ProblemAnalyzer:
    """
    Analyzes a raw problem description and produces a structured AnalysisResult.

    The analyzer extracts:
      - Core problem statement
      - Key objectives
      - Stakeholders / end users
      - Constraints and limitations
      - Success criteria
      - Domain classification
      - Assumptions and risks
    """

    DOMAIN_KEYWORDS: dict[DomainType, list[str]] = {
        DomainType.FINTECH: [
            "trading", "crypto", "binance", "payment", "finance", "wallet",
            "blockchain", "exchange", "stock", "defi", "bank",
        ],
        DomainType.SAAS: [
            "saas", "subscription", "dashboard", "analytics", "platform",
            "multi-tenant", "user management", "billing", "onboarding",
        ],
        DomainType.ECOMMERCE: [
            "ecommerce", "e-commerce", "shop", "cart", "checkout", "product",
            "inventory", "order", "marketplace", "catalog",
        ],
        DomainType.DEVTOOLS: [
            "developer", "api", "sdk", "cli", "devtool", "debugging",
            "linter", "compiler", "ide", "code", "git",
        ],
        DomainType.AI_ML: [
            "ai", "machine learning", "ml", "model", "neural", "nlp",
            "llm", "gpt", "training", "inference", "deep learning",
        ],
        DomainType.ANALYTICS: [
            "analytics", "metrics", "reporting", "visualization", "data",
            "tracking", "insights", "kpi", "bi", "charts",
        ],
        DomainType.MARKETING: [
            "seo", "marketing", "campaign", "content", "social media",
            "email", "ads", "branding", "engagement", "conversion",
        ],
        DomainType.INFRASTRUCTURE: [
            "infrastructure", "cloud", "aws", "azure", "gcp", "docker",
            "kubernetes", "devops", "ci/cd", "deployment", "server",
        ],
        DomainType.PORTFOLIO: [
            "portfolio", "personal website", "resume", "showcase", "cv",
            "biography", "landing page", "gallery", "blog",
        ],
    }

    CONSTRAINT_INDICATORS = [
        "must", "cannot", "limit", "constraint", "require", "restrict",
        "within", "deadline", "budget", "compliance", "regulatory",
        "rate limit", "api limit", "latency", "performance",
    ]

    def __init__(self, use_llm: bool = False, api_key: Optional[str] = None):
        """
        Initialize the analyzer.

        Args:
            use_llm: Whether to use LLM for analysis (requires API key)
            api_key: OpenAI-compatible API key (falls back to env var)
        """
        self.use_llm = use_llm
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")

        if self.use_llm and (not self.api_key or self.api_key == "your-api-key-here"):
            self.use_llm = False

    def analyze(self, problem: Problem) -> AnalysisResult:
        """
        Analyze a problem and produce structured insights.

        Args:
            problem: Raw problem input

        Returns:
            AnalysisResult with extracted structured data
        """
        if self.use_llm:
            return self._analyze_with_llm(problem)
        return self._analyze_rule_based(problem)

  
  

    def _analyze_rule_based(self, problem: Problem) -> AnalysisResult:
        """Analyze using NLP heuristics — no API key required."""
        text = f"{problem.title} {problem.description}".lower()

        return AnalysisResult(
            core_problem=self._extract_core_problem(problem),
            objectives=self._extract_objectives(problem),
            stakeholders=self._extract_stakeholders(text),
            constraints=self._extract_constraints(text),
            success_criteria=self._extract_success_criteria(problem),
            domain=self._classify_domain(text),
            assumptions=self._extract_assumptions(text),
            risks=self._extract_risks(text),
        )

    def _extract_core_problem(self, problem: Problem) -> str:
        """Distill the problem into a single clear statement."""
        desc = problem.description.strip()
        sentences = re.split(r'[.!?\n]', desc)
        core = sentences[0].strip() if sentences else desc[:200]

        if len(core) < 10:
            core = problem.title

        return f"Build and deploy: {core}"

    def _extract_objectives(self, problem: Problem) -> list[str]:
        """Extract key objectives from the description."""
        text = problem.description.lower()
        objectives = []

        obj_patterns = [
            r'(?:need|want|require|should|must|goal)[s]?\s*(?:to|:)\s*(.+?)(?:\.|$)',
            r'(?:feature|capability)[s]?\s*(?::|include)\s*(.+?)(?:\.|$)',
            r'(?:build|create|implement|develop)\s+(?:a\s+)?(.+?)(?:\.|$)',
        ]

        for pattern in obj_patterns:
            matches = re.findall(pattern, text, re.MULTILINE)
            for match in matches[:5]:
                clean = match.strip()
                if 10 < len(clean) < 200:
                    objectives.append(clean.capitalize())

        if not objectives:
            sentences = [s.strip() for s in problem.description.split('.') if len(s.strip()) > 15]
            objectives = [s.capitalize() for s in sentences[:5]]

        objectives.insert(0, f"Deliver a working {problem.title.lower()}")
        return objectives[:6]

    def _extract_stakeholders(self, text: str) -> list[str]:
        """Identify stakeholders from the problem text."""
        stakeholder_keywords = {
            "end users": ["user", "customer", "client", "consumer", "visitor"],
            "developers": ["developer", "engineer", "dev team", "programmer"],
            "business team": ["business", "management", "stakeholder", "executive"],
            "data analysts": ["analyst", "data team", "reporting", "bi"],
            "traders": ["trader", "investor", "portfolio manager"],
            "marketers": ["marketer", "marketing team", "seo specialist"],
            "administrators": ["admin", "administrator", "ops team"],
        }

        found = []
        for role, keywords in stakeholder_keywords.items():
            if any(kw in text for kw in keywords):
                found.append(role)

        return found if found else ["end users", "developers"]

    def _extract_constraints(self, text: str) -> list[Constraint]:
        """Identify constraints and limitations."""
        constraints = []

        constraint_map = {
            "api limit": ("API rate limiting and usage quotas", "high"),
            "rate limit": ("Rate limiting on external service calls", "high"),
            "latency": ("Low-latency response requirements", "medium"),
            "real-time": ("Real-time data processing requirements", "high"),
            "real time": ("Real-time data processing requirements", "high"),
            "security": ("Security and data protection requirements", "high"),
            "budget": ("Budget constraints on infrastructure", "medium"),
            "deadline": ("Time-sensitive delivery deadline", "high"),
            "compliance": ("Regulatory compliance requirements", "high"),
            "scalab": ("System must be designed for scalability", "medium"),
            "performance": ("Performance optimization requirements", "medium"),
        }

        for keyword, (desc, severity) in constraint_map.items():
            if keyword in text:
                constraints.append(Constraint(description=desc, severity=severity))

        if not constraints:
            constraints.append(
                Constraint(description="Standard development best practices", severity="low")
            )

        return constraints

    def _extract_success_criteria(self, problem: Problem) -> list[SuccessCriterion]:
        """Define success criteria based on the problem."""
        criteria = [
            SuccessCriterion(
                description="Core functionality works end-to-end",
                measurable=True,
            ),
            SuccessCriterion(
                description="All critical user flows are functional",
                measurable=True,
            ),
        ]

        text = problem.description.lower()

        if any(w in text for w in ["test", "quality", "reliable"]):
            criteria.append(SuccessCriterion(
                description="Test coverage above 80%",
                measurable=True,
            ))

        if any(w in text for w in ["deploy", "production", "live"]):
            criteria.append(SuccessCriterion(
                description="Successfully deployed to production environment",
                measurable=True,
            ))

        if any(w in text for w in ["fast", "performance", "speed", "latency"]):
            criteria.append(SuccessCriterion(
                description="Response time under acceptable thresholds",
                measurable=True,
            ))

        return criteria

    def _classify_domain(self, text: str) -> DomainType:
        """Classify the problem domain using keyword frequency analysis."""
        scores: dict[DomainType, int] = {}

        for domain, keywords in self.DOMAIN_KEYWORDS.items():
            score = sum(1 for kw in keywords if kw in text)
            if score > 0:
                scores[domain] = score

        if scores:
            return max(scores, key=scores.get)
        return DomainType.OTHER

    def _extract_assumptions(self, text: str) -> list[str]:
        """Generate reasonable assumptions."""
        assumptions = ["Development team has access to required tools and environments"]

        if "api" in text:
            assumptions.append("Third-party API documentation is available and accurate")
        if any(w in text for w in ["user", "customer"]):
            assumptions.append("Target user base and personas are defined")
        if any(w in text for w in ["deploy", "cloud", "server"]):
            assumptions.append("Cloud infrastructure and deployment pipeline are available")
        if any(w in text for w in ["data", "database", "storage"]):
            assumptions.append("Data storage and database infrastructure is provisioned")

        return assumptions

    def _extract_risks(self, text: str) -> list[str]:
        """Identify potential risks."""
        risks = []

        risk_map = {
            "api": "Third-party API changes or downtime may impact functionality",
            "real-time": "Real-time requirements may introduce complexity in error handling",
            "real time": "Real-time requirements may introduce complexity in error handling",
            "security": "Security vulnerabilities if not properly audited",
            "scale": "Scaling challenges as user base grows",
            "integration": "Integration complexity with multiple external services",
            "deadline": "Tight deadline may require scope trade-offs",
        }

        for keyword, risk in risk_map.items():
            if keyword in text:
                risks.append(risk)

        if not risks:
            risks.append("Scope creep if requirements are not clearly bounded")

        return risks

  
  

    def _analyze_with_llm(self, problem: Problem) -> AnalysisResult:
        """Analyze using an LLM for deeper understanding."""
        try:
            from openai import OpenAI

            client = OpenAI(
                api_key=self.api_key,
                base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
            )

            system_prompt = """You are a **Principal Software Architect** with 15+ years of experience shipping production systems at FAANG companies. Your job is to deeply analyze a project idea and produce a razor-sharp technical analysis.

CRITICAL RULES:
- Be EXTREMELY SPECIFIC. Never say generic things like "scalability concerns" — instead say "PostgreSQL connection pool exhaustion above 10K concurrent users without PgBouncer".
- Always recommend SPECIFIC technologies, frameworks, and libraries by name (e.g., "Next.js 14 with App Router", "Prisma ORM with PostgreSQL", "Redis for session caching").
- Objectives must be measurable and time-bound where possible.
- Constraints must reference real technical limitations (e.g., "Gemini API rate limit: 60 RPM on free tier").
- Risks must be actionable — each risk should imply a mitigation strategy.

Return a JSON object with these EXACT fields:
{
    "core_problem": "Build and deploy: [specific technical description of what needs to be built, mentioning key technologies]",
    "objectives": ["6 specific, measurable objectives like 'Implement CRUD operations for todos with <200ms API response time'"],
    "stakeholders": ["specific roles like 'End users (web)', 'DevOps engineer', 'API consumers'"],
    "constraints": [{"description": "specific technical constraint with numbers", "severity": "low|medium|high"}],
    "success_criteria": [{"description": "measurable criterion with specific metrics", "measurable": true}],
    "domain": "fintech|saas|ecommerce|devtools|ai_ml|analytics|marketing|infrastructure|other",
    "assumptions": ["specific technical assumptions like 'Node.js 18+ runtime available', 'PostgreSQL database accessible'"],
    "risks": ["specific risks like 'Third-party auth provider (e.g., Auth0) outage could block all logins — mitigate with local JWT fallback'"]
}
Return ONLY valid JSON. No markdown fences, no extra text."""

            response = client.chat.completions.create(
                model=os.getenv("OPENAI_MODEL", "gpt-4o"),
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Problem: {problem.title}\n\nDescription: {problem.description}"},
                ],
                temperature=float(os.getenv("LLM_TEMPERATURE", "0.3")),
                max_tokens=2048,
            )

            content = response.choices[0].message.content.strip()
            if content.startswith("```"):
                content = re.sub(r'^```\w*\n?', '', content)
                content = re.sub(r'\n?```$', '', content)

            data = json.loads(content)

            return AnalysisResult(
                core_problem=data.get("core_problem", problem.title),
                objectives=data.get("objectives", []),
                stakeholders=data.get("stakeholders", []),
                constraints=[
                    Constraint(**c) for c in data.get("constraints", [])
                ],
                success_criteria=[
                    SuccessCriterion(**sc) for sc in data.get("success_criteria", [])
                ],
                domain=DomainType(data.get("domain", "other")),
                assumptions=data.get("assumptions", []),
                risks=data.get("risks", []),
            )

        except Exception:
            return self._analyze_rule_based(problem)

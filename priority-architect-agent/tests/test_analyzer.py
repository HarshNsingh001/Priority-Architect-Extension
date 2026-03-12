"""
Unit Tests for Problem Analyzer
================================
Tests both rule-based (demo) mode analysis including:
  - Core problem extraction
  - Objective detection
  - Domain classification
  - Constraint identification
  - Stakeholder extraction
"""

import pytest
from agent.analyzer import ProblemAnalyzer
from agent.models import DomainType, Problem


@pytest.fixture
def analyzer():
    """Create analyzer in demo mode (no API key)."""
    return ProblemAnalyzer(use_llm=False)


@pytest.fixture
def crypto_problem():
    return Problem(
        title="Crypto Trading Dashboard",
        description=(
            "Build a real-time cryptocurrency trading dashboard using the Binance API. "
            "The system should stream live price data via WebSocket, display interactive "
            "charts, implement configurable price alerts, and track portfolio positions. "
            "Must handle Binance API rate limits and maintain low latency."
        ),
    )


@pytest.fixture
def seo_problem():
    return Problem(
        title="SEO Automation Tool",
        description=(
            "Create an automated SEO research pipeline that performs keyword research, "
            "analyzes competitor content, audits existing pages for SEO issues, and "
            "generates content briefs. Must integrate with Google Search Console."
        ),
    )


@pytest.fixture
def saas_problem():
    return Problem(
        title="AI Analytics SaaS Platform",
        description=(
            "Build a multi-tenant SaaS analytics platform with user authentication, "
            "data ingestion pipeline, AI-powered anomaly detection, customizable "
            "dashboards, and automated report generation."
        ),
    )


@pytest.fixture
def minimal_problem():
    return Problem(
        title="Simple App",
        description="Build an app.",
    )


class TestProblemAnalyzer:
    """Test suite for ProblemAnalyzer in demo mode."""

    def test_analyze_returns_analysis_result(self, analyzer, crypto_problem):
        """Verify analyze returns a properly structured AnalysisResult."""
        result = analyzer.analyze(crypto_problem)
        assert result is not None
        assert result.core_problem is not None
        assert len(result.core_problem) > 0

    def test_core_problem_extraction(self, analyzer, crypto_problem):
        """Verify core problem is extracted correctly."""
        result = analyzer.analyze(crypto_problem)
        assert "build" in result.core_problem.lower() or "deploy" in result.core_problem.lower()

    def test_objectives_extracted(self, analyzer, crypto_problem):
        """Verify objectives are populated."""
        result = analyzer.analyze(crypto_problem)
        assert len(result.objectives) >= 1

    def test_domain_classification_fintech(self, analyzer, crypto_problem):
        """Verify fintech domain detection for crypto problem."""
        result = analyzer.analyze(crypto_problem)
        assert result.domain == DomainType.FINTECH

    def test_domain_classification_marketing(self, analyzer, seo_problem):
        """Verify marketing domain detection for SEO problem."""
        result = analyzer.analyze(seo_problem)
        assert result.domain == DomainType.MARKETING

    def test_domain_classification_saas(self, analyzer, saas_problem):
        """Verify SaaS domain detection."""
        result = analyzer.analyze(saas_problem)
        assert result.domain == DomainType.SAAS

    def test_constraints_detected(self, analyzer, crypto_problem):
        """Verify constraints are identified from text."""
        result = analyzer.analyze(crypto_problem)
        assert len(result.constraints) > 0
        constraint_texts = [c.description.lower() for c in result.constraints]
        assert any("rate" in t or "api" in t or "latency" in t for t in constraint_texts)

    def test_stakeholders_identified(self, analyzer, crypto_problem):
        """Verify stakeholders are extracted."""
        result = analyzer.analyze(crypto_problem)
        assert len(result.stakeholders) > 0

    def test_risks_identified(self, analyzer, crypto_problem):
        """Verify risks are populated."""
        result = analyzer.analyze(crypto_problem)
        assert len(result.risks) > 0

    def test_success_criteria_populated(self, analyzer, crypto_problem):
        """Verify success criteria are generated."""
        result = analyzer.analyze(crypto_problem)
        assert len(result.success_criteria) >= 2

    def test_minimal_input_handled(self, analyzer, minimal_problem):
        """Verify analyzer handles minimal input gracefully."""
        result = analyzer.analyze(minimal_problem)
        assert result is not None
        assert result.core_problem is not None
        assert result.domain is not None

    def test_assumptions_generated(self, analyzer, crypto_problem):
        """Verify assumptions are populated."""
        result = analyzer.analyze(crypto_problem)
        assert len(result.assumptions) >= 1

    def test_llm_fallback(self):
        """Verify LLM mode falls back to rule-based when no API key."""
        analyzer = ProblemAnalyzer(use_llm=True, api_key=None)
        assert analyzer.use_llm is False

    def test_empty_api_key_fallback(self):
        """Verify empty API key triggers fallback."""
        analyzer = ProblemAnalyzer(use_llm=True, api_key="your-api-key-here")
        assert analyzer.use_llm is False

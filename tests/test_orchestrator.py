import pytest
from unittest.mock import AsyncMock, patch
from orchestrator import ResearchOrchestrator
from models.research import ResearchPlan, SubQuestion
from models.extraction import ExtractedFact, SourceInfo
from clients.search import SearchResult


class TestOrchestrator:
    @pytest.fixture
    def mock_agents(self, mock_llm, mock_search_client, mock_playwright):
        from agents.planner import PlannerAgent
        from agents.searcher import SearcherAgent
        from agents.browser import BrowserAgent
        from agents.extractor import ExtractorAgent
        from agents.reporter import ReporterAgent

        planner = PlannerAgent(mock_llm)
        searcher = SearcherAgent(mock_llm, mock_search_client)
        browser = BrowserAgent(mock_llm, mock_playwright)
        extractor = ExtractorAgent(mock_llm)
        reporter = ReporterAgent(mock_llm)
        return planner, searcher, browser, extractor, reporter, mock_llm, mock_search_client

    @pytest.mark.asyncio
    async def test_research_full_pipeline(self, mock_agents):
        planner, searcher, browser, extractor, reporter, mock_llm, mock_search = mock_agents

        # Mock planner response
        mock_llm.chat.side_effect = [
            # Planner
            '{"sub_questions": [{"question": "Q1", "priority": 1}]}',
            # Extractor
            '{"facts": [{"fact": "Fact 1", "confidence": 0.9, "conflicting_with": []}]}',
            # Reporter
            "## Summary\n\nTest report.",
        ]

        mock_search.search.return_value = [
            SearchResult(title="Result 1", url="https://example.com/1", snippet="S1"),
        ]

        orch = ResearchOrchestrator(
            planner=planner, searcher=searcher, browser=browser,
            extractor=extractor, reporter=reporter,
        )
        report = await orch.research(query="test query", max_iterations=1)

        assert report.title == "test query"
        assert report.stats.total_facts == 1
        assert report.stats.total_sources == 1

    @pytest.mark.asyncio
    async def test_research_url_dedup(self, mock_agents):
        planner, searcher, browser, extractor, reporter, mock_llm, mock_search = mock_agents

        mock_llm.chat.side_effect = [
            '{"sub_questions": [{"question": "Q1", "priority": 1}, {"question": "Q2", "priority": 2}]}',
            '{"facts": [{"fact": "F1", "confidence": 0.9, "conflicting_with": []}]}',
            '{"facts": [{"fact": "F2", "confidence": 0.8, "conflicting_with": []}]}',
            "## Summary\n\nDone.",
        ]

        # Both search calls return the same URL — should only browse once
        mock_search.search.return_value = [
            SearchResult(title="T", url="https://same-url.com", snippet="S"),
        ]

        orch = ResearchOrchestrator(
            planner=planner, searcher=searcher, browser=browser,
            extractor=extractor, reporter=reporter,
        )
        report = await orch.research(query="test", max_iterations=2)

        # URL should be fetched only once (dedup)
        assert report.stats.total_sources == 1

    @pytest.mark.asyncio
    async def test_research_no_new_facts_stop(self, mock_agents):
        planner, searcher, browser, extractor, reporter, mock_llm, mock_search = mock_agents

        mock_llm.chat.side_effect = [
            '{"sub_questions": [{"question": "Q1", "priority": 1}]}',
            '{"facts": []}',  # No facts extracted in first iteration
            "## Summary\n\nNo facts.",
        ]

        mock_search.search.return_value = [
            SearchResult(title="T", url="https://example.com", snippet="S"),
        ]

        orch = ResearchOrchestrator(
            planner=planner, searcher=searcher, browser=browser,
            extractor=extractor, reporter=reporter,
        )
        report = await orch.research(query="test", max_iterations=3)

        # Should stop after first iteration (no new facts)
        assert report.stats.iterations == 1
        assert report.stats.total_facts == 0

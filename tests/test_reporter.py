import pytest
from agents.reporter import ReporterAgent
from models.extraction import ExtractedFact, SourceInfo
from models.report import ResearchReport


class TestReporterAgent:
    @pytest.fixture
    def sample_facts(self) -> list[ExtractedFact]:
        return [
            ExtractedFact(
                fact="AI agents are evolving rapidly in 2026.",
                source=SourceInfo(title="AI News", url="https://example.com/ai-news", domain="example.com"),
                sub_question_id="sq-1",
                confidence=0.85,
            ),
            ExtractedFact(
                fact="Multi-agent systems dominate enterprise use cases.",
                source=SourceInfo(title="Tech Report", url="https://example.org/tech", domain="example.org"),
                sub_question_id="sq-2",
                confidence=0.8,
            ),
        ]

    async def test_execute_returns_report(self, mock_llm, sample_facts):
        mock_llm.chat.return_value = "## Summary\n\nThis is a test report.\n\n## Findings\n\nKey findings here."
        agent = ReporterAgent(mock_llm)
        report = await agent.execute(
            query="Test query",
            facts=sample_facts,
            sub_questions_summary="- [OK] Q1",
            total_sources=2,
            iterations=1,
            duration_seconds=10.0,
        )

        assert isinstance(report, ResearchReport)
        assert report.title == "Test query"
        assert report.stats.total_facts == 2
        assert report.stats.total_sources == 2
        assert len(report.citations) == 2
        assert len(report.sections) > 0

    async def test_execute_empty_facts(self, mock_llm):
        mock_llm.chat.return_value = "## Summary\n\nNo findings."
        agent = ReporterAgent(mock_llm)
        report = await agent.execute(
            query="Empty query",
            facts=[],
            sub_questions_summary="None",
            total_sources=0,
            iterations=1,
            duration_seconds=5.0,
        )

        assert report.stats.total_facts == 0
        assert report.citations == []

    async def test_parse_sections(self, mock_llm, sample_facts):
        mock_llm.chat.return_value = "## Section A\nContent A\n## Section B\nContent B"
        agent = ReporterAgent(mock_llm)
        report = await agent.execute(
            query="Q", facts=sample_facts,
            sub_questions_summary="S", total_sources=1,
            iterations=1, duration_seconds=1,
        )

        headings = [s.heading for s in report.sections]
        assert "Section A" in headings
        assert "Section B" in headings

import pytest
from agents.extractor import ExtractorAgent
from models.extraction import ExtractedFact, SourceInfo


class TestExtractorAgent:
    async def test_execute_extracts_facts(self, mock_llm):
        mock_llm.chat.return_value = '{"facts": [{"fact": "The sky is blue", "confidence": 0.9, "conflicting_with": []}]}'
        agent = ExtractorAgent(mock_llm)
        facts = await agent.execute(
            sub_question_id="sq-1",
            sub_question="What color is the sky?",
            page_title="Sky Facts",
            page_url="https://example.com/facts",
            page_text="The sky appears blue due to Rayleigh scattering of sunlight by the atmosphere.",
        )

        assert len(facts) == 1
        assert isinstance(facts[0], ExtractedFact)
        assert facts[0].fact == "The sky is blue"
        assert facts[0].source.url == "https://example.com/facts"

    async def test_execute_skips_short_text(self, mock_llm):
        agent = ExtractorAgent(mock_llm)
        facts = await agent.execute(
            sub_question_id="sq-1",
            sub_question="test",
            page_title="T",
            page_url="https://x.com",
            page_text="short",
        )

        assert facts == []
        mock_llm.chat.assert_not_called()

    async def test_execute_domain_credibility(self, mock_llm):
        mock_llm.chat.return_value = '{"facts": [{"fact": "Gov fact", "confidence": 0.9, "conflicting_with": []}]}'
        agent = ExtractorAgent(mock_llm)
        facts = await agent.execute(
            sub_question_id="sq-1",
            sub_question="test",
            page_title="Gov Page",
            page_url="https://example.gov/data",
            page_text="Some official government data about the topic in question here.",
        )

        assert len(facts) == 1
        assert facts[0].source.credibility_score == 0.9
        assert facts[0].source.domain == "example.gov"

    async def test_execute_handles_bad_json(self, mock_llm):
        mock_llm.chat.return_value = "not json"
        agent = ExtractorAgent(mock_llm)
        facts = await agent.execute(
            sub_question_id="sq-1",
            sub_question="test",
            page_title="T",
            page_url="https://x.com",
            page_text="Some text that is long enough for testing the extractor agent.",
        )

        assert facts == []

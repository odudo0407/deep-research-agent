import pytest
from unittest.mock import AsyncMock, MagicMock
from agents.memory import MemoryAgent
from models.extraction import ExtractedFact, SourceInfo


class FakeChroma:
    """Fake ChromaClient for testing without chromadb dependency."""

    def __init__(self):
        self._facts = []  # list of {"id": ..., "fact": ..., ...}
        self._urls = set()

    def add_facts(self, facts: list[dict]) -> None:
        self._facts.extend(facts)

    def query_similar(self, text: str, threshold: float = 0.85, n_results: int = 5) -> list[str]:
        # Simple word-overlap based similarity for testing
        matched = []
        text_words = set(text.lower().split())
        for f in self._facts:
            fact_words = set(f["fact"].lower().split())
            if not text_words or not fact_words:
                continue
            overlap = len(text_words & fact_words) / max(len(text_words), len(fact_words))
            if overlap >= threshold:
                matched.append(f["id"])
        return matched[:n_results]

    def mark_url_seen(self, url: str) -> None:
        self._urls.add(url)

    def has_url(self, url: str) -> bool:
        return url in self._urls

    def clear(self) -> None:
        self._facts.clear()
        self._urls.clear()


@pytest.fixture
def fake_chroma() -> FakeChroma:
    return FakeChroma()


@pytest.fixture
def memory_agent(mock_llm, fake_chroma) -> MemoryAgent:
    return MemoryAgent(mock_llm, fake_chroma)


class TestMemoryAgent:
    def test_url_dedup(self, memory_agent):
        assert not memory_agent.has_url("https://example.com")

        memory_agent.mark_url_seen("https://example.com")
        assert memory_agent.has_url("https://example.com")
        assert not memory_agent.has_url("https://other.com")

    def test_add_facts(self, memory_agent):
        facts = [
            ExtractedFact(
                fact="AI is evolving rapidly.",
                source=SourceInfo(url="https://example.com/1", domain="example.com"),
                sub_question_id="sq-1",
                confidence=0.9,
            ),
            ExtractedFact(
                fact="Deep learning dominates research.",
                source=SourceInfo(url="https://example.com/2", domain="example.com"),
                sub_question_id="sq-1",
                confidence=0.85,
            ),
        ]
        added = memory_agent.add_facts(facts)
        assert added == 2
        assert len(memory_agent.get_all_facts()) == 2

    def test_semantic_dedup(self, memory_agent):
        facts = [
            ExtractedFact(
                fact="Artificial intelligence evolving rapidly",
                source=SourceInfo(url="https://example.com/1", domain="example.com"),
                sub_question_id="sq-1",
            ),
        ]
        memory_agent.add_facts(facts)

        # Same words, different order — word overlap = 1.0
        similar = [
            ExtractedFact(
                fact="Rapidly evolving artificial intelligence",
                source=SourceInfo(url="https://example.com/2", domain="example.com"),
                sub_question_id="sq-2",
            ),
        ]
        added = memory_agent.add_facts(similar)
        assert added == 0  # Should be deduped (high word overlap)
        assert len(memory_agent.get_all_facts()) == 1

    def test_add_unique_fact(self, memory_agent):
        facts = [
            ExtractedFact(
                fact="AI is evolving rapidly.",
                source=SourceInfo(url="https://example.com/1", domain="example.com"),
                sub_question_id="sq-1",
            ),
        ]
        memory_agent.add_facts(facts)

        # Add a completely different fact
        different = [
            ExtractedFact(
                fact="Quantum computing advances quickly.",
                source=SourceInfo(url="https://example.com/3", domain="example.com"),
                sub_question_id="sq-2",
            ),
        ]
        added = memory_agent.add_facts(different)
        assert added == 1
        assert len(memory_agent.get_all_facts()) == 2

    def test_is_duplicate(self, memory_agent):
        memory_agent.add_facts([
            ExtractedFact(
                fact="AI is evolving rapidly.",
                source=SourceInfo(url="https://example.com/1", domain="example.com"),
                sub_question_id="sq-1",
            ),
        ])

        assert memory_agent.is_duplicate("AI is evolving rapidly.")
        assert not memory_agent.is_duplicate("Something completely different.")

    def test_get_all_facts_empty(self, memory_agent):
        assert memory_agent.get_all_facts() == []

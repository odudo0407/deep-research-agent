import pytest
from agents.searcher import SearcherAgent
from clients.search import SearchResult


class TestSearcherAgent:
    async def test_execute_returns_results(self, mock_llm, mock_search_client):
        mock_search_client.search.return_value = [
            SearchResult(title="T1", url="https://a.com", snippet="S1"),
            SearchResult(title="T2", url="https://b.com", snippet="S2"),
        ]
        agent = SearcherAgent(mock_llm, mock_search_client)
        results = await agent.execute(query="test query")

        assert len(results) == 2
        assert results[0].title == "T1"
        assert results[0].url == "https://a.com"

    async def test_execute_empty(self, mock_llm, mock_search_client):
        mock_search_client.search.return_value = []
        agent = SearcherAgent(mock_llm, mock_search_client)
        results = await agent.execute(query="test query")

        assert results == []

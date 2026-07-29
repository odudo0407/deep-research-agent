import pytest
from agents.browser import BrowserAgent
from models.extraction import BrowserContent


class TestBrowserAgent:
    async def test_execute_returns_content(self, mock_llm, mock_playwright):
        agent = BrowserAgent(mock_llm, mock_playwright)
        content = await agent.execute(url="https://example.com")

        assert isinstance(content, BrowserContent)
        assert content.url == "https://example.com"
        assert len(content.text) > 0

    async def test_fetch_multiple(self, mock_llm, mock_playwright):
        mock_playwright.fetch_page_text.return_value = "Page content"
        agent = BrowserAgent(mock_llm, mock_playwright)
        results = await agent.fetch_multiple(["https://a.com", "https://b.com"])

        assert len(results) == 2
        assert results[0].url == "https://a.com"
        assert results[1].url == "https://b.com"

    async def test_execute_empty_on_error(self, mock_llm, mock_playwright):
        mock_playwright.fetch_page_text.return_value = ""
        agent = BrowserAgent(mock_llm, mock_playwright)
        content = await agent.execute(url="https://example.com")

        assert content.text == ""

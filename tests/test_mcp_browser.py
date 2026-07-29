import pytest
from unittest.mock import AsyncMock, patch
from mcp.browser_mcp import BrowserMCPAdapter


class TestBrowserMCPAdapter:
    @pytest.fixture
    def mock_pw(self):
        pw = AsyncMock()
        pw.fetch_page_text = AsyncMock(return_value="Mock page content for testing.")
        return pw

    @pytest.fixture
    def adapter(self, mock_pw):
        return BrowserMCPAdapter(mock_pw)

    def test_get_tools(self, adapter):
        tools = adapter.get_tools()
        assert len(tools) >= 1
        tool_names = {t["name"] for t in tools}
        assert "browse_url" in tool_names

    async def test_call_browse_url(self, adapter, mock_pw):
        result = await adapter.call_tool("browse_url", {"url": "https://example.com"})
        assert result == "Mock page content for testing."
        mock_pw.fetch_page_text.assert_called_once_with("https://example.com")

    async def test_call_browse_url_empty_result(self, adapter, mock_pw):
        mock_pw.fetch_page_text.return_value = ""
        result = await adapter.call_tool("browse_url", {"url": "https://example.com"})
        assert result == "(empty page)"

    async def test_call_browse_url_missing_url(self, adapter):
        result = await adapter.call_tool("browse_url", {})
        assert "Error" in result

    async def test_call_unknown_tool(self, adapter):
        result = await adapter.call_tool("nonexistent_tool", {})
        assert "Error" in result

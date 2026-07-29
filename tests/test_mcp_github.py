import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from mcp.github_mcp import GitHubMCPAdapter


class TestGitHubMCPAdapter:
    @pytest.fixture
    def adapter(self):
        return GitHubMCPAdapter(token="test_token")

    def test_get_tools(self, adapter):
        tools = adapter.get_tools()
        assert len(tools) == 3
        tool_names = {t["name"] for t in tools}
        assert "search_repositories" in tool_names
        assert "search_code" in tool_names
        assert "get_file_content" in tool_names

    @pytest.fixture
    def mock_response(self):
        resp = MagicMock()
        resp.raise_for_status = MagicMock()
        resp.json = MagicMock(return_value={
            "items": [
                {
                    "full_name": "test/repo1",
                    "description": "A test repo",
                    "stargazers_count": 100,
                    "path": "main.py",
                    "repository": {"full_name": "test/repo1"},
                },
            ],
        })
        return resp

    async def test_search_repositories(self, adapter, mock_response):
        mock_get = AsyncMock(return_value=mock_response)
        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.get = mock_get
            result = await adapter.call_tool("search_repositories",
                                              {"query": "agent framework"})
            assert "test/repo1" in result

    async def test_search_code(self, adapter, mock_response):
        mock_get = AsyncMock(return_value=mock_response)
        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.get = mock_get
            result = await adapter.call_tool(
                "search_code",
                {"query": "def research", "language": "python"},
            )
            assert "test/repo1" in result

    async def test_get_file_content(self, adapter):
        import base64
        content = base64.b64encode(b"print('hello')").decode()

        resp = MagicMock()
        resp.raise_for_status = MagicMock()
        resp.json = MagicMock(return_value={
            "content": content,
            "encoding": "base64",
        })

        mock_get = AsyncMock(return_value=resp)
        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.get = mock_get
            result = await adapter.call_tool(
                "get_file_content",
                {"owner": "test", "repo": "repo1", "path": "main.py"},
            )
            assert "print('hello')" in result

    async def test_search_missing_query(self, adapter):
        result = await adapter.call_tool("search_repositories", {})
        assert "Error" in result

    async def test_get_file_missing_params(self, adapter):
        result = await adapter.call_tool("get_file_content", {"owner": "test"})
        assert "Error" in result

    async def test_call_unknown_tool(self, adapter):
        result = await adapter.call_tool("unknown_tool", {})
        assert "Error" in result

    async def test_no_token_adapter(self):
        adapter = GitHubMCPAdapter(token="")
        tools = adapter.get_tools()
        assert len(tools) == 3
        assert "Authorization" not in str(adapter._headers)

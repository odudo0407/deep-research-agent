import os
import tempfile
import pytest
from mcp.filesystem_mcp import FilesystemMCPAdapter


class TestFilesystemMCPAdapter:
    @pytest.fixture
    def adapter(self):
        return FilesystemMCPAdapter(base_dir=".")

    def test_get_tools(self, adapter):
        tools = adapter.get_tools()
        assert len(tools) >= 3
        tool_names = {t["name"] for t in tools}
        assert "read_file" in tool_names
        assert "write_file" in tool_names
        assert "list_directory" in tool_names

    async def test_list_directory(self, adapter):
        result = await adapter.call_tool("list_directory", {"path": "."})
        assert isinstance(result, str)
        assert len(result) > 0

    async def test_list_directory_with_pattern(self, adapter):
        result = await adapter.call_tool("list_directory",
                                          {"path": ".", "pattern": "*.py"})
        assert isinstance(result, str)

    async def test_list_directory_not_found(self, adapter):
        result = await adapter.call_tool("list_directory",
                                          {"path": "/nonexistent/path/xyz"})
        assert "Error" in result

    async def test_read_write_file(self, adapter):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
            f.write("Hello MCP test!")
            tmp_path = f.name

        try:
            result = await adapter.call_tool("read_file", {"path": tmp_path})
            assert "Hello MCP test!" in result
        finally:
            os.unlink(tmp_path)

    async def test_read_file_not_found(self, adapter):
        result = await adapter.call_tool("read_file",
                                          {"path": "/nonexistent/file.txt"})
        assert "Error" in result

    async def test_write_file(self, adapter):
        tmp_path = os.path.join(tempfile.gettempdir(), "mcp_write_test.txt")
        try:
            result = await adapter.call_tool("write_file", {
                "path": tmp_path, "content": "MCP write test content",
            })
            assert "Written" in result
            with open(tmp_path, "r") as f:
                assert f.read() == "MCP write test content"
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)

    async def test_path_traversal_prevented(self, adapter):
        result = await adapter.call_tool("read_file",
                                          {"path": "../../../etc/passwd"})
        assert "Error" in result

    async def test_call_unknown_tool(self, adapter):
        result = await adapter.call_tool("unknown_tool", {})
        assert "Error" in result

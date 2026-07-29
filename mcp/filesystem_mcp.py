import os
import logging
from mcp.base import MCPAdapter

logger = logging.getLogger(__name__)

FILESYSTEM_TOOLS = [
    {
        "name": "read_file",
        "description": "读取文件内容",
        "parameters": {
            "path": {"type": "string", "description": "文件路径"},
            "encoding": {"type": "string", "description": "编码，默认 utf-8"},
        },
    },
    {
        "name": "write_file",
        "description": "写入文件",
        "parameters": {
            "path": {"type": "string", "description": "文件路径"},
            "content": {"type": "string", "description": "要写入的内容"},
            "encoding": {"type": "string", "description": "编码，默认 utf-8"},
        },
    },
    {
        "name": "list_directory",
        "description": "列出目录内容",
        "parameters": {
            "path": {"type": "string", "description": "目录路径"},
            "pattern": {"type": "string", "description": "文件匹配模式，如 *.py"},
        },
    },
]


class FilesystemMCPAdapter(MCPAdapter):
    """Filesystem MCP 适配器：将本地文件系统操作暴露为 MCP 工具。"""

    def __init__(self, base_dir: str = ".") -> None:
        self._base_dir = os.path.abspath(base_dir)

    def _resolve(self, path: str) -> str:
        """解析路径，对相对路径做安全检查，绝对路径直接使用。"""
        if os.path.isabs(path):
            return os.path.normpath(path)
        full = os.path.normpath(os.path.join(self._base_dir, path))
        if not full.startswith(self._base_dir):
            raise ValueError(f"Path traversal detected: {path}")
        return full

    def get_tools(self) -> list[dict]:
        return FILESYSTEM_TOOLS

    async def call_tool(self, name: str, args: dict) -> str:
        try:
            return await self._call_tool_impl(name, args)
        except ValueError as e:
            return f"Error: {e}"
        except Exception as e:
            logger.exception("call_tool failed: %s", name)
            return f"Error: {e}"

    async def _call_tool_impl(self, name: str, args: dict) -> str:
        if name == "read_file":
            path = self._resolve(args.get("path", ""))
            encoding = args.get("encoding", "utf-8")
            try:
                with open(path, "r", encoding=encoding) as f:
                    return f.read()
            except FileNotFoundError:
                return f"Error: file not found: {path}"

        if name == "write_file":
            path = args.get("path", "")
            content = args.get("content", "")
            encoding = args.get("encoding", "utf-8")
            full_path = self._resolve(path)
            os.makedirs(os.path.dirname(full_path) or ".", exist_ok=True)
            with open(full_path, "w", encoding=encoding) as f:
                f.write(content)
            return f"Written to {path}"

        if name == "list_directory":
            path = self._resolve(args.get("path", "."))
            pattern = args.get("pattern", "")
            try:
                entries = os.listdir(path)
                if pattern:
                    import fnmatch
                    entries = [e for e in entries if fnmatch.fnmatch(e, pattern)]
                return "\n".join(sorted(entries))
            except FileNotFoundError:
                return f"Error: directory not found: {path}"

        logger.warning("FilesystemMCPAdapter: unknown tool=%s", name)
        return f"Error: unknown tool '{name}'"

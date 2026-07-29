import logging
from mcp.base import MCPAdapter

logger = logging.getLogger(__name__)

BROWSER_TOOLS = [
    {
        "name": "browse_url",
        "description": "打开 URL 并提取页面文本内容",
        "parameters": {
            "url": {"type": "string", "description": "要访问的 URL"},
            "timeout_ms": {"type": "integer", "description": "超时毫秒数，默认 30000"},
        },
    },
    {
        "name": "extract_text",
        "description": "从已打开的页面中提取纯文本内容",
        "parameters": {
            "selector": {"type": "string", "description": "CSS 选择器，默认提取 body 内容"},
        },
    },
]


class BrowserMCPAdapter(MCPAdapter):
    """浏览器 MCP 适配器：将 Playwright 操作暴露为 MCP 工具。"""

    def __init__(self, playwright_manager) -> None:
        self._pw = playwright_manager

    def get_tools(self) -> list[dict]:
        return BROWSER_TOOLS

    async def call_tool(self, name: str, args: dict) -> str:
        if name == "browse_url":
            url = args.get("url", "")
            timeout = args.get("timeout_ms")
            if not url:
                return "Error: url is required"
            result = await self._pw.fetch_page_text(url)
            return result or "(empty page)"

        if name == "extract_text":
            return "Extract text from current page (not implemented for stateless mode)"

        logger.warning("BrowserMCPAdapter: unknown tool=%s", name)
        return f"Error: unknown tool '{name}'"

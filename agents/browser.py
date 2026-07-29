from __future__ import annotations
import logging
from typing import TYPE_CHECKING
from agents.base import BaseAgent
from models.extraction import BrowserContent

if TYPE_CHECKING:
    from clients.playwright import PlaywrightManager
    from mcp.browser_mcp import BrowserMCPAdapter

logger = logging.getLogger(__name__)


class BrowserAgent(BaseAgent):
    """浏览器 Agent：打开 URL 并提取页面文本。支持通过 MCP 协议操作浏览器。"""

    def __init__(self, llm, pw: PlaywrightManager,
                 mcp_adapter: BrowserMCPAdapter | None = None) -> None:
        super().__init__(llm)
        self._pw = pw
        self._mcp = mcp_adapter

    @property
    def mcp_tools(self) -> list[dict]:
        """返回 MCP 工具列表（v5）。"""
        if self._mcp:
            return self._mcp.get_tools()
        return []

    async def execute(self, *, url: str) -> BrowserContent:
        logger.info("BrowserAgent: url=%s", url)
        text = await self._pw.fetch_page_text(url)
        return BrowserContent(url=url, text=text)

    async def execute_mcp(self, tool_name: str, args: dict) -> str:
        """通过 MCP 协议执行浏览器操作（v5）。"""
        if not self._mcp:
            return "Error: MCP not enabled"
        return await self._mcp.call_tool(tool_name, args)

    async def fetch_multiple(self, urls: list[str]) -> list[BrowserContent]:
        results = []
        for url in urls:
            content = await self.execute(url=url)
            results.append(content)
        return results

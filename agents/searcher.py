import logging
from agents.base import BaseAgent
from clients.search import SearchClient
from models.search import SearchResultItem

logger = logging.getLogger(__name__)


class SearcherAgent(BaseAgent):
    """搜索 Agent：为每个 SubQuestion 搜索 URL，支持 GitHub 代码搜索（v5 MCP）。"""

    def __init__(self, llm, search_client: SearchClient,
                 github_mcp=None) -> None:
        super().__init__(llm)
        self._search = search_client
        self._github_mcp = github_mcp

    @property
    def mcp_tools(self) -> list[dict]:
        """返回 MCP 工具列表（v5）。"""
        if self._github_mcp:
            return self._github_mcp.get_tools()
        return []

    async def execute(self, *, query: str, max_results: int = 5) -> list[SearchResultItem]:
        logger.info("SearcherAgent: query=%s, max_results=%d", query, max_results)
        raw_results = await self._search.search(query, max_results)
        items = [
            SearchResultItem(title=r.title, url=r.url, snippet=r.snippet)
            for r in raw_results
        ]

        # GitHub code search via MCP (v5)
        if self._github_mcp:
            try:
                github_result = await self._github_mcp.call_tool(
                    "search_code", {"query": query, "per_page": 3},
                )
                if github_result and not github_result.startswith("Error"):
                    for line in github_result.split("\n"):
                        line = line.strip()
                        if line.startswith("- "):
                            repo_path = line[2:]
                            items.append(SearchResultItem(
                                title=f"[GitHub] {repo_path}",
                                url=f"https://github.com/{repo_path}",
                                snippet="GitHub code search result",
                            ))
            except Exception:
                logger.exception("GitHub MCP search failed, continuing with web results")

        logger.info("SearcherAgent: got %d results", len(items))
        return items

    async def execute_github_search(self, query: str,
                                     language: str = "") -> list[SearchResultItem]:
        """专门搜索 GitHub 代码（v5）。"""
        if not self._github_mcp:
            return []
        args = {"query": query, "per_page": 5}
        if language:
            args["language"] = language
        try:
            result = await self._github_mcp.call_tool("search_code", args)
        except Exception:
            logger.exception("GitHub MCP search failed")
            return []
        items = []
        for line in result.split("\n"):
            line = line.strip()
            if line.startswith("- "):
                repo_path = line[2:]
                items.append(SearchResultItem(
                    title=f"[GitHub] {repo_path}",
                    url=f"https://github.com/{repo_path}",
                    snippet="GitHub code search result",
                ))
        return items

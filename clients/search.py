import logging
from dataclasses import dataclass, field
from config import settings

logger = logging.getLogger(__name__)


@dataclass
class SearchResult:
    title: str
    url: str
    snippet: str

    def to_dict(self) -> dict:
        return {"title": self.title, "url": self.url, "snippet": self.snippet}


class SearchClient:
    """搜索适配器：支持 Tavily / Brave，统一输出 SearchResult 列表。"""

    def __init__(self) -> None:
        self._provider = settings.search_provider

    async def search(self, query: str, max_results: int = 5) -> list[SearchResult]:
        if self._provider == "brave":
            return await self._search_brave(query, max_results)
        return await self._search_tavily(query, max_results)

    async def _search_tavily(self, query: str, max_results: int) -> list[SearchResult]:
        from tavily import TavilyClient
        client = TavilyClient(api_key=settings.tavily_api_key)
        try:
            response = client.search(query=query, max_results=max_results, include_raw_content=False)
        except Exception:
            logger.exception("Tavily search failed for query: %s", query)
            return []
        results = []
        for r in response.get("results", []):
            results.append(SearchResult(
                title=r.get("title", ""),
                url=r.get("url", ""),
                snippet=r.get("content", ""),
            ))
        logger.info("Tavily search: query=%s, results=%d", query, len(results))
        return results

    async def _search_brave(self, query: str, max_results: int) -> list[SearchResult]:
        import httpx
        headers = {
            "Accept": "application/json",
            "Accept-Encoding": "gzip",
            "X-Subscription-Token": settings.brave_api_key,
        }
        async with httpx.AsyncClient() as client:
            try:
                resp = await client.get(
                    "https://api.search.brave.com/res/v1/web/search",
                    params={"q": query, "count": max_results},
                    headers=headers,
                    timeout=15,
                )
                resp.raise_for_status()
                data = resp.json()
            except Exception:
                logger.exception("Brave search failed for query: %s", query)
                return []
        results = []
        for r in data.get("web", {}).get("results", []):
            results.append(SearchResult(
                title=r.get("title", ""),
                url=r.get("url", ""),
                snippet=r.get("description", ""),
            ))
        logger.info("Brave search: query=%s, results=%d", query, len(results))
        return results

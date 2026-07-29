import logging
import httpx
from mcp.base import MCPAdapter

logger = logging.getLogger(__name__)

GITHUB_TOOLS = [
    {
        "name": "search_repositories",
        "description": "搜索 GitHub 仓库",
        "parameters": {
            "query": {"type": "string", "description": "搜索关键词"},
            "per_page": {"type": "integer", "description": "每页结果数，默认 5"},
        },
    },
    {
        "name": "search_code",
        "description": "在 GitHub 上搜索代码",
        "parameters": {
            "query": {"type": "string", "description": "代码搜索关键词"},
            "language": {"type": "string", "description": "编程语言过滤，如 python"},
            "per_page": {"type": "integer", "description": "每页结果数，默认 5"},
        },
    },
    {
        "name": "get_file_content",
        "description": "获取仓库中的文件内容",
        "parameters": {
            "owner": {"type": "string", "description": "仓库所有者"},
            "repo": {"type": "string", "description": "仓库名"},
            "path": {"type": "string", "description": "文件路径"},
            "ref": {"type": "string", "description": "分支名，默认 main"},
        },
    },
]

GITHUB_API_BASE = "https://api.github.com"


class GitHubMCPAdapter(MCPAdapter):
    """GitHub MCP 适配器：将 GitHub REST API 暴露为 MCP 工具。"""

    def __init__(self, token: str = "") -> None:
        self._token = token
        self._headers = {
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "deep-research-agent/1.0",
        }
        if token:
            self._headers["Authorization"] = f"Bearer {token}"

    def get_tools(self) -> list[dict]:
        return GITHUB_TOOLS

    async def call_tool(self, name: str, args: dict) -> str:
        if name == "search_repositories":
            return await self._search("repositories", args)
        if name == "search_code":
            return await self._search("code", args)
        if name == "get_file_content":
            return await self._get_file(args)
        logger.warning("GitHubMCPAdapter: unknown tool=%s", name)
        return f"Error: unknown tool '{name}'"

    async def _search(self, search_type: str, args: dict) -> str:
        query = args.get("query", "")
        if not query:
            return "Error: query is required"
        per_page = args.get("per_page", 5)

        params = {"q": query, "per_page": min(per_page, 30)}
        if search_type == "code" and args.get("language"):
            params["q"] = f"{query} language:{args['language']}"

        url = f"{GITHUB_API_BASE}/search/{search_type}"
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.get(url, params=params, headers=self._headers)
                resp.raise_for_status()
                data = resp.json()
        except Exception as e:
            logger.exception("GitHub search failed: %s", query)
            return f"Error: {e}"

        items = data.get("items", [])
        lines = []
        for item in items[:per_page]:
            if search_type == "repositories":
                lines.append(f"- {item['full_name']}: {item.get('description', '')} "
                             f"(stars: {item.get('stargazers_count', 0)})")
            else:
                repo = item.get("repository", {}).get("full_name", "")
                path = item.get("path", "")
                lines.append(f"- {repo}/{path}")
        return "\n".join(lines) or "(no results)"

    async def _get_file(self, args: dict) -> str:
        owner = args.get("owner", "")
        repo = args.get("repo", "")
        path = args.get("path", "")
        ref = args.get("ref", "main")
        if not all([owner, repo, path]):
            return "Error: owner, repo, path are required"

        url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/contents/{path}"
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.get(url, params={"ref": ref}, headers=self._headers)
                resp.raise_for_status()
                data = resp.json()
        except Exception as e:
            logger.exception("GitHub get file failed: %s/%s/%s", owner, repo, path)
            return f"Error: {e}"

        import base64
        content = data.get("content", "")
        encoding = data.get("encoding", "utf-8")
        if encoding == "base64":
            try:
                content = base64.b64decode(content).decode("utf-8")
            except Exception:
                content = "(binary content)"
        return content[:10000]

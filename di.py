"""依赖注入：组装所有 agent 和依赖。"""

from __future__ import annotations
from typing import TYPE_CHECKING
from config import settings
from clients.llm import DeepSeekClient
from clients.search import SearchClient
from clients.playwright import PlaywrightManager
from agents.planner import PlannerAgent
from agents.searcher import SearcherAgent
from agents.browser import BrowserAgent
from agents.extractor import ExtractorAgent
from agents.reporter import ReporterAgent
from agents.memory import MemoryAgent
from agents.reflector import ReflectorAgent
from orchestrator import ResearchOrchestrator

if TYPE_CHECKING:
    from clients.chroma import ChromaClient

_llm: DeepSeekClient | None = None
_search: SearchClient | None = None
_pw: PlaywrightManager | None = None
_chroma = None
_memory: MemoryAgent | None = None
_reflector: ReflectorAgent | None = None
_mcp_adapters: list = []
_orchestrator: ResearchOrchestrator | None = None


def build_orchestrator() -> ResearchOrchestrator:
    global _llm, _search, _pw, _chroma, _memory, _reflector, _mcp_adapters, _orchestrator
    if _orchestrator is not None:
        return _orchestrator

    from clients.chroma import ChromaClient

    _llm = DeepSeekClient()
    _search = SearchClient()
    _pw = PlaywrightManager()
    _chroma = ChromaClient()
    _memory = MemoryAgent(_llm, _chroma)
    _reflector = ReflectorAgent(_llm)

    _mcp_adapters = _build_mcp_adapters()

    browser_mcp = None
    github_mcp = None
    for adapter in _mcp_adapters:
        adapter_name = type(adapter).__name__
        if adapter_name == "BrowserMCPAdapter":
            browser_mcp = adapter
        elif adapter_name == "GitHubMCPAdapter":
            github_mcp = adapter

    planner = PlannerAgent(_llm)
    searcher = SearcherAgent(_llm, _search, github_mcp=github_mcp)
    browser = BrowserAgent(_llm, _pw, mcp_adapter=browser_mcp)
    extractor = ExtractorAgent(_llm)
    reporter = ReporterAgent(_llm)

    _orchestrator = ResearchOrchestrator(
        planner=planner,
        searcher=searcher,
        browser=browser,
        extractor=extractor,
        reporter=reporter,
        memory=_memory,
        reflector=_reflector,
        mcp_adapters=_mcp_adapters,
    )
    return _orchestrator


def _build_mcp_adapters() -> list:
    """根据配置构建 MCP 适配器（v5）。"""
    adapters = []
    if not settings.mcp_enabled:
        return adapters

    if settings.mcp_browser_enabled:
        from mcp.browser_mcp import BrowserMCPAdapter
        adapters.append(BrowserMCPAdapter(_pw))

    if settings.mcp_filesystem_enabled:
        from mcp.filesystem_mcp import FilesystemMCPAdapter
        adapters.append(FilesystemMCPAdapter(
            base_dir=settings.mcp_filesystem_base_dir,
        ))

    if settings.mcp_github_enabled:
        from mcp.github_mcp import GitHubMCPAdapter
        adapters.append(GitHubMCPAdapter(token=settings.github_token))

    return adapters

import time
import logging
from models.research import ResearchPlan, ResearchStatus, SubQuestion
from models.extraction import ExtractedFact
from models.report import ResearchReport
from agents.planner import PlannerAgent
from agents.searcher import SearcherAgent
from agents.browser import BrowserAgent
from agents.extractor import ExtractorAgent
from agents.reporter import ReporterAgent

logger = logging.getLogger(__name__)


class ResearchOrchestrator:
    """核心编排器：协调 Plan → Iterative Research → Reflect → Report 全流程。
    支持 MCP 工具发现和注册（v5）。"""

    def __init__(
        self,
        planner: PlannerAgent,
        searcher: SearcherAgent,
        browser: BrowserAgent,
        extractor: ExtractorAgent,
        reporter: ReporterAgent,
        memory=None,   # MemoryAgent (v2)
        reflector=None,  # ReflectorAgent (v3)
        mcp_adapters: list | None = None,  # MCP adapters (v5)
    ) -> None:
        self._planner = planner
        self._searcher = searcher
        self._browser = browser
        self._extractor = extractor
        self._reporter = reporter
        self._memory = memory
        self._reflector = reflector
        self._mcp_adapters = mcp_adapters or []

    def discover_mcp_tools(self) -> list[dict]:
        """发现所有已注册的 MCP 工具（v5）。"""
        tools = []
        for adapter in self._mcp_adapters:
            for tool in adapter.get_tools():
                tool["adapter"] = adapter
                tools.append(tool)
        logger.info("MCP tool discovery: %d tools from %d adapters",
                     len(tools), len(self._mcp_adapters))
        return tools

    async def call_mcp_tool(self, name: str, args: dict) -> str:
        """调用指定的 MCP 工具（v5）。"""
        for adapter in self._mcp_adapters:
            for tool in adapter.get_tools():
                if tool["name"] == name:
                    return await adapter.call_tool(name, args)
        return f"Error: MCP tool '{name}' not found"

    async def research(self, query: str, max_iterations: int = 3,
                       max_sub_questions: int = 5) -> ResearchReport:
        start_time = time.time()

        # ── Phase 1: PLAN ──
        logger.info("Phase 1: PLAN — query=%s", query)
        plan = await self._planner.execute(query=query, max_sub_questions=max_sub_questions)
        plan.status = ResearchStatus.RESEARCHING

        # ── Phase 2: ITERATIVE LOOP ──
        all_facts: list[ExtractedFact] = []
        seen_urls: set[str] = set()
        total_sources = 0

        for iteration in range(1, max_iterations + 1):
            plan.current_iteration = iteration
            logger.info("Phase 2: ITERATION %d/%d", iteration, max_iterations)

            pending = [sq for sq in plan.sub_questions if not sq.completed]
            pending.sort(key=lambda sq: sq.priority)

            if not pending:
                logger.info("No pending sub-questions, stopping loop")
                break

            new_facts_this_iteration = 0
            for sq in pending:
                # SEARCH
                search_results = await self._searcher.execute(query=sq.question)
                urls = [r.url for r in search_results]

                # URL dedup
                if self._memory:
                    new_urls = [u for u in urls if not self._memory.has_url(u)]
                else:
                    new_urls = [u for u in urls if u not in seen_urls]

                if not new_urls:
                    logger.info("No new URLs for sub_question=%s, skipping", sq.id)
                    sq.completed = True
                    continue

                # BROWSE
                for url in new_urls[:3]:
                    if self._memory:
                        self._memory.mark_url_seen(url)
                    else:
                        seen_urls.add(url)

                    content = await self._browser.execute(url=url)
                    if not content.text:
                        continue

                    total_sources += 1

                    # EXTRACT
                    facts = await self._extractor.execute(
                        sub_question_id=sq.id,
                        sub_question=sq.question,
                        page_title=content.title,
                        page_url=content.url,
                        page_text=content.text,
                    )

                    # Dedup + accumulate
                    if self._memory:
                        added = self._memory.add_facts(facts)
                        new_facts_this_iteration += added
                    else:
                        for f in facts:
                            if f.fact not in {ef.fact for ef in all_facts}:
                                all_facts.append(f)
                                new_facts_this_iteration += 1

                sq.completed = True
                if self._memory:
                    sq.facts_count = len([f for f in self._memory.get_all_facts()
                                          if f.sub_question_id == sq.id])
                else:
                    sq.facts_count = len([f for f in all_facts if f.sub_question_id == sq.id])
                sq.source_count = sum(1 for f in (self._memory.get_all_facts() if self._memory else all_facts)
                                      if f.sub_question_id == sq.id and f.source.url)

            # ── Phase 2.5: REFLECTION (v3) ──
            if self._reflector:
                logger.info("Phase 2.5: REFLECTION — iteration=%d", iteration)
                current_facts = self._memory.get_all_facts() if self._memory else all_facts
                reflection = await self._reflector.execute(
                    query=query,
                    plan=plan,
                    facts=current_facts,
                    max_iterations=max_iterations,
                )

                if not reflection.should_continue:
                    logger.info("Reflector decided to stop: coverage=%.2f",
                                reflection.overall_coverage)
                    break

                if reflection.new_sub_questions:
                    next_id = len(plan.sub_questions) + 1
                    for sq_data in reflection.new_sub_questions:
                        plan.sub_questions.append(SubQuestion(
                            id=f"sq-{next_id}",
                            question=sq_data.get("question", ""),
                            priority=sq_data.get("priority", 99),
                        ))
                        next_id += 1
                    logger.info("Reflector added %d new sub-questions",
                                len(reflection.new_sub_questions))

            if new_facts_this_iteration == 0:
                logger.info("No new facts in iteration %d, auto-stopping", iteration)
                break

        # Collect facts from memory if available
        if self._memory:
            all_facts = self._memory.get_all_facts()

        # ── Phase 3: REPORT ──
        logger.info("Phase 3: REPORT — facts=%d", len(all_facts))
        sub_questions_summary = "\n".join(
            f"- [{'OK' if sq.completed else '  '}] {sq.question} (facts: {sq.facts_count}, sources: {sq.source_count})"
            for sq in plan.sub_questions
        )

        duration = time.time() - start_time
        plan.status = ResearchStatus.GENERATING_REPORT
        report = await self._reporter.execute(
            query=query,
            facts=all_facts,
            sub_questions_summary=sub_questions_summary,
            total_sources=total_sources,
            iterations=plan.current_iteration,
            duration_seconds=duration,
        )
        plan.status = ResearchStatus.COMPLETED
        logger.info("Research complete: duration=%.1fs, facts=%d, sources=%d",
                    duration, len(all_facts), total_sources)
        return report

import logging
from agents.base import BaseAgent
from models.extraction import ExtractedFact
from models.report import ResearchReport, ReportSection, Citation, ResearchStats
from prompts.reporter import REPORTER_SYSTEM_PROMPT, REPORTER_USER_PROMPT

logger = logging.getLogger(__name__)


class ReporterAgent(BaseAgent):
    """报告生成 Agent：将所有提取的事实综合为结构化 Markdown 报告。"""

    async def execute(self, *, query: str, facts: list[ExtractedFact],
                      sub_questions_summary: str, total_sources: int,
                      iterations: int, duration_seconds: float) -> ResearchReport:
        logger.info("ReporterAgent: facts=%d, sources=%d", len(facts), total_sources)

        # Build facts with source index
        sources_map = {}
        citations = []
        facts_with_sources_lines = []

        for i, f in enumerate(facts):
            url = f.source.url
            if url not in sources_map:
                idx = len(sources_map) + 1
                sources_map[url] = idx
                citations.append(Citation(index=idx, title=f.source.title, url=url))
            else:
                idx = sources_map[url]
            facts_with_sources_lines.append(f"[{idx}] {f.fact}")

        facts_text = "\n".join(facts_with_sources_lines) or "(无事实)"

        user_prompt = REPORTER_USER_PROMPT.format(
            query=query,
            facts_with_sources=facts_text,
            sub_questions_summary=sub_questions_summary,
        )
        markdown = await self.llm.chat(REPORTER_SYSTEM_PROMPT, user_prompt, temperature=0.5)

        # Build report structure
        sections = self._parse_sections(markdown)

        stats = ResearchStats(
            total_sources=total_sources,
            total_facts=len(facts),
            iterations=iterations,
            duration_seconds=duration_seconds,
        )

        report = ResearchReport(
            title=query,
            sections=sections,
            citations=citations,
            stats=stats,
        )
        logger.info("ReporterAgent: report generated, sections=%d", len(sections))
        return report

    @staticmethod
    def _parse_sections(markdown: str) -> list[ReportSection]:
        sections = []
        current_heading = "摘要"
        current_lines = []

        for line in markdown.split("\n"):
            if line.startswith("## "):
                if current_lines:
                    sections.append(ReportSection(
                        heading=current_heading,
                        content="\n".join(current_lines).strip(),
                    ))
                current_heading = line.lstrip("#").strip()
                current_lines = []
            else:
                current_lines.append(line)

        if current_lines:
            sections.append(ReportSection(
                heading=current_heading,
                content="\n".join(current_lines).strip(),
            ))

        return sections

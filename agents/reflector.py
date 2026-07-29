import json
import logging
from agents.base import BaseAgent
from models.research import ResearchPlan, SubQuestion
from models.reflection import ReflectionResult
from prompts.reflector import REFLECTOR_SYSTEM_PROMPT, REFLECTOR_USER_PROMPT

logger = logging.getLogger(__name__)


class ReflectorAgent(BaseAgent):
    """反思 Agent：评估研究覆盖率、识别知识空白、决定是否继续深入。"""

    async def execute(self, *, query: str, plan: ResearchPlan,
                      facts: list, max_iterations: int) -> ReflectionResult:
        logger.info("ReflectorAgent: iter=%d/%d, sub_questions=%d, facts=%d",
                     plan.current_iteration, max_iterations,
                     len(plan.sub_questions), len(facts))

        sub_summary_lines = []
        for sq in plan.sub_questions:
            status = "done" if sq.completed else "pending"
            sub_summary_lines.append(
                f"- [{status}] {sq.question} (facts: {sq.facts_count}, sources: {sq.source_count})"
            )
        sub_summary = "\n".join(sub_summary_lines)

        facts_summary_lines = []
        for f in facts[:20]:
            conf = getattr(f, "confidence", "?")
            url = getattr(f.source, "url", "") if hasattr(f, "source") else ""
            short_url = url[:60] if url else ""
            facts_summary_lines.append(f"  [{conf}] {f.fact}  ← {short_url}")
        facts_summary = "\n".join(facts_summary_lines) or "(无事实)"

        user_prompt = REFLECTOR_USER_PROMPT.format(
            query=query,
            current_iteration=plan.current_iteration,
            max_iterations=max_iterations,
            sub_questions_summary=sub_summary,
            facts_summary=facts_summary,
        )
        raw = await self.llm.chat(REFLECTOR_SYSTEM_PROMPT, user_prompt, temperature=0.3)
        try:
            data = self._parse_json(raw)
        except (json.JSONDecodeError, ValueError) as e:
            logger.warning("ReflectorAgent: JSON parse failed, defaulting to stop. err=%s", e)
            return ReflectionResult(
                overall_coverage=0.0,
                coverage_assessment="无法解析反思结果",
                should_continue=False,
            )

        result = ReflectionResult(
            overall_coverage=data.get("overall_coverage", 0.0),
            coverage_assessment=data.get("coverage_assessment", ""),
            knowledge_gaps=data.get("knowledge_gaps", []),
            new_sub_questions=data.get("new_sub_questions", []),
            should_continue=data.get("should_continue", False),
        )
        logger.info("ReflectorAgent: coverage=%.2f, gaps=%d, new_sq=%d, continue=%s",
                     result.overall_coverage, len(result.knowledge_gaps),
                     len(result.new_sub_questions), result.should_continue)
        return result

    @staticmethod
    def _parse_json(raw: str) -> dict:
        raw = raw.strip()
        if raw.startswith("```"):
            lines = raw.split("\n")
            raw = "\n".join(lines[1:]) if len(lines) > 1 else raw
            if raw.endswith("```"):
                raw = raw[:-3]
        return json.loads(raw)

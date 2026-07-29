import json
import logging
from agents.base import BaseAgent
from models.research import ResearchPlan, SubQuestion
from prompts.planner import PLANNER_SYSTEM_PROMPT, PLANNER_USER_PROMPT

logger = logging.getLogger(__name__)


class PlannerAgent(BaseAgent):
    """规划 Agent：分析用户查询，生成 ResearchPlan。"""

    async def execute(self, *, query: str, max_sub_questions: int = 5) -> ResearchPlan:
        logger.info("PlannerAgent: query=%s", query)
        user_prompt = PLANNER_USER_PROMPT.format(
            query=query, max_sub_questions=max_sub_questions,
        )
        raw = await self.llm.chat(PLANNER_SYSTEM_PROMPT, user_prompt, temperature=0.3)
        try:
            data = self._parse_json(raw)
        except (json.JSONDecodeError, ValueError) as e:
            logger.warning("PlannerAgent: JSON parse failed, using fallback. err=%s", e)
            data = {"sub_questions": [{"question": query, "priority": 1}]}

        sub_questions = []
        for i, sq in enumerate(data.get("sub_questions", [])):
            sub_questions.append(SubQuestion(
                id=f"sq-{i + 1}",
                question=sq.get("question", ""),
                priority=sq.get("priority", i + 1),
            ))

        plan = ResearchPlan(
            original_query=query,
            sub_questions=sub_questions,
            max_iterations=3,
        )
        logger.info("PlannerAgent: plan created, sub_questions=%d", len(sub_questions))
        return plan

    @staticmethod
    def _parse_json(raw: str) -> dict:
        raw = raw.strip()
        if raw.startswith("```"):
            lines = raw.split("\n")
            raw = "\n".join(lines[1:]) if len(lines) > 1 else raw
            if raw.endswith("```"):
                raw = raw[:-3]
        return json.loads(raw)

import json
import logging
from urllib.parse import urlparse
from agents.base import BaseAgent
from models.extraction import ExtractedFact, SourceInfo
from prompts.extractor import EXTRACTOR_SYSTEM_PROMPT, EXTRACTOR_USER_PROMPT

logger = logging.getLogger(__name__)


class ExtractorAgent(BaseAgent):
    """提取 Agent：从页面文本中提取结构化事实。"""

    async def execute(self, *, sub_question_id: str, sub_question: str,
                      page_title: str, page_url: str, page_text: str) -> list[ExtractedFact]:
        logger.info("ExtractorAgent: sub_question=%s, url=%s", sub_question, page_url)
        if not page_text or len(page_text) < 50:
            logger.info("ExtractorAgent: page text too short, skipping")
            return []

        domain = urlparse(page_url).netloc
        user_prompt = EXTRACTOR_USER_PROMPT.format(
            sub_question=sub_question,
            page_title=page_title,
            page_url=page_url,
            page_domain=domain,
            page_text=page_text[:12000],
        )
        raw = await self.llm.chat(EXTRACTOR_SYSTEM_PROMPT, user_prompt, temperature=0.2)
        try:
            data = self._parse_json(raw)
        except (json.JSONDecodeError, ValueError):
            logger.warning("ExtractorAgent: JSON parse failed")
            return []

        credibility = self._domain_credibility(domain)
        facts = []
        for f in data.get("facts", []):
            source = SourceInfo(
                title=page_title, url=page_url, domain=domain,
                credibility_score=credibility,
            )
            facts.append(ExtractedFact(
                fact=f.get("fact", ""),
                source=source,
                sub_question_id=sub_question_id,
                confidence=f.get("confidence", 0.7),
                conflicting_with=f.get("conflicting_with", []),
            ))
        logger.info("ExtractorAgent: extracted %d facts", len(facts))
        return facts

    @staticmethod
    def _domain_credibility(domain: str) -> float:
        if domain.endswith(".gov") or domain.endswith(".edu"):
            return 0.9
        if domain.endswith(".org"):
            return 0.75
        if "wikipedia" in domain:
            return 0.8
        return 0.5

    @staticmethod
    def _parse_json(raw: str) -> dict:
        raw = raw.strip()
        if raw.startswith("```"):
            lines = raw.split("\n")
            raw = "\n".join(lines[1:]) if len(lines) > 1 else raw
            if raw.endswith("```"):
                raw = raw[:-3]
        return json.loads(raw)

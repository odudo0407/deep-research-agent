import uuid
import logging
from agents.base import BaseAgent
from models.extraction import ExtractedFact

logger = logging.getLogger(__name__)


class MemoryAgent(BaseAgent):
    """记忆 Agent：URL 精确去重 + 语义事实去重 + 知识积累。

    注意：MemoryAgent 继承 BaseAgent 是为了接口统一，但不使用 LLM。
    """

    def __init__(self, llm, chroma_client) -> None:
        super().__init__(llm)
        self._chroma = chroma_client
        self._facts_cache: list[ExtractedFact] = []

    async def execute(self, **kwargs):
        raise NotImplementedError("Use individual methods instead")

    # ── URL 精确去重 ──

    def has_url(self, url: str) -> bool:
        return self._chroma.has_url(url)

    def mark_url_seen(self, url: str) -> None:
        self._chroma.mark_url_seen(url)

    # ── 语义事实去重 ──

    def is_duplicate(self, fact_text: str, threshold: float = 0.85) -> bool:
        similar = self._chroma.query_similar(fact_text, threshold=threshold)
        return len(similar) > 0

    # ── 知识积累 ──

    def add_facts(self, facts: list[ExtractedFact]) -> int:
        """添加新事实到记忆，返回新增数量。"""
        new_count = 0
        chroma_docs = []
        for f in facts:
            if self.is_duplicate(f.fact):
                continue
            fid = str(uuid.uuid4())[:8]
            chroma_docs.append({
                "id": fid,
                "fact": f.fact,
                "url": f.source.url,
                "sub_question_id": f.sub_question_id,
                "confidence": f.confidence,
            })
            self._facts_cache.append(f)
            new_count += 1

        if chroma_docs:
            self._chroma.add_facts(chroma_docs)

        logger.info("MemoryAgent: added %d new facts (skipped %d duplicates)",
                    new_count, len(facts) - new_count)
        return new_count

    def get_all_facts(self) -> list[ExtractedFact]:
        return list(self._facts_cache)

import logging
import chromadb
from chromadb.config import Settings as ChromaSettings
from config import settings

logger = logging.getLogger(__name__)


class ChromaClient:
    """ChromaDB 客户端封装：嵌入 + 语义检索。"""

    def __init__(self, collection_name: str = "research_facts") -> None:
        self._client = chromadb.PersistentClient(
            path=settings.chroma_persist_directory,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self._collection = self._client.get_or_create_collection(collection_name)
        self._url_collection = self._client.get_or_create_collection("seen_urls")
        logger.info("ChromaDB initialized: path=%s", settings.chroma_persist_directory)

    def add_facts(self, facts: list[dict]) -> None:
        """向 collection 添加事实文档（含嵌入）。"""
        if not facts:
            return
        ids = []
        documents = []
        metadatas = []
        for i, f in enumerate(facts):
            ids.append(f.get("id", f"fact-{i}"))
            documents.append(f.get("fact", ""))
            metadatas.append({
                "url": f.get("url", ""),
                "sub_question_id": f.get("sub_question_id", ""),
                "confidence": f.get("confidence", 0.7),
            })
        try:
            self._collection.add(ids=ids, documents=documents, metadatas=metadatas)
            logger.info("ChromaDB: added %d facts", len(facts))
        except Exception:
            logger.exception("ChromaDB add_facts failed")

    def query_similar(self, text: str, threshold: float = 0.85, n_results: int = 5) -> list[str]:
        """查询与给定文本语义相似的已存事实 ID 列表。"""
        try:
            results = self._collection.query(query_texts=[text], n_results=n_results)
        except Exception:
            logger.exception("ChromaDB query_similar failed")
            return []
        matched = []
        if results and results["distances"] and results["distances"][0]:
            for i, dist in enumerate(results["distances"][0]):
                if dist >= threshold:
                    matched.append(results["ids"][0][i])
        return matched

    def mark_url_seen(self, url: str) -> None:
        try:
            self._url_collection.add(ids=[url], documents=[url])
        except Exception:
            pass

    def has_url(self, url: str) -> bool:
        try:
            result = self._url_collection.get(ids=[url])
            return len(result["ids"]) > 0
        except Exception:
            return False

    def clear(self) -> None:
        """清空 collection（用于测试）。"""
        try:
            self._client.delete_collection("research_facts")
            self._client.delete_collection("seen_urls")
            self._collection = self._client.get_or_create_collection("research_facts")
            self._url_collection = self._client.get_or_create_collection("seen_urls")
        except Exception:
            pass

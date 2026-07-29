import logging
from abc import ABC, abstractmethod
from clients.llm import DeepSeekClient

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """所有 Agent 的抽象基类。"""

    def __init__(self, llm: DeepSeekClient) -> None:
        self._llm = llm

    @property
    def llm(self) -> DeepSeekClient:
        return self._llm

    @abstractmethod
    async def execute(self, **kwargs):
        """执行 Agent 核心逻辑，子类必须实现。"""
        ...

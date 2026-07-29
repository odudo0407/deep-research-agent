from abc import ABC, abstractmethod


class MCPAdapter(ABC):
    """MCP 适配器抽象基类：定义统一的工具发现和调用接口。"""

    @abstractmethod
    def get_tools(self) -> list[dict]:
        """返回此适配器提供的工具列表。

        每个工具是一个 dict：{"name": str, "description": str, "parameters": dict}
        """
        ...

    @abstractmethod
    async def call_tool(self, name: str, args: dict) -> str:
        """调用指定工具并返回字符串结果。"""
        ...

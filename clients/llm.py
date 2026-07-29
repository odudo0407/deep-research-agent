import logging
from openai import AsyncOpenAI
from config import settings

logger = logging.getLogger(__name__)


class DeepSeekClient:
    """DeepSeek LLM 客户端封装，兼容 OpenAI SDK。"""

    def __init__(self) -> None:
        self._client = AsyncOpenAI(
            api_key=settings.deepseek_api_key,
            base_url=settings.deepseek_base_url,
        )
        self._model = settings.deepseek_model

    async def chat(
        self,
        system_prompt: str,
        user_prompt: str,
        *,
        temperature: float = 0.3,
        max_tokens: int = 4000,
    ) -> str:
        """发送 chat 请求并返回文本响应。"""
        logger.info("LLM call: model=%s, system_len=%d, user_len=%d",
                     self._model, len(system_prompt), len(user_prompt))
        response = await self._client.chat.completions.create(
            model=self._model,
            temperature=temperature,
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        content = response.choices[0].message.content or ""
        logger.info("LLM response: len=%d", len(content))
        return content

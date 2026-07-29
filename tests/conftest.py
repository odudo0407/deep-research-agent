import pytest
from unittest.mock import AsyncMock, MagicMock


@pytest.fixture
def mock_llm() -> AsyncMock:
    """返回 mock 的 DeepSeekClient。"""
    llm = AsyncMock()
    llm.chat = AsyncMock(return_value='{"result": "mocked"}')
    return llm


@pytest.fixture
def mock_search_client() -> AsyncMock:
    """返回 mock 的 SearchClient。"""
    sc = AsyncMock()
    sc.search = AsyncMock(return_value=[])
    return sc


@pytest.fixture
def mock_playwright() -> AsyncMock:
    """返回 mock 的 PlaywrightManager。"""
    pw = AsyncMock()
    pw.fetch_page_text = AsyncMock(return_value="This is a mock page text that provides content for testing the browser agent. It needs to be at least fifty characters long to pass the extractor minimum text length check.")
    return pw

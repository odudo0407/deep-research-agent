import asyncio
import logging
from playwright.async_api import async_playwright, Browser, Page
from config import settings

logger = logging.getLogger(__name__)


class PlaywrightManager:
    """Playwright 浏览器生命周期管理器。支持延迟启动 + 启动失败优雅降级。"""

    def __init__(self) -> None:
        self._playwright = None
        self._browser: Browser | None = None
        self._started = False
        self._semaphore = asyncio.Semaphore(settings.max_concurrent_browsers)

    async def start(self) -> None:
        if self._started:
            return
        try:
            self._playwright = await async_playwright().start()
            self._browser = await self._playwright.chromium.launch(
                headless=settings.playwright_headless,
            )
            self._started = True
            logger.info("Playwright browser started (headless=%s)", settings.playwright_headless)
        except NotImplementedError:
            logger.warning(
                "Playwright unavailable on this platform (asyncio subprocess not supported). "
                "Browser features will be skipped."
            )
            self._browser = None
            self._started = True  # mark as "started" to avoid retry

    async def stop(self) -> None:
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()
        self._started = False
        logger.info("Playwright browser stopped")

    async def fetch_page_text(self, url: str) -> str:
        """打开 URL 并提取可见文本，支持并发限流。"""
        if not self._started:
            await self.start()
        if not self._browser:
            return ""
        async with self._semaphore:
            page: Page = await self._browser.new_page()
            try:
                await page.goto(url, wait_until="domcontentloaded",
                                timeout=settings.browser_timeout_ms)
                text = await page.inner_text("body")
                logger.info("Fetched page: url=%s, text_len=%d", url, len(text))
                return text
            except Exception:
                logger.exception("Failed to fetch page: %s", url)
                return ""
            finally:
                await page.close()

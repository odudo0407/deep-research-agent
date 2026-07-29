from __future__ import annotations
import sys
import asyncio
import logging
from typing import TYPE_CHECKING
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from starlette.responses import FileResponse
import os
from api.routes import router

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

if TYPE_CHECKING:
    from clients.playwright import PlaywrightManager

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

_pw: PlaywrightManager | None = None


async def get_playwright() -> PlaywrightManager:
    """延迟初始化 Playwright，避免启动时因事件循环不兼容而崩溃。"""
    global _pw
    if _pw is None:
        from clients.playwright import PlaywrightManager
        _pw = PlaywrightManager()
        try:
            await _pw.start()
            logger.info("Playwright browser started (lazy)")
        except Exception:
            logger.exception("Playwright start failed — browser features will be unavailable")
            _pw = None
    return _pw


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Deep Research Agent started")
    yield
    if _pw:
        await _pw.stop()
    logger.info("Deep Research Agent stopped")


app = FastAPI(
    title="Deep Research Agent",
    description="多阶段自主深度研究系统 API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)

# 前端静态文件：生产模式用 Vue build，开发模式有 static/ 兜底
frontend_dist = os.path.join(os.path.dirname(__file__), "frontend", "dist")
if os.path.isdir(frontend_dist):
    app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="frontend")
else:
    static_dir = os.path.join(os.path.dirname(__file__), "static")
    if os.path.isdir(static_dir):
        app.mount("/static", StaticFiles(directory=static_dir), name="static")

    @app.get("/")
    async def root():
        index_path = os.path.join(static_dir, "index.html")
        if os.path.isfile(index_path):
            return FileResponse(index_path)
        return {"message": "Deep Research Agent API", "docs": "/docs"}

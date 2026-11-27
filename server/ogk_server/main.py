"""Tạo ứng dụng FastAPI. Chạy: `uvicorn ogk_server.main:create_app --factory` (xem README để bật TLS)."""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import Engine

from .clock import Clock
from .config import Settings
from .context import AppContext
from .audit import ClientIpMiddleware
from . import field_crypto
from .db import init_db, make_engine, make_session_factory
from .ratelimit import RateLimitMiddleware, SlidingWindow
from .security_headers import SecurityHeadersMiddleware
from .retention import purge_loop
from .routers import admin, agent_ws, audit_log, auth, children, commands, enroll, events, missions, policy, reports, requests, sync
from .ws import ConnectionManager


def create_app(settings: Settings | None = None, clock: Clock | None = None, engine: Engine | None = None) -> FastAPI:
    settings = settings or Settings()
    settings.check_secret_key()
    field_crypto.configure(settings.secret_key, settings.data_key)
    engine = engine or make_engine(settings.database_url)
    ctx = AppContext(
        settings=settings,
        clock=clock or Clock(settings.timezone),
        session_factory=make_session_factory(engine),
        ws=ConnectionManager(),
        login_failures=SlidingWindow(limit=5, window_seconds=15 * 60),  # đề F5.1: khóa tạm sau 5 lần sai
        claim_attempts=SlidingWindow(limit=10, window_seconds=60),
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI):  # noqa: ANN202
        init_db(engine)
        field_crypto.encrypt_plaintext(engine)  # cơ sở dữ liệu từ trước F5.5: mã hóa các giá trị còn là chữ thường
        ctx.ws.bind_loop(asyncio.get_running_loop())
        task = asyncio.create_task(purge_loop(ctx)) if settings.run_background_jobs else None
        try:
            yield
        finally:
            if task is not None:
                task.cancel()

    app = FastAPI(
        title="OGK-Server",
        version="0.1.0",
        description="Máy chủ quản lý thời gian sử dụng màn hình của trẻ em: xác thực, ghép nối, chính sách, sự kiện, lệnh, báo cáo, nhật ký.",
        lifespan=lifespan,
    )
    app.state.ctx = ctx

    app.add_middleware(ClientIpMiddleware)
    app.add_middleware(RateLimitMiddleware, per_minute=settings.rate_limit_per_minute)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_methods=["*"],
        allow_headers=["*"],
        allow_credentials=True,  # cookie phiên khi web và máy chủ khác nguồn; chỉ các nguồn trong OGK_CORS_ORIGINS
    )
    app.add_middleware(SecurityHeadersMiddleware)  # thêm cuối cùng nên ngoài cùng: mọi trả lời, kể cả lỗi và preflight, đều có tiêu đề

    for module in (auth, children, enroll, policy, events, commands, requests, missions, reports, audit_log, sync, agent_ws, admin):
        app.include_router(module.router)

    @app.get("/healthz", tags=["meta"])
    def healthz() -> dict:
        return {"status": "ok"}

    return app

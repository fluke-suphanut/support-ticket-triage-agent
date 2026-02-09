from __future__ import annotations

from fastapi import FastAPI

from app.api.v1.routes_chat import router as chat_router
from app.api.v1.routes_health import router as health_router
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


def create_app() -> FastAPI:
    app = FastAPI(
        title="Support Ticket Triage Agent",
        version="1.0.0",
        description="AI agent API for triaging support tickets (homework).",
    )

    # Routers
    app.include_router(health_router)
    app.include_router(chat_router)

    @app.on_event("startup")
    def _startup():
        logger.info(f"Starting app env={settings.app_env} use_llm={settings.use_llm}")

    return app


app = create_app()

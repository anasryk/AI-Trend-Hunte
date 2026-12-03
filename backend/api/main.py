"""FastAPI application for AI Trend Hunter."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.middleware.cors import CORSMiddleware

from api.core.config import BACKEND_VERSION, Settings
from api.routes import career, health, research
from api.services.research_service import ArtifactError

LOGGER = logging.getLogger("ai_trend_hunter.api")


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create an API instance with optional explicit test/deployment settings."""
    app_settings = settings or Settings.from_environment()

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        LOGGER.info("Starting AI Trend Hunter API %s", app_settings.version)
        yield
        LOGGER.info("Stopping AI Trend Hunter API")

    application = FastAPI(
        title="AI Trend Hunter API",
        description=(
            "Read-only API over the saved AI Trend Hunter research dataset, "
            "cluster assignments, trends, and research-opportunity indicators. "
            "Annual counts describe a fixed-quota sample, not all arXiv output."
        ),
        version=app_settings.version or BACKEND_VERSION,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )
    application.state.settings = app_settings
    application.add_middleware(
        CORSMiddleware,
        allow_origins=list(app_settings.cors_origins),
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
    )
    application.include_router(health.router, prefix="/api")
    application.include_router(research.router, prefix="/api")
    application.include_router(career.router, prefix="/api")

    @application.exception_handler(ArtifactError)
    async def artifact_error_handler(
        _: Request, error: ArtifactError
    ) -> JSONResponse:
        LOGGER.error("Research artifact unavailable: %s", error)
        return JSONResponse(
            status_code=503,
            content={
                "detail": "Research data is temporarily unavailable.",
                "error": str(error),
            },
        )

    @application.get("/", tags=["health"], include_in_schema=False)
    def root() -> dict[str, str]:
        return {
            "service": "AI Trend Hunter API",
            "version": app_settings.version,
            "docs": "/docs",
        }

    return application


app = create_app()

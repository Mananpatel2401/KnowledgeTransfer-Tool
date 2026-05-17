"""FastAPI application factory and entry point.

This module creates and configures the FastAPI application instance,
registers routers, and sets up structured logging.

Usage:
    uvicorn app.main:app --reload
"""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    """Create and configure the FastAPI application.

    Returns:
        FastAPI: Configured application instance.
    """
    application = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="FOSS Knowledge Transfer Platform API",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # CORS — allow both frontends in development
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.get("/health", tags=["System"])
    async def health_check() -> dict[str, str]:
        """Return service health status."""
        return {"status": "healthy", "version": settings.APP_VERSION}

    logger.info(
        "Application started",
        extra={"app_name": settings.APP_NAME, "version": settings.APP_VERSION},
    )

    return application


app = create_app()

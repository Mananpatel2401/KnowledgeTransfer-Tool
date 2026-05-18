"""FastAPI application factory and entry point.

This module creates and configures the FastAPI application instance,
registers routers, sets up structured logging, middleware, and
exception handlers.

Usage:
    uvicorn app.main:app --reload
"""

import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.database import close_db, init_db
from app.logging_config import setup_logging

# Initialize structured logging
logger = setup_logging()


def create_app() -> FastAPI:
    """Create and configure the FastAPI application.

    Returns:
        FastAPI: Configured application instance with middleware,
        exception handlers, and registered routers.
    """

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        """Manage application startup and shutdown lifecycle."""
        logger.info("Starting application lifecycle")
        await init_db()
        yield
        await close_db()
        logger.info("Application shutdown complete")

    application = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="FOSS Knowledge Transfer Platform API",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    # ── CORS ──────────────────────────────────────────────
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Request ID + Timing Middleware ────────────────────
    @application.middleware("http")
    async def request_context_middleware(request: Request, call_next):
        """Inject request ID and measure request duration."""
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        start_time = time.perf_counter()

        response = await call_next(request)

        duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Response-Time-Ms"] = str(duration_ms)

        logger.info(
            "Request completed",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": str(request.url.path),
                "status_code": response.status_code,
                "duration_ms": duration_ms,
            },
        )

        return response

    # ── Global Exception Handler ─────────────────────────
    @application.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        """Catch unhandled exceptions and return structured error."""
        request_id = getattr(request.state, "request_id", "unknown")
        logger.error(
            "Unhandled exception",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": str(request.url.path),
                "error": str(exc),
                "error_type": type(exc).__name__,
            },
            exc_info=True,
        )
        return JSONResponse(
            status_code=500,
            content={
                "detail": "Internal server error",
                "request_id": request_id,
            },
        )

    # ── Routes ───────────────────────────────────────────
    @application.get("/health", tags=["System"])
    async def health_check() -> dict:
        """Return service health status.

        Returns:
            dict: Health status with version and service name.
        """
        return {
            "status": "healthy",
            "version": settings.APP_VERSION,
            "service": settings.APP_NAME,
        }

    @application.get("/api/v1/info", tags=["System"])
    async def system_info() -> dict:
        """Return system configuration info (non-sensitive).

        Returns:
            dict: System configuration details.
        """
        return {
            "app_name": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "qdrant_host": settings.QDRANT_HOST,
            "ollama_host": settings.OLLAMA_HOST,
        }

    # ── Register Routers ─────────────────────────────────
    from app.auth.router import router as auth_router
    from app.ingestion.router import router as ingestion_router
    from app.rag.router import router as rag_router
    application.include_router(auth_router)
    application.include_router(ingestion_router)
    application.include_router(rag_router)

    logger.info(
        "Application initialized",
        extra={
            "app_name": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "cors_origins": settings.CORS_ORIGINS,
        },
    )

    return application


app = create_app()

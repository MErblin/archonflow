"""
ArchonFlow — FastAPI Application.

Main entry point for the ArchonFlow API server.
Registers all routers, middleware, and lifespan events.

Run with:
    uv run uvicorn src.api.main:app --reload
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.core.config import get_settings
from src.core.logging import setup_logging

logger = logging.getLogger("archonflow.api")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """
    Application lifespan — startup and shutdown hooks.

    Startup:
        - Load settings
        - Configure logging
        - Initialize memory store
        - Initialize checkpoint manager

    Shutdown:
        - Gracefully close connections
    """
    settings = get_settings()
    setup_logging(settings)

    logger.info("🚀 ArchonFlow starting — env=%s", settings.app_env.value)

    # Initialize memory store
    from src.memory.store import get_memory_store

    try:
        await get_memory_store()
        logger.info("✅ Memory store initialized")
    except Exception as e:
        logger.warning("⚠️ Memory store initialization failed (continuing without memory): %s", e)

    # Initialize checkpoint manager
    from src.oversight.checkpoints import get_checkpoint_manager

    get_checkpoint_manager()
    logger.info("✅ Checkpoint manager initialized")

    logger.info("✅ ArchonFlow ready — API at http://%s:%d", settings.api_host, settings.api_port)

    yield  # Application runs here

    logger.info("🛑 ArchonFlow shutting down")


def create_app() -> FastAPI:
    """
    Create and configure the FastAPI application.

    Returns:
        Configured FastAPI application with all routers and middleware.
    """
    settings = get_settings()

    app = FastAPI(
        title="ArchonFlow",
        description=(
            "Multi-Agent Orchestration with Persistent Memory & Human Oversight. "
            "Built with Pydantic AI, Mem0, A2A + MCP protocols."
        ),
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Register routers
    from src.api.routes import router as system_router
    from src.oversight.router import router as oversight_router

    app.include_router(system_router, prefix="/api/v1")
    app.include_router(oversight_router, prefix="/api/v1")

    return app


# Application instance — used by uvicorn
app = create_app()

"""Atlas FastAPI application factory.

The application is a modular monolith.  Each router owns one domain module,
and shared services hold the business rules.  The factory wires middleware,
error handling, request identity and versioned routes.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import SQLAlchemyError

from app.api.v1 import (
    ai,
    auth,
    dashboard,
    gamification,
    health,
    learning_paths,
    onboarding,
    progress,
    projects,
    resources,
    sessions,
    tasks,
    topics,
    users,
)
from app.core.config import get_settings
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging
from app.core.middleware import RequestContextMiddleware
from app.db.base import Base
from app.db import models  # noqa: F401  # Register all ORM models.
from app.db.session import SessionLocal, engine
from app.services.gamification_service import seed_achievements

LOGGER = logging.getLogger("atlas.startup")

DESCRIPTION = (
    "Atlas is a human-controlled learning manager.  It organizes Topics, "
    "Resources, Learning Sessions, Learning Tasks, Projects and Learning Paths. "
    "The AI Mentor is advisory and never changes authoritative learner data."
)


def _prepare_database() -> None:
    """Create missing local tables and seed Achievement definitions.

    Production deployments use Alembic migrations.  The local helper keeps a
    fresh development database usable when the migration step is not run yet.
    A database outage is logged and does not stop the API process.
    """

    settings = get_settings()
    if not settings.auto_create_tables:
        return
    try:
        Base.metadata.create_all(bind=engine)
        with SessionLocal() as db:
            seed_achievements(db)
    except SQLAlchemyError as exc:
        LOGGER.warning(
            "Database preparation skipped: %s. Check DATABASE_URL and start PostgreSQL.",
            exc,
        )


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Prepare configured resources before requests are served."""

    configure_logging()
    _prepare_database()
    yield


def create_app() -> FastAPI:
    """Build and configure one Atlas API application."""

    settings = get_settings()
    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=DESCRIPTION,
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    register_exception_handlers(application)
    application.add_middleware(RequestContextMiddleware)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "X-CSRF-Token", "X-Idempotency-Key", "X-Request-ID"],
        expose_headers=["X-Request-ID", "X-CSRF-Token", "Idempotent-Replay", "Retry-After"],
        max_age=600,
    )

    for router in (
        health.router,
        auth.router,
        users.router,
        onboarding.router,
        topics.router,
        learning_paths.router,
        resources.router,
        sessions.router,
        tasks.router,
        projects.router,
        progress.router,
        gamification.router,
        dashboard.router,
        ai.router,
    ):
        application.include_router(router, prefix=settings.api_prefix)

    @application.get("/", tags=["Health"])
    def root() -> dict[str, str]:
        """Return a short service identity and documentation links."""

        return {
            "name": settings.app_name,
            "version": settings.app_version,
            "docs": "/docs",
            "health": f"{settings.api_prefix}/health",
        }

    return application


app = create_app()

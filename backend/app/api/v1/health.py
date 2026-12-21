"""Health-check endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError
from app.db.session import get_db

router = APIRouter(tags=["Health"])


@router.get("/health")
def health(db: Session = Depends(get_db)) -> dict:
    """Return API and database health."""

    settings = get_settings()
    try:
        db.execute(text("SELECT 1"))
        database = "ok"
    except Exception as exc:
        raise AppError(503, "database_unavailable", "The database is not available.") from exc
    backend = "postgresql" if settings.database_url.startswith("postgresql") else "sqlite"
    return {
        "status": "ok",
        "database": database,
        "backend": backend,
        "version": settings.app_version,
    }

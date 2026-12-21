"""Shared pytest fixtures for Atlas backend tests.

The environment is configured before Atlas imports so the application and
tests use one temporary SQLite database.  PostgreSQL-specific behavior is
documented in the test plan and exercised through the migration smoke test.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Iterator

import pytest

TEST_DB = Path(tempfile.gettempdir()) / f"atlas_pytest_{os.getpid()}.db"
os.environ["APP_ENV"] = "test"
os.environ["DEBUG"] = "true"
os.environ["DATABASE_URL"] = f"sqlite+pysqlite:///{TEST_DB.as_posix()}"
os.environ["AUTO_CREATE_TABLES"] = "false"
os.environ["AI_API_KEY"] = ""

from fastapi.testclient import TestClient  # noqa: E402

from app.core.rate_limit import limiter  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db import models  # noqa: E402,F401
from app.db.session import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.services.gamification_service import seed_achievements  # noqa: E402


@pytest.fixture(autouse=True)
def clean_database() -> Iterator[None]:
    """Recreate every table and seed Achievement definitions for one test."""

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_achievements(db)
    limiter.reset()
    yield


@pytest.fixture
def client() -> Iterator[TestClient]:
    """Return an HTTP client with application lifespan enabled."""

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def db_session() -> Iterator:
    """Return one database session for direct arrangement or inspection."""

    database = SessionLocal()
    try:
        yield database
    finally:
        database.close()


def register(
    client: TestClient,
    *,
    email: str = "learner@example.com",
    password: str = "atlaspass123",
    display_name: str = "Learner",
    timezone: str = "UTC",
) -> dict:
    """Register one learner and return its API representation."""

    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": password,
            "display_name": display_name,
            "timezone": timezone,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def csrf_headers(client: TestClient) -> dict[str, str]:
    """Return a CSRF header that matches the current cookie."""

    token = client.cookies.get("atlas_csrf")
    assert token, "The CSRF cookie is missing."
    return {"X-CSRF-Token": token}


def complete_onboarding(client: TestClient) -> None:
    """Skip onboarding for a test learner."""

    response = client.post(
        "/api/v1/onboarding/complete",
        json={"skip": True},
        headers=csrf_headers(client),
    )
    assert response.status_code == 200, response.text


def create_topic(client: TestClient, name: str, parent_topic_id: str | None = None) -> dict:
    """Create one Topic and return its API representation."""

    response = client.post(
        "/api/v1/topics",
        json={"name": name, "parent_topic_id": parent_topic_id},
        headers=csrf_headers(client),
    )
    assert response.status_code == 201, response.text
    return response.json()


def create_task(client: TestClient, topic_id: str, title: str = "Practice") -> dict:
    """Create one Learning Task and return its API representation."""

    response = client.post(
        "/api/v1/tasks",
        json={"topic_id": topic_id, "title": title},
        headers=csrf_headers(client),
    )
    assert response.status_code == 201, response.text
    return response.json()


def start_session(client: TestClient, topic_id: str, notes: str | None = None) -> dict:
    """Start one Learning Session and return its API representation."""

    response = client.post(
        "/api/v1/sessions",
        json={"topic_id": topic_id, "notes": notes},
        headers=csrf_headers(client),
    )
    assert response.status_code == 201, response.text
    return response.json()


def complete_session(
    client: TestClient,
    session_id: str,
    *,
    summary: str = "Recorded learning.",
    resource_ids: list[str] | None = None,
    task_ids: list[str] | None = None,
    idempotency_key: str | None = None,
) -> dict:
    """Complete one Learning Session and return its API representation."""

    headers = csrf_headers(client)
    if idempotency_key:
        headers["X-Idempotency-Key"] = idempotency_key
    response = client.post(
        f"/api/v1/sessions/{session_id}/complete",
        json={
            "summary": summary,
            "resource_ids": resource_ids or [],
            "task_ids": task_ids or [],
        },
        headers=headers,
    )
    assert response.status_code == 200, response.text
    return response.json()


def create_resource(client: TestClient, topic_ids: list[str], title: str = "Reference") -> dict:
    """Create one Resource and return its API representation."""

    response = client.post(
        "/api/v1/resources",
        json={"title": title, "resource_type": "article", "topic_ids": topic_ids},
        headers=csrf_headers(client),
    )
    assert response.status_code == 201, response.text
    return response.json()


def api_error(response) -> dict:
    """Return the canonical error object from one failed response."""

    assert "error" in response.json(), response.text
    return response.json()["error"]


def cleanup_database_file() -> None:
    """Remove the temporary test database file when it exists."""

    for suffix in ("", "-wal", "-shm"):
        candidate = Path(f"{TEST_DB}{suffix}")
        if candidate.exists():
            try:
                candidate.unlink()
            except OSError:
                pass


def pytest_sessionfinish(session, exitstatus) -> None:
    """Remove the temporary database after the full test session."""

    engine.dispose()
    cleanup_database_file()

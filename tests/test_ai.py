"""AI Mentor authorization, fallback and read-only behavior."""

from __future__ import annotations

import httpx
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.core.config import get_settings
from app.db.models import (
    LearningSession,
    Task,
    Topic,
    TopicProgress,
    UserAchievement,
    XpRecord,
)
from app.main import app
from app.services import ai_service
from tests.conftest import (
    api_error,
    complete_onboarding,
    complete_session,
    create_task,
    create_topic,
    csrf_headers,
    register,
    start_session,
)


def _authoritative_counts(db_session) -> tuple[int, ...]:
    """Return counts that AI must never change."""

    return (
        db_session.scalar(select(func.count(Topic.topic_id))) or 0,
        db_session.scalar(select(func.count(Task.task_id))) or 0,
        db_session.scalar(select(func.count(LearningSession.session_id))) or 0,
        db_session.scalar(select(func.count(TopicProgress.progress_id))) or 0,
        db_session.scalar(select(func.count(XpRecord.xp_record_id))) or 0,
        db_session.scalar(select(func.count(UserAchievement.user_id))) or 0,
    )


def test_workflow_e_ai_advisory_and_read_only(client: TestClient, db_session) -> None:
    """The AI Mentor returns fallback guidance and changes no learner data."""

    register(client)
    complete_onboarding(client)
    topic = create_topic(client, "Linear Algebra")
    create_task(client, topic["topic_id"], "Practice matrix multiplication")
    session = start_session(client, topic["topic_id"])
    complete_session(client, session["session_id"], summary="Reviewed eigenvalues.")

    before = _authoritative_counts(db_session)
    recap = client.post(
        "/api/v1/ai/recap",
        json={"topic_id": topic["topic_id"], "session_limit": 3},
        headers=csrf_headers(client),
    )
    assert recap.status_code == 200, recap.text
    body = recap.json()
    assert body["source"] == "fallback"
    assert body["degraded"] is True
    assert body["advisory"] is True
    assert "Linear Algebra" in body["text"]
    assert _authoritative_counts(db_session) == before

    explanation = client.post(
        "/api/v1/ai/explanations",
        json={"question": "What is an eigenvector?"},
        headers=csrf_headers(client),
    )
    assert explanation.status_code == 200
    assert explanation.json()["advisory"] is True
    assert _authoritative_counts(db_session) == before

    next_steps = client.post(
        "/api/v1/ai/recommendations/next-steps",
        json={},
        headers=csrf_headers(client),
    )
    assert next_steps.status_code == 200
    assert _authoritative_counts(db_session) == before


def test_ai_provider_success_and_failure(
    client: TestClient, db_session, monkeypatch
) -> None:
    """Provider output is advisory; provider failure degrades safely."""

    register(client)
    complete_onboarding(client)
    topic = create_topic(client, "AI Context")
    before = _authoritative_counts(db_session)
    settings = get_settings()
    monkeypatch.setattr(settings, "ai_api_key", "test-provider-key")

    monkeypatch.setattr(ai_service, "_call_provider", lambda *args, **kwargs: "Short guidance.")
    success = client.post(
        "/api/v1/ai/greeting",
        json={},
        headers=csrf_headers(client),
    )
    assert success.status_code == 200
    assert success.json()["source"] == "ai"
    assert success.json()["text"] == "Short guidance."
    assert success.json()["advisory"] is True
    assert _authoritative_counts(db_session) == before

    def fail(*args, **kwargs):
        """Raise a provider connection error."""

        raise httpx.ConnectError("provider unavailable")

    monkeypatch.setattr(ai_service, "_call_provider", fail)
    fallback = client.post(
        "/api/v1/ai/greeting",
        json={"topic_id": topic["topic_id"]},
        headers=csrf_headers(client),
    )
    assert fallback.status_code == 200
    assert fallback.json()["source"] == "fallback"
    assert fallback.json()["degraded"] is True
    assert _authoritative_counts(db_session) == before


def test_ai_rejects_foreign_context(client: TestClient) -> None:
    """AI context is limited to records the learner owns."""

    register(client, email="ai-owner@example.com")
    complete_onboarding(client)
    foreign_topic = create_topic(client, "Foreign AI Topic")
    create_task(client, foreign_topic["topic_id"], "Foreign task")

    with TestClient(app) as other:
        register(other, email="ai-other@example.com")
        complete_onboarding(other)
        headers = csrf_headers(other)

        explanation = other.post(
            "/api/v1/ai/explanations",
            json={"topic_id": foreign_topic["topic_id"], "question": "Explain this."},
            headers=headers,
        )
        assert explanation.status_code == 404
        assert api_error(explanation)["code"] == "topic_not_found"

        relationships = other.post(
            "/api/v1/ai/relationships",
            json={"topic_ids": [foreign_topic["topic_id"]]},
            headers=headers,
        )
        assert relationships.status_code == 404
        assert api_error(relationships)["code"] == "topic_not_found"

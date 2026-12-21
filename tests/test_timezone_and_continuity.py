"""Timezone-sensitive Previous-Day Snapshot tests."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.db.models import LearningSession, Task, XpRecord
from tests.conftest import complete_onboarding, create_topic, register


def _utc(value: str) -> datetime:
    """Return a timezone-aware UTC datetime from an ISO string."""

    return datetime.fromisoformat(value).replace(tzinfo=timezone.utc)


def test_previous_day_uses_local_calendar_day(client: TestClient, db_session) -> None:
    """The snapshot follows the learner's timezone, not a UTC day."""

    user = register(client, email="tokyo@example.com", timezone="Asia/Tokyo")
    complete_onboarding(client)
    topic = create_topic(client, "Timezone Topic")
    user_id = uuid.UUID(user["user_id"])
    topic_id = uuid.UUID(topic["topic_id"])

    # 2026-01-02 14:30 UTC is 2026-01-02 23:30 in Tokyo.
    db_session.add(
        LearningSession(
            user_id=user_id,
            topic_id=topic_id,
            status="completed",
            started_at=_utc("2026-01-02T13:30:00"),
            ended_at=_utc("2026-01-02T14:30:00"),
            summary="Late local session.",
        )
    )
    # 2026-01-02 15:30 UTC is 2026-01-03 00:30 in Tokyo.
    db_session.add(
        LearningSession(
            user_id=user_id,
            topic_id=topic_id,
            status="completed",
            started_at=_utc("2026-01-02T15:20:00"),
            ended_at=_utc("2026-01-02T15:30:00"),
            summary="After local midnight.",
        )
    )
    db_session.add(
        Task(
            user_id=user_id,
            topic_id=topic_id,
            title="Local day task",
            status="completed",
            completed_at=_utc("2026-01-02T14:45:00"),
        )
    )
    db_session.add(
        Task(
            user_id=user_id,
            topic_id=topic_id,
            title="Next local day task",
            status="completed",
            completed_at=_utc("2026-01-02T16:00:00"),
        )
    )
    db_session.add(
        XpRecord(
            user_id=user_id,
            amount=15,
            source="session_completed",
            source_id="timezone-session",
            created_at=_utc("2026-01-02T14:30:00"),
        )
    )
    db_session.commit()

    snapped = client.get(
        "/api/v1/dashboard/previous-day",
        params={"day": "2026-01-02"},
    )
    assert snapped.status_code == 200, snapped.text
    data = snapped.json()["previous_day"]
    assert data["day"] == "2026-01-02"
    assert data["timezone"] == "Asia/Tokyo"
    assert data["sessions_completed"] == 1
    assert data["tasks_completed"] == 1
    assert data["minutes_learned"] == 60
    assert data["xp_earned"] == 15

    next_day = client.get(
        "/api/v1/dashboard/previous-day",
        params={"day": "2026-01-03"},
    ).json()["previous_day"]
    assert next_day["sessions_completed"] == 1
    assert next_day["tasks_completed"] == 1
    assert next_day["minutes_learned"] == 10
    assert next_day["xp_earned"] == 0


def test_dashboard_last_learned_qualification(client: TestClient) -> None:
    """A Task provides context only when no completed Session exists."""

    register(client, email="qualify@example.com")
    complete_onboarding(client)
    topic = create_topic(client, "Qualification")
    from tests.conftest import create_task, csrf_headers

    task = create_task(client, topic["topic_id"], "Only completed task")
    response = client.post(
        f"/api/v1/tasks/{task['task_id']}/complete",
        json={},
        headers=csrf_headers(client),
    )
    assert response.status_code == 200

    last = client.get("/api/v1/dashboard/last-learned-topic").json()["last_learned_topic"]
    assert last["source_type"] == "task"
    assert last["session_id"] is None
    assert last["summary"] == "Only completed task"

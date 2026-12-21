"""Ownership isolation, idempotency and lifecycle rule tests."""

from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.db.models import Task, XpRecord
from app.main import app
from tests.conftest import (
    api_error,
    complete_onboarding,
    complete_session,
    create_resource,
    create_task,
    create_topic,
    csrf_headers,
    register,
    start_session,
)


def test_workflow_d_data_isolation(client: TestClient) -> None:
    """One learner cannot read or change another learner's private data."""

    register(client, email="first@example.com", display_name="First")
    complete_onboarding(client)
    topic = create_topic(client, "Private Topic")
    task = create_task(client, topic["topic_id"], "Private Task")
    resource = create_resource(client, [topic["topic_id"]], "Private Resource")
    session = start_session(client, topic["topic_id"])
    path = client.post(
        "/api/v1/learning-paths",
        json={"name": "Private Path", "topic_ids": [topic["topic_id"]]},
        headers=csrf_headers(client),
    ).json()
    project = client.post(
        "/api/v1/projects",
        json={"name": "Private Project", "topic_ids": [topic["topic_id"]]},
        headers=csrf_headers(client),
    )
    assert project.status_code == 201

    with TestClient(app) as other:
        register(other, email="second@example.com", display_name="Second")
        complete_onboarding(other)
        headers = csrf_headers(other)

        assert other.get(f"/api/v1/topics/{topic['topic_id']}").status_code == 404
        assert other.patch(
            f"/api/v1/topics/{topic['topic_id']}", json={"name": "Stolen"}, headers=headers
        ).status_code == 404
        assert other.get(f"/api/v1/tasks/{task['task_id']}").status_code == 404
        assert other.get(f"/api/v1/resources/{resource['resource_id']}").status_code == 404
        assert other.get(f"/api/v1/sessions/{session['session_id']}").status_code == 404
        assert other.get(f"/api/v1/learning-paths/{path['learning_path_id']}").status_code == 404
        assert other.get(
            f"/api/v1/projects/{project.json()['project_id']}"
        ).status_code == 404
        assert other.get(
            f"/api/v1/progress/topics/{topic['topic_id']}"
        ).status_code == 404
        assert other.post(
            "/api/v1/tasks",
            json={"topic_id": topic["topic_id"], "title": "Foreign"},
            headers=headers,
        ).status_code == 404
        assert other.post(
            "/api/v1/resources",
            json={"title": "Foreign", "topic_ids": [topic["topic_id"]]},
            headers=headers,
        ).status_code == 404
        assert other.post(
            "/api/v1/learning-paths",
            json={"name": "Foreign Path", "topic_ids": [topic["topic_id"]]},
            headers=headers,
        ).status_code == 404
        assert other.post(
            "/api/v1/sessions",
            json={"topic_id": topic["topic_id"]},
            headers=headers,
        ).status_code == 404
        assert other.post(
            "/api/v1/dashboard/resume",
            json={"topic_id": topic["topic_id"]},
            headers=headers,
        ).status_code == 404
        assert other.post(
            "/api/v1/ai/explanations",
            json={"topic_id": topic["topic_id"], "question": "Explain this."},
            headers=headers,
        ).status_code == 404

        own_list = other.get("/api/v1/topics")
        assert own_list.status_code == 200
        assert own_list.json()["pagination"]["total_items"] == 0


def test_idempotent_session_completion_and_retry_conflict(
    client: TestClient, db_session
) -> None:
    """One idempotency key records one result and never repeats its effects."""

    register(client)
    complete_onboarding(client)
    topic = create_topic(client, "Concurrency")
    session = start_session(client, topic["topic_id"])
    key = "session-complete-key-0001"
    headers = {**csrf_headers(client), "X-Idempotency-Key": key}
    payload = {"summary": "First completion."}

    first = client.post(
        f"/api/v1/sessions/{session['session_id']}/complete",
        json=payload,
        headers=headers,
    )
    assert first.status_code == 200, first.text
    assert "Idempotent-Replay" not in first.headers

    second = client.post(
        f"/api/v1/sessions/{session['session_id']}/complete",
        json=payload,
        headers=headers,
    )
    assert second.status_code == 200
    assert second.headers["Idempotent-Replay"] == "true"
    assert second.json()["summary"] == "First completion."

    conflict = client.post(
        f"/api/v1/sessions/{session['session_id']}/complete",
        json={"summary": "A different payload."},
        headers=headers,
    )
    assert conflict.status_code == 409
    assert api_error(conflict)["code"] == "idempotency_conflict"

    records = db_session.scalar(
        select(func.count(XpRecord.xp_record_id)).where(
            XpRecord.source == "session_completed",
            XpRecord.source_id == session["session_id"],
        )
    )
    assert records == 1

    short_key = {**csrf_headers(client), "X-Idempotency-Key": "short"}
    invalid = client.post(
        f"/api/v1/sessions/{session['session_id']}/complete",
        json={"summary": "Another."},
        headers=short_key,
    )
    assert invalid.status_code == 422
    assert api_error(invalid)["code"] == "invalid_idempotency_key"


def test_task_completion_is_effectively_idempotent(client: TestClient, db_session) -> None:
    """A repeated task completion returns the stored Task without a new award."""

    register(client)
    complete_onboarding(client)
    topic = create_topic(client, "Idempotency")
    task = create_task(client, topic["topic_id"])

    first = client.post(
        f"/api/v1/tasks/{task['task_id']}/complete",
        json={},
        headers=csrf_headers(client),
    )
    assert first.status_code == 200
    second = client.post(
        f"/api/v1/tasks/{task['task_id']}/complete",
        json={},
        headers=csrf_headers(client),
    )
    assert second.status_code == 200
    assert second.json()["completed_at"] == first.json()["completed_at"]

    count = db_session.scalar(
        select(func.count(XpRecord.xp_record_id)).where(
            XpRecord.source == "task_completed",
            XpRecord.source_id == task["task_id"],
        )
    )
    assert count == 1


def test_resource_topic_rules_and_archive_preserve_history(client: TestClient) -> None:
    """A Resource keeps one Topic, archives softly and keeps Session history."""

    register(client)
    complete_onboarding(client)
    topic = create_topic(client, "Archives")
    resource = create_resource(client, [topic["topic_id"]], "Saved paper")
    session = start_session(client, topic["topic_id"])
    complete_session(
        client,
        session["session_id"],
        resource_ids=[resource["resource_id"]],
    )

    remove_last = client.delete(
        f"/api/v1/resources/{resource['resource_id']}/topics/{topic['topic_id']}",
        headers=csrf_headers(client),
    )
    assert remove_last.status_code == 409
    assert api_error(remove_last)["code"] == "resource_needs_topic"

    empty_replace = client.put(
        f"/api/v1/resources/{resource['resource_id']}/topics",
        json={"topic_ids": []},
        headers=csrf_headers(client),
    )
    assert empty_replace.status_code == 422

    archived = client.delete(
        f"/api/v1/resources/{resource['resource_id']}",
        headers=csrf_headers(client),
    )
    assert archived.status_code == 204

    active = client.get("/api/v1/resources")
    assert active.status_code == 200
    assert active.json()["pagination"]["total_items"] == 0

    archived_list = client.get(
        "/api/v1/resources",
        params={"include_archived": "true"},
    )
    assert archived_list.json()["pagination"]["total_items"] == 1

    detail = client.get(f"/api/v1/resources/{resource['resource_id']}")
    assert detail.status_code == 200
    assert detail.json()["status"] == "archived"
    assert detail.json()["archived_at"]

    history = client.get(f"/api/v1/sessions/{session['session_id']}")
    assert history.status_code == 200
    assert history.json()["resources"][0]["resource_id"] == resource["resource_id"]

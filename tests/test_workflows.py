"""Critical learning workflows A, B and C."""

from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.db.models import XpRecord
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


def test_workflow_a_learning_organization(client: TestClient) -> None:
    """Organize Topics, nest them, add a Resource and build a Learning Path."""

    register(client)
    complete_onboarding(client)

    root = create_topic(client, "Programming")
    child = create_topic(client, "Python", root["topic_id"])

    duplicate = client.post(
        "/api/v1/topics",
        json={"name": "python", "parent_topic_id": root["topic_id"]},
        headers=csrf_headers(client),
    )
    assert duplicate.status_code == 409
    assert api_error(duplicate)["code"] == "duplicate_topic_name"

    cycle = client.patch(
        f"/api/v1/topics/{root['topic_id']}",
        json={"parent_topic_id": child["topic_id"]},
        headers=csrf_headers(client),
    )
    assert cycle.status_code == 409
    assert api_error(cycle)["code"] == "topic_cycle"

    tree = client.get("/api/v1/topics/tree")
    assert tree.status_code == 200
    assert tree.json()[0]["children"][0]["name"] == "Python"

    resource = create_resource(client, [child["topic_id"]], "Python docs")
    assert resource["topic_ids"] == [child["topic_id"]]

    linked = client.post(
        "/api/v1/learning-paths",
        json={"name": "Backend Foundations", "topic_ids": [root["topic_id"]]},
        headers=csrf_headers(client),
    )
    assert linked.status_code == 201, linked.text
    path = linked.json()
    assert path["topic_count"] == 1
    assert path["progress_percent"] == 0

    added = client.post(
        f"/api/v1/learning-paths/{path['learning_path_id']}/topics",
        json={"topic_id": child["topic_id"]},
        headers=csrf_headers(client),
    )
    assert added.status_code == 200
    assert {item["name"] for item in added.json()["topics"]} == {"Programming", "Python"}

    removed = client.delete(
        f"/api/v1/learning-paths/{path['learning_path_id']}/topics/{root['topic_id']}",
        headers=csrf_headers(client),
    )
    assert removed.status_code == 204

    deleted = client.delete(
        f"/api/v1/learning-paths/{path['learning_path_id']}",
        headers=csrf_headers(client),
    )
    assert deleted.status_code == 204

    surviving_topic = client.get(f"/api/v1/topics/{child['topic_id']}")
    assert surviving_topic.status_code == 200
    assert surviving_topic.json()["name"] == "Python"

    empty_path = client.post(
        "/api/v1/learning-paths",
        json={"name": "Empty Path"},
        headers=csrf_headers(client),
    )
    empty_id = empty_path.json()["learning_path_id"]
    derived = client.get(f"/api/v1/progress/learning-paths/{empty_id}")
    assert derived.status_code == 200
    assert derived.json()["progress_percent"] is None


def test_workflow_b_learning_continuity(client: TestClient) -> None:
    """Record context, complete a Session and resume from the saved context."""

    register(client)
    complete_onboarding(client)
    topic = create_topic(client, "Algorithms")
    task = create_task(client, topic["topic_id"], "Implement binary search")
    resource = create_resource(client, [topic["topic_id"]], "Algorithm notes")

    session = start_session(client, topic["topic_id"], notes="Review recursion.")
    assert session["status"] == "active"

    completed = complete_session(
        client,
        session["session_id"],
        summary="Practiced binary search boundaries.",
        resource_ids=[resource["resource_id"]],
        task_ids=[task["task_id"]],
    )
    assert completed["status"] == "completed"
    assert completed["summary"] == "Practiced binary search boundaries."
    assert completed["resource_count"] == 1
    assert completed["task_count"] == 1

    last = client.get("/api/v1/dashboard/last-learned-topic")
    assert last.status_code == 200
    context = last.json()["last_learned_topic"]
    assert context["topic"]["name"] == "Algorithms"
    assert context["source_type"] == "session"
    assert context["session_id"] == session["session_id"]
    assert context["open_task_count"] == 1

    # Starting another Session is not meaningful learning activity by itself.
    newer = start_session(client, topic["topic_id"], notes="Do not count yet.")
    unchanged = client.get("/api/v1/dashboard/last-learned-topic").json()
    assert unchanged["last_learned_topic"]["session_id"] == session["session_id"]

    resumed = client.post(
        "/api/v1/dashboard/resume",
        json={},
        headers=csrf_headers(client),
    )
    assert resumed.status_code == 200
    body = resumed.json()
    assert body["topic"]["name"] == "Algorithms"
    assert body["last_session"]["session_id"] == session["session_id"]
    assert "Practiced binary search boundaries." in body["continuation_note"]
    assert body["advisory"] is True

    history = client.get("/api/v1/dashboard/learning-history")
    assert history.status_code == 200
    assert history.json()["pagination"]["total_items"] == 1
    assert history.json()["data"][0]["session_id"] == session["session_id"]

    detail = client.get(f"/api/v1/dashboard/learning-history/{session['session_id']}")
    assert detail.status_code == 200
    assert detail.json()["topic_progress"] == 10

    # The active Session is visible, but it is not a completed record.
    listed = client.get("/api/v1/sessions", params={"status": "active"})
    assert listed.status_code == 200
    assert [item["session_id"] for item in listed.json()["data"]] == [newer["session_id"]]


def test_workflow_c_progress_tasks_sessions_and_path(client: TestClient) -> None:
    """Task and Session effects produce persisted and derived progress."""

    register(client)
    complete_onboarding(client)
    topic = create_topic(client, "Databases")
    first = create_task(client, topic["topic_id"], "Normalize tables")
    second = create_task(client, topic["topic_id"], "Write an index plan")

    complete_first = client.post(
        f"/api/v1/tasks/{first['task_id']}/complete",
        json={},
        headers=csrf_headers(client),
    )
    assert complete_first.status_code == 200
    progress = client.get("/api/v1/progress").json()
    assert progress["data"][0]["percent"] == 35
    assert progress["data"][0]["completed_tasks"] == 1
    assert progress["data"][0]["total_tasks"] == 2

    client.post(
        f"/api/v1/tasks/{second['task_id']}/complete",
        json={},
        headers=csrf_headers(client),
    )
    progress = client.get("/api/v1/progress").json()
    assert progress["data"][0]["percent"] == 70

    for index in range(3):
        session = start_session(client, topic["topic_id"])
        complete_session(client, session["session_id"], summary=f"Session {index}")

    progress = client.get("/api/v1/progress").json()
    assert progress["data"][0]["percent"] == 100
    assert progress["data"][0]["completed_sessions"] == 3

    path = client.post(
        "/api/v1/learning-paths",
        json={"name": "Storage", "topic_ids": [topic["topic_id"]]},
        headers=csrf_headers(client),
    ).json()
    derived = client.get(f"/api/v1/learning-paths/{path['learning_path_id']}")
    assert derived.status_code == 200
    assert derived.json()["progress_percent"] == 100

    # Completing an already completed Task never awards a second XP record.
    client.post(
        f"/api/v1/tasks/{first['task_id']}/complete",
        json={},
        headers=csrf_headers(client),
    )
    task_xp = client.get("/api/v1/gamification/xp", params={"page_size": 100}).json()
    first_task_records = [
        item
        for item in task_xp["data"]
        if item["source"] == "task_completed" and item["source_id"] == first["task_id"]
    ]
    assert len(first_task_records) == 1

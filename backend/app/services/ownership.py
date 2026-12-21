"""Ownership checks for private learner records.

The helpers return 404 for missing or foreign records.  This response does
not reveal whether another learner owns the record.
"""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.db.models import (
    LearningPath,
    LearningSession,
    Project,
    Resource,
    Task,
    Topic,
    User,
)

NOT_FOUND_MESSAGE = "The requested record does not exist."


def owned_topic(db: Session, user: User, topic_id: uuid.UUID) -> Topic:
    """Return a Topic owned by the learner or raise 404."""

    topic = db.scalar(select(Topic).where(Topic.topic_id == topic_id, Topic.user_id == user.user_id))
    if topic is None:
        raise AppError(404, "topic_not_found", NOT_FOUND_MESSAGE)
    return topic


def owned_path(db: Session, user: User, path_id: uuid.UUID) -> LearningPath:
    """Return a Learning Path owned by the learner or raise 404."""

    record = db.scalar(
        select(LearningPath).where(
            LearningPath.learning_path_id == path_id,
            LearningPath.user_id == user.user_id,
        )
    )
    if record is None:
        raise AppError(404, "learning_path_not_found", NOT_FOUND_MESSAGE)
    return record


def owned_resource(db: Session, user: User, resource_id: uuid.UUID) -> Resource:
    """Return a Resource owned by the learner or raise 404."""

    record = db.scalar(
        select(Resource).where(Resource.resource_id == resource_id, Resource.user_id == user.user_id)
    )
    if record is None:
        raise AppError(404, "resource_not_found", NOT_FOUND_MESSAGE)
    return record


def owned_session(db: Session, user: User, session_id: uuid.UUID) -> LearningSession:
    """Return a Learning Session owned by the learner or raise 404."""

    record = db.scalar(
        select(LearningSession).where(
            LearningSession.session_id == session_id,
            LearningSession.user_id == user.user_id,
        )
    )
    if record is None:
        raise AppError(404, "session_not_found", NOT_FOUND_MESSAGE)
    return record


def owned_task(db: Session, user: User, task_id: uuid.UUID) -> Task:
    """Return a Learning Task owned by the learner or raise 404."""

    record = db.scalar(select(Task).where(Task.task_id == task_id, Task.user_id == user.user_id))
    if record is None:
        raise AppError(404, "task_not_found", NOT_FOUND_MESSAGE)
    return record


def owned_project(db: Session, user: User, project_id: uuid.UUID) -> Project:
    """Return a Project owned by the learner or raise 404."""

    record = db.scalar(
        select(Project).where(Project.project_id == project_id, Project.user_id == user.user_id)
    )
    if record is None:
        raise AppError(404, "project_not_found", NOT_FOUND_MESSAGE)
    return record


def owned_topics(db: Session, user: User, topic_ids: list[uuid.UUID]) -> list[Topic]:
    """Return owned Topics in request order.

    The function raises 404 when any identifier is missing or foreign.
    """

    unique_ids = list(dict.fromkeys(topic_ids))
    if not unique_ids:
        return []
    rows = db.scalars(
        select(Topic).where(Topic.topic_id.in_(unique_ids), Topic.user_id == user.user_id)
    ).all()
    found = {row.topic_id: row for row in rows}
    if len(found) != len(unique_ids):
        raise AppError(404, "topic_not_found", NOT_FOUND_MESSAGE)
    return [found[item] for item in unique_ids]

"""Topic hierarchy and organization services."""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.db.base import utc_now
from app.db.models import (
    LearningSession,
    Task,
    Topic,
    TopicProgress,
    TopicResource,
    User,
)
from app.domain.constants import SessionStatus, TaskStatus, TopicStatus
from app.schemas.topic import TopicOut, TopicTreeOut
from app.services.ownership import owned_topic
from app.services.pagination import build_page_meta, clean_page
from app.services.time_utils import max_datetime

MAX_TOPIC_DEPTH = 64


def _counts_for_topics(
    db: Session, user: User, topic_ids: list[uuid.UUID]
) -> dict[str, dict[uuid.UUID, int]]:
    """Return child, Resource, Session and Task counts for many Topics."""

    if not topic_ids:
        return {
            "children": {},
            "resources": {},
            "sessions": {},
            "tasks": {},
            "open_tasks": {},
        }

    child_rows = db.execute(
        select(Topic.parent_topic_id, func.count(Topic.topic_id))
        .where(Topic.user_id == user.user_id, Topic.parent_topic_id.in_(topic_ids))
        .group_by(Topic.parent_topic_id)
    ).all()
    resource_rows = db.execute(
        select(TopicResource.topic_id, func.count(TopicResource.resource_id))
        .where(TopicResource.topic_id.in_(topic_ids))
        .group_by(TopicResource.topic_id)
    ).all()
    session_rows = db.execute(
        select(LearningSession.topic_id, func.count(LearningSession.session_id))
        .where(
            LearningSession.user_id == user.user_id,
            LearningSession.topic_id.in_(topic_ids),
            LearningSession.status == SessionStatus.COMPLETED.value,
        )
        .group_by(LearningSession.topic_id)
    ).all()
    task_rows = db.execute(
        select(Task.topic_id, func.count(Task.task_id))
        .where(
            Task.user_id == user.user_id,
            Task.topic_id.in_(topic_ids),
            Task.archived_at.is_(None),
        )
        .group_by(Task.topic_id)
    ).all()
    open_task_rows = db.execute(
        select(Task.topic_id, func.count(Task.task_id))
        .where(
            Task.user_id == user.user_id,
            Task.topic_id.in_(topic_ids),
            Task.archived_at.is_(None),
            Task.status != TaskStatus.COMPLETED.value,
        )
        .group_by(Task.topic_id)
    ).all()

    return {
        "children": {row[0]: row[1] for row in child_rows if row[0] is not None},
        "resources": {row[0]: row[1] for row in resource_rows},
        "sessions": {row[0]: row[1] for row in session_rows},
        "tasks": {row[0]: row[1] for row in task_rows},
        "open_tasks": {row[0]: row[1] for row in open_task_rows},
    }


def _last_learned_map(
    db: Session, user: User, topic_ids: list[uuid.UUID]
) -> dict[uuid.UUID, object]:
    """Return the latest completed Session time for many Topics."""

    if not topic_ids:
        return {}
    rows = db.execute(
        select(LearningSession.topic_id, func.max(LearningSession.ended_at))
        .where(
            LearningSession.user_id == user.user_id,
            LearningSession.topic_id.in_(topic_ids),
            LearningSession.status == SessionStatus.COMPLETED.value,
        )
        .group_by(LearningSession.topic_id)
    ).all()
    return {row[0]: row[1] for row in rows}


def serialize_topics(db: Session, user: User, topics: list[Topic]) -> list[TopicOut]:
    """Convert Topics to API form with counts and progress."""

    topic_ids = [topic.topic_id for topic in topics]
    counts = _counts_for_topics(db, user, topic_ids)
    last_map = _last_learned_map(db, user, topic_ids)
    progress_rows = db.execute(
        select(TopicProgress.topic_id, TopicProgress.percent).where(
            TopicProgress.user_id == user.user_id,
            TopicProgress.topic_id.in_(topic_ids),
        )
    ).all()
    progress = {row[0]: row[1] for row in progress_rows}

    return [
        TopicOut(
            topic_id=topic.topic_id,
            parent_topic_id=topic.parent_topic_id,
            name=topic.name,
            description=topic.description,
            status=topic.status,
            progress_percent=progress.get(topic.topic_id, 0),
            child_count=counts["children"].get(topic.topic_id, 0),
            resource_count=counts["resources"].get(topic.topic_id, 0),
            session_count=counts["sessions"].get(topic.topic_id, 0),
            task_count=counts["tasks"].get(topic.topic_id, 0),
            open_task_count=counts["open_tasks"].get(topic.topic_id, 0),
            last_learned_at=last_map.get(topic.topic_id),
            created_at=topic.created_at,
            updated_at=topic.updated_at,
        )
        for topic in topics
    ]


def _sibling_name_exists(
    db: Session,
    user: User,
    name: str,
    parent_topic_id: uuid.UUID | None,
    exclude_topic_id: uuid.UUID | None = None,
) -> bool:
    """Return True when a sibling Topic already uses the name."""

    statement = select(Topic.topic_id).where(
        Topic.user_id == user.user_id,
        func.lower(Topic.name) == name.strip().lower(),
    )
    if parent_topic_id is None:
        statement = statement.where(Topic.parent_topic_id.is_(None))
    else:
        statement = statement.where(Topic.parent_topic_id == parent_topic_id)
    if exclude_topic_id is not None:
        statement = statement.where(Topic.topic_id != exclude_topic_id)
    return db.scalar(statement) is not None


def _assert_no_cycle(
    db: Session, topic: Topic, new_parent_id: uuid.UUID | None
) -> None:
    """Reject a parent change that creates a cycle."""

    if new_parent_id is None:
        return
    if new_parent_id == topic.topic_id:
        raise AppError(409, "topic_cycle", "A Topic cannot be its own parent.")

    cursor = new_parent_id
    visited: set[uuid.UUID] = set()
    for _ in range(MAX_TOPIC_DEPTH):
        if cursor == topic.topic_id:
            raise AppError(409, "topic_cycle", "The parent change creates a Topic cycle.")
        if cursor in visited:
            raise AppError(409, "topic_cycle", "The Topic hierarchy already contains a cycle.")
        visited.add(cursor)
        parent_id = db.scalar(select(Topic.parent_topic_id).where(Topic.topic_id == cursor))
        if parent_id is None:
            return
        cursor = parent_id
    raise AppError(409, "topic_depth", "The Topic hierarchy is too deep.")


def create_topic(
    db: Session,
    user: User,
    *,
    name: str,
    description: str | None,
    parent_topic_id: uuid.UUID | None,
) -> TopicOut:
    """Create one Topic and return its API representation."""

    if parent_topic_id is not None:
        parent = owned_topic(db, user, parent_topic_id)
        if parent.status == TopicStatus.ARCHIVED.value:
            raise AppError(409, "parent_archived", "An archived Topic cannot receive child Topics.")
    if _sibling_name_exists(db, user, name, parent_topic_id):
        raise AppError(409, "duplicate_topic_name", "A Topic with this name already exists here.")

    topic = Topic(
        user_id=user.user_id,
        parent_topic_id=parent_topic_id,
        name=name.strip(),
        description=description,
    )
    db.add(topic)
    db.commit()
    db.refresh(topic)
    return serialize_topics(db, user, [topic])[0]


def list_topics(
    db: Session,
    user: User,
    *,
    page: int,
    page_size: int,
    parent_id: uuid.UUID | None = None,
    root_only: bool = False,
    status: str | None = None,
    query: str | None = None,
) -> tuple[list[TopicOut], int, int, int]:
    """Return one filtered page of Topics.

    The result is a tuple of items, page, page size and total items.
    """

    safe_page, safe_size, offset = clean_page(page, page_size)
    filters = [Topic.user_id == user.user_id]
    if root_only:
        filters.append(Topic.parent_topic_id.is_(None))
    elif parent_id is not None:
        owned_topic(db, user, parent_id)
        filters.append(Topic.parent_topic_id == parent_id)
    if status is not None:
        filters.append(Topic.status == status)
    if query:
        pattern = f"%{query.strip().lower()}%"
        filters.append(func.lower(Topic.name).like(pattern))

    total = db.scalar(select(func.count(Topic.topic_id)).where(*filters)) or 0
    topics = db.scalars(
        select(Topic)
        .where(*filters)
        .order_by(Topic.name.asc(), Topic.topic_id.asc())
        .offset(offset)
        .limit(safe_size)
    ).all()
    return serialize_topics(db, user, list(topics)), safe_page, safe_size, total


def get_topic_detail(db: Session, user: User, topic_id: uuid.UUID) -> TopicOut:
    """Return one Topic with context."""

    topic = owned_topic(db, user, topic_id)
    return serialize_topics(db, user, [topic])[0]


def list_children(db: Session, user: User, topic_id: uuid.UUID) -> list[TopicOut]:
    """Return the direct child Topics of one Topic."""

    owned_topic(db, user, topic_id)
    children = db.scalars(
        select(Topic)
        .where(Topic.user_id == user.user_id, Topic.parent_topic_id == topic_id)
        .order_by(Topic.name.asc())
    ).all()
    return serialize_topics(db, user, list(children))


def topic_tree(
    db: Session, user: User, *, status: str | None = None, query: str | None = None
) -> list[TopicTreeOut]:
    """Return the full Topic hierarchy as nested objects."""

    filters = [Topic.user_id == user.user_id]
    if status is not None:
        filters.append(Topic.status == status)
    if query:
        pattern = f"%{query.strip().lower()}%"
        filters.append(func.lower(Topic.name).like(pattern))
    topics = list(
        db.scalars(select(Topic).where(*filters).order_by(Topic.name.asc())).all()
    )
    flat = serialize_topics(db, user, topics)
    nodes = {
        item.topic_id: TopicTreeOut(**item.model_dump(), children=[])
        for item in flat
    }
    roots: list[TopicTreeOut] = []
    for item in flat:
        node = nodes[item.topic_id]
        if item.parent_topic_id and item.parent_topic_id in nodes:
            nodes[item.parent_topic_id].children.append(node)
        else:
            roots.append(node)
    return roots


def update_topic(
    db: Session,
    user: User,
    topic_id: uuid.UUID,
    *,
    name: str | None = None,
    description: str | None = None,
    parent_topic_id: uuid.UUID | None = None,
    move_to_root: bool = False,
    status: TopicStatus | None = None,
    update_fields: set[str] | None = None,
) -> TopicOut:
    """Apply a partial update to one Topic.

    ``update_fields`` limits changes to fields that the client supplied.
    """

    topic = owned_topic(db, user, topic_id)
    fields = update_fields or set()

    new_parent_id = topic.parent_topic_id
    if move_to_root:
        new_parent_id = None
    elif "parent_topic_id" in fields:
        new_parent_id = parent_topic_id

    parent_changed = new_parent_id != topic.parent_topic_id
    name_changed = name is not None and name.strip() != topic.name

    if parent_changed and new_parent_id is not None:
        parent = owned_topic(db, user, new_parent_id)
        if parent.status == TopicStatus.ARCHIVED.value:
            raise AppError(409, "parent_archived", "An archived Topic cannot receive child Topics.")
    if parent_changed or name_changed:
        _assert_no_cycle(db, topic, new_parent_id)
        candidate_name = name.strip() if name is not None else topic.name
        if _sibling_name_exists(db, user, candidate_name, new_parent_id, topic.topic_id):
            raise AppError(409, "duplicate_topic_name", "A Topic with this name already exists here.")

    if name is not None:
        topic.name = name.strip()
    if "description" in fields:
        topic.description = description
    if parent_changed:
        topic.parent_topic_id = new_parent_id
    if status is not None:
        topic.status = status.value
    topic.updated_at = utc_now()
    db.commit()
    db.refresh(topic)
    return serialize_topics(db, user, [topic])[0]


def root_topic_ids(db: Session, user: User) -> list[uuid.UUID]:
    """Return all Topic identifiers for one learner."""

    return list(
        db.scalars(select(Topic.topic_id).where(Topic.user_id == user.user_id)).all()
    )


def latest_activity_for_topic(db: Session, user: User, topic_id: uuid.UUID):
    """Return the latest completed Session end time for one Topic."""

    return db.scalar(
        select(func.max(LearningSession.ended_at)).where(
            LearningSession.user_id == user.user_id,
            LearningSession.topic_id == topic_id,
            LearningSession.status == SessionStatus.COMPLETED.value,
        )
    )


def ensure_topic_updated_at(value) -> object:
    """Normalize a Topic timestamp.  Reserved for future callers."""

    return max_datetime(value)

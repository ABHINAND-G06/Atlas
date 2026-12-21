"""Learning Path organization services."""

from __future__ import annotations

import uuid

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.db.base import utc_now
from app.db.models import LearningPath, LearningPathTopic, Topic, User
from app.domain.constants import LearningPathStatus
from app.schemas.learning_path import (
    LearningPathCreate,
    LearningPathDetail,
    LearningPathOut,
    LearningPathUpdate,
)
from app.services import progress_service, topic_service
from app.services.ownership import owned_path, owned_topic, owned_topics
from app.services.pagination import clean_page


def _path_name_exists(
    db: Session, user: User, name: str, exclude_path_id: uuid.UUID | None = None
) -> bool:
    """Return True when the learner already has a Learning Path with the name."""

    statement = select(LearningPath.learning_path_id).where(
        LearningPath.user_id == user.user_id,
        func.lower(LearningPath.name) == name.strip().lower(),
    )
    if exclude_path_id is not None:
        statement = statement.where(LearningPath.learning_path_id != exclude_path_id)
    return db.scalar(statement) is not None


def _topic_ids(db: Session, path_id: uuid.UUID) -> list[uuid.UUID]:
    """Return the associated Topic identifiers for one Learning Path."""

    return list(
        db.scalars(
            select(LearningPathTopic.topic_id).where(
                LearningPathTopic.learning_path_id == path_id
            )
        ).all()
    )


def _serialize_path(db: Session, user: User, path: LearningPath) -> LearningPathOut:
    """Convert one Learning Path to API form with derived progress."""

    topic_ids = _topic_ids(db, path.learning_path_id)
    percent = progress_service.path_progress_percent(db, user.user_id, path.learning_path_id)
    return LearningPathOut(
        learning_path_id=path.learning_path_id,
        name=path.name,
        description=path.description,
        status=path.status,
        topic_count=len(topic_ids),
        progress_percent=percent,
        created_at=path.created_at,
        updated_at=path.updated_at,
    )


def create_learning_path(
    db: Session, user: User, payload: LearningPathCreate
) -> LearningPathDetail:
    """Create a Learning Path and its Topic associations atomically."""

    if _path_name_exists(db, user, payload.name):
        raise AppError(409, "duplicate_path_name", "A Learning Path with this name already exists.")
    topics = owned_topics(db, user, payload.topic_ids)

    path = LearningPath(user_id=user.user_id, name=payload.name, description=payload.description)
    db.add(path)
    db.flush()
    for topic in topics:
        db.add(
            LearningPathTopic(
                learning_path_id=path.learning_path_id,
                topic_id=topic.topic_id,
            )
        )
    db.commit()
    db.refresh(path)
    return get_learning_path(db, user, path.learning_path_id)


def list_learning_paths(
    db: Session,
    user: User,
    *,
    page: int,
    page_size: int,
    status: str | None = None,
    query: str | None = None,
) -> tuple[list[LearningPathOut], int, int, int]:
    """Return one filtered page of Learning Paths."""

    safe_page, safe_size, offset = clean_page(page, page_size)
    filters = [LearningPath.user_id == user.user_id]
    if status is not None:
        filters.append(LearningPath.status == status)
    if query:
        pattern = f"%{query.strip().lower()}%"
        filters.append(func.lower(LearningPath.name).like(pattern))

    total = db.scalar(select(func.count(LearningPath.learning_path_id)).where(*filters)) or 0
    rows = db.scalars(
        select(LearningPath)
        .where(*filters)
        .order_by(LearningPath.updated_at.desc(), LearningPath.learning_path_id.asc())
        .offset(offset)
        .limit(safe_size)
    ).all()
    return (
        [_serialize_path(db, user, row) for row in rows],
        safe_page,
        safe_size,
        total,
    )


def get_learning_path(db: Session, user: User, path_id: uuid.UUID) -> LearningPathDetail:
    """Return one Learning Path with its Topics and derived progress."""

    path = owned_path(db, user, path_id)
    topics = list(
        db.scalars(
            select(Topic)
            .join(LearningPathTopic, LearningPathTopic.topic_id == Topic.topic_id)
            .where(LearningPathTopic.learning_path_id == path_id)
            .order_by(Topic.name.asc())
        ).all()
    )
    topic_items = topic_service.serialize_topics(db, user, topics)
    percent = round(sum(item.progress_percent for item in topic_items) / len(topic_items)) if topic_items else None
    return LearningPathDetail(
        learning_path_id=path.learning_path_id,
        name=path.name,
        description=path.description,
        status=path.status,
        topic_count=len(topic_items),
        progress_percent=percent,
        topics=topic_items,
        created_at=path.created_at,
        updated_at=path.updated_at,
    )


def update_learning_path(
    db: Session, user: User, path_id: uuid.UUID, payload: LearningPathUpdate
) -> LearningPathDetail:
    """Apply a partial update to one Learning Path."""

    path = owned_path(db, user, path_id)
    changes = payload.model_dump(exclude_unset=True)
    if "name" in changes and changes["name"] is not None:
        if _path_name_exists(db, user, changes["name"], path_id):
            raise AppError(409, "duplicate_path_name", "A Learning Path with this name already exists.")
        path.name = changes["name"].strip()
    if "description" in changes:
        path.description = changes["description"]
    if "status" in changes and changes["status"] is not None:
        path.status = str(changes["status"])
    path.updated_at = utc_now()
    db.commit()
    db.refresh(path)
    return get_learning_path(db, user, path_id)


def delete_learning_path(db: Session, user: User, path_id: uuid.UUID) -> None:
    """Delete a Learning Path and its associations.  Topics remain."""

    path = owned_path(db, user, path_id)
    db.execute(
        delete(LearningPathTopic).where(LearningPathTopic.learning_path_id == path_id)
    )
    db.delete(path)
    db.commit()


def add_topic(db: Session, user: User, path_id: uuid.UUID, topic_id: uuid.UUID) -> LearningPathDetail:
    """Add one Topic to a Learning Path.  A repeat call has no side effect."""

    path = owned_path(db, user, path_id)
    topic = owned_topic(db, user, topic_id)
    existing = db.scalar(
        select(LearningPathTopic).where(
            LearningPathTopic.learning_path_id == path.learning_path_id,
            LearningPathTopic.topic_id == topic.topic_id,
        )
    )
    if existing is None:
        db.add(
            LearningPathTopic(
                learning_path_id=path.learning_path_id,
                topic_id=topic.topic_id,
            )
        )
        db.commit()
    return get_learning_path(db, user, path_id)


def remove_topic(
    db: Session, user: User, path_id: uuid.UUID, topic_id: uuid.UUID
) -> None:
    """Remove one Topic association.  A repeat call has no side effect."""

    owned_path(db, user, path_id)
    owned_topic(db, user, topic_id)
    db.execute(
        delete(LearningPathTopic).where(
            LearningPathTopic.learning_path_id == path_id,
            LearningPathTopic.topic_id == topic_id,
        )
    )
    db.commit()


def replace_topics(
    db: Session, user: User, path_id: uuid.UUID, topic_ids: list[uuid.UUID]
) -> LearningPathDetail:
    """Replace all Topic associations in one transaction."""

    owned_path(db, user, path_id)
    topics = owned_topics(db, user, topic_ids)
    db.execute(
        delete(LearningPathTopic).where(LearningPathTopic.learning_path_id == path_id)
    )
    for topic in topics:
        db.add(
            LearningPathTopic(
                learning_path_id=path_id,
                topic_id=topic.topic_id,
            )
        )
    db.commit()
    return get_learning_path(db, user, path_id)


def active_paths(db: Session, user: User, limit: int = 3) -> list[LearningPathOut]:
    """Return the most relevant active Learning Paths for the Dashboard."""

    rows = db.scalars(
        select(LearningPath)
        .where(
            LearningPath.user_id == user.user_id,
            LearningPath.status == LearningPathStatus.ACTIVE.value,
        )
        .order_by(LearningPath.updated_at.desc())
        .limit(limit)
    ).all()
    return [_serialize_path(db, user, row) for row in rows]

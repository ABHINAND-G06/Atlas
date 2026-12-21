"""Resource management and contextual association services."""

from __future__ import annotations

import uuid

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.db.base import utc_now
from app.db.models import Resource, Topic, TopicResource, User
from app.domain.constants import ResourceStatus
from app.schemas.resource import (
    ResourceCreate,
    ResourceDetail,
    ResourceOut,
    ResourceUpdate,
)
from app.schemas.topic import TopicRef
from app.services.ownership import owned_resource, owned_topic, owned_topics
from app.services.pagination import clean_page


def _topic_ids_for_resources(
    db: Session, resource_ids: list[uuid.UUID]
) -> dict[uuid.UUID, list[uuid.UUID]]:
    """Return Topic identifiers grouped by Resource identifier."""

    if not resource_ids:
        return {}
    rows = db.execute(
        select(TopicResource.resource_id, TopicResource.topic_id).where(
            TopicResource.resource_id.in_(resource_ids)
        )
    ).all()
    grouped: dict[uuid.UUID, list[uuid.UUID]] = {}
    for resource_id, topic_id in rows:
        grouped.setdefault(resource_id, []).append(topic_id)
    return grouped


def _serialize_resource(
    resource: Resource, topic_ids: list[uuid.UUID]
) -> ResourceOut:
    """Convert a Resource to API form."""

    return ResourceOut(
        resource_id=resource.resource_id,
        title=resource.title,
        description=resource.description,
        resource_type=resource.resource_type,
        location=resource.location,
        status=resource.status,
        archived_at=resource.archived_at,
        topic_ids=topic_ids,
        created_at=resource.created_at,
        updated_at=resource.updated_at,
    )


def _resource_topic_ids(db: Session, resource_id: uuid.UUID) -> list[uuid.UUID]:
    """Return Topic identifiers for one Resource."""

    return list(
        db.scalars(
            select(TopicResource.topic_id).where(TopicResource.resource_id == resource_id)
        ).all()
    )


def create_resource(db: Session, user: User, payload: ResourceCreate) -> ResourceOut:
    """Create a Resource and its required Topic associations atomically."""

    topics = owned_topics(db, user, payload.topic_ids)
    if not topics:
        raise AppError(422, "resource_needs_topic", "A Resource must belong to at least one Topic.")

    resource = Resource(
        user_id=user.user_id,
        title=payload.title,
        description=payload.description,
        resource_type=str(payload.resource_type),
        location=payload.location,
    )
    db.add(resource)
    db.flush()
    for topic in topics:
        db.add(TopicResource(topic_id=topic.topic_id, resource_id=resource.resource_id))
    db.commit()
    db.refresh(resource)
    return get_resource(db, user, resource.resource_id)


def list_resources(
    db: Session,
    user: User,
    *,
    page: int,
    page_size: int,
    topic_id: uuid.UUID | None = None,
    resource_type: str | None = None,
    status: str | None = None,
    query: str | None = None,
    include_archived: bool = False,
) -> tuple[list[ResourceOut], int, int, int]:
    """Return one filtered page of Resources."""

    safe_page, safe_size, offset = clean_page(page, page_size)
    filters = [Resource.user_id == user.user_id]
    if topic_id is not None:
        owned_topic(db, user, topic_id)
        filters.append(
            Resource.resource_id.in_(
                select(TopicResource.resource_id).where(TopicResource.topic_id == topic_id)
            )
        )
    if resource_type is not None:
        filters.append(Resource.resource_type == resource_type)
    if status is not None:
        filters.append(Resource.status == status)
    elif not include_archived:
        filters.append(Resource.status == ResourceStatus.ACTIVE.value)
    if query:
        pattern = f"%{query.strip().lower()}%"
        filters.append(func.lower(Resource.title).like(pattern))

    total = db.scalar(select(func.count(Resource.resource_id)).where(*filters)) or 0
    rows = db.scalars(
        select(Resource)
        .where(*filters)
        .order_by(Resource.updated_at.desc(), Resource.resource_id.asc())
        .offset(offset)
        .limit(safe_size)
    ).all()
    grouped = _topic_ids_for_resources(db, [row.resource_id for row in rows])
    items = [_serialize_resource(row, grouped.get(row.resource_id, [])) for row in rows]
    return items, safe_page, safe_size, total


def get_resource(db: Session, user: User, resource_id: uuid.UUID) -> ResourceDetail:
    """Return one Resource with its Topic references."""

    resource = owned_resource(db, user, resource_id)
    topics = db.scalars(
        select(Topic)
        .join(TopicResource, TopicResource.topic_id == Topic.topic_id)
        .where(TopicResource.resource_id == resource_id)
        .order_by(Topic.name.asc())
    ).all()
    base = _serialize_resource(resource, [topic.topic_id for topic in topics])
    return ResourceDetail(
        **base.model_dump(),
        topics=[TopicRef(topic_id=topic.topic_id, name=topic.name) for topic in topics],
    )


def update_resource(
    db: Session, user: User, resource_id: uuid.UUID, payload: ResourceUpdate
) -> ResourceDetail:
    """Apply a partial update to one Resource."""

    resource = owned_resource(db, user, resource_id)
    changes = payload.model_dump(exclude_unset=True)

    if "topic_ids" in changes and changes["topic_ids"] is not None:
        topics = owned_topics(db, user, changes["topic_ids"])
        if not topics:
            raise AppError(
                409,
                "resource_needs_topic",
                "An active Resource must belong to at least one Topic.",
            )
        db.execute(delete(TopicResource).where(TopicResource.resource_id == resource_id))
        for topic in topics:
            db.add(TopicResource(topic_id=topic.topic_id, resource_id=resource_id))

    for field in ("title", "description", "location"):
        if field in changes:
            setattr(resource, field, changes[field])
    if "resource_type" in changes and changes["resource_type"] is not None:
        resource.resource_type = str(changes["resource_type"])
    if "status" in changes and changes["status"] is not None:
        resource.status = str(changes["status"])
        resource.archived_at = utc_now() if resource.status == ResourceStatus.ARCHIVED.value else None

    resource.updated_at = utc_now()
    db.commit()
    return get_resource(db, user, resource_id)


def archive_resource(db: Session, user: User, resource_id: uuid.UUID) -> None:
    """Archive one Resource without deleting historical references."""

    resource = owned_resource(db, user, resource_id)
    if resource.status != ResourceStatus.ARCHIVED.value:
        resource.status = ResourceStatus.ARCHIVED.value
        resource.archived_at = utc_now()
        db.commit()


def list_topics_for_resource(db: Session, user: User, resource_id: uuid.UUID) -> list[TopicRef]:
    """Return Topic references for one Resource."""

    owned_resource(db, user, resource_id)
    rows = db.scalars(
        select(Topic)
        .join(TopicResource, TopicResource.topic_id == Topic.topic_id)
        .where(TopicResource.resource_id == resource_id)
        .order_by(Topic.name.asc())
    ).all()
    return [TopicRef(topic_id=row.topic_id, name=row.name) for row in rows]


def add_topic(
    db: Session, user: User, resource_id: uuid.UUID, topic_id: uuid.UUID
) -> ResourceDetail:
    """Add one Topic association.  A repeat call has no side effect."""

    owned_resource(db, user, resource_id)
    owned_topic(db, user, topic_id)
    existing = db.scalar(
        select(TopicResource).where(
            TopicResource.resource_id == resource_id,
            TopicResource.topic_id == topic_id,
        )
    )
    if existing is None:
        db.add(TopicResource(resource_id=resource_id, topic_id=topic_id))
        db.commit()
    return get_resource(db, user, resource_id)


def remove_topic(db: Session, user: User, resource_id: uuid.UUID, topic_id: uuid.UUID) -> None:
    """Remove one Topic association while keeping at least one Topic."""

    resource = owned_resource(db, user, resource_id)
    owned_topic(db, user, topic_id)
    current = _resource_topic_ids(db, resource_id)
    if topic_id not in current:
        return
    if len(current) <= 1:
        raise AppError(
            409,
            "resource_needs_topic",
            "A Resource must belong to at least one Topic.",
        )
    db.execute(
        delete(TopicResource).where(
            TopicResource.resource_id == resource_id,
            TopicResource.topic_id == topic_id,
        )
    )
    resource.updated_at = utc_now()
    db.commit()


def replace_topics(
    db: Session, user: User, resource_id: uuid.UUID, topic_ids: list[uuid.UUID]
) -> ResourceDetail:
    """Replace all Topic associations for a Resource."""

    owned_resource(db, user, resource_id)
    topics = owned_topics(db, user, topic_ids)
    if not topics:
        raise AppError(
            409,
            "resource_needs_topic",
            "A Resource must belong to at least one Topic.",
        )
    db.execute(delete(TopicResource).where(TopicResource.resource_id == resource_id))
    for topic in topics:
        db.add(TopicResource(resource_id=resource_id, topic_id=topic.topic_id))
    db.commit()
    return get_resource(db, user, resource_id)

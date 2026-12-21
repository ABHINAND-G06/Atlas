"""Project management services."""

from __future__ import annotations

import uuid

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.db.base import utc_now
from app.db.models import Project, ProjectTopic, Topic, User
from app.domain.constants import ProjectStatus
from app.schemas.project import ProjectCreate, ProjectOut, ProjectUpdate
from app.schemas.topic import TopicRef
from app.services.ownership import owned_project, owned_topic, owned_topics
from app.services.pagination import clean_page


def _topics_for_projects(
    db: Session, project_ids: list[uuid.UUID]
) -> dict[uuid.UUID, list[TopicRef]]:
    """Return Topic references grouped by Project identifier."""

    if not project_ids:
        return {}
    rows = db.execute(
        select(ProjectTopic.project_id, Topic.topic_id, Topic.name)
        .join(Topic, Topic.topic_id == ProjectTopic.topic_id)
        .where(ProjectTopic.project_id.in_(project_ids))
        .order_by(Topic.name.asc())
    ).all()
    grouped: dict[uuid.UUID, list[TopicRef]] = {}
    for project_id, topic_id, name in rows:
        grouped.setdefault(project_id, []).append(TopicRef(topic_id=topic_id, name=name))
    return grouped


def _project_out(project: Project, topics: list[TopicRef]) -> ProjectOut:
    """Convert a Project to API form."""

    return ProjectOut(
        project_id=project.project_id,
        name=project.name,
        description=project.description,
        status=project.status,
        topics=topics,
        created_at=project.created_at,
        updated_at=project.updated_at,
    )


def _name_exists(
    db: Session, user: User, name: str, exclude_project_id: uuid.UUID | None = None
) -> bool:
    """Return True when the learner already has a Project with the name."""

    statement = select(Project.project_id).where(
        Project.user_id == user.user_id,
        func.lower(Project.name) == name.strip().lower(),
    )
    if exclude_project_id is not None:
        statement = statement.where(Project.project_id != exclude_project_id)
    return db.scalar(statement) is not None


def create_project(db: Session, user: User, payload: ProjectCreate) -> ProjectOut:
    """Create one Project and its Topic associations atomically."""

    if _name_exists(db, user, payload.name):
        raise AppError(409, "duplicate_project_name", "A Project with this name already exists.")
    topics = owned_topics(db, user, payload.topic_ids)
    project = Project(
        user_id=user.user_id,
        name=payload.name,
        description=payload.description,
        status=str(payload.status),
    )
    db.add(project)
    db.flush()
    for topic in topics:
        db.add(ProjectTopic(project_id=project.project_id, topic_id=topic.topic_id))
    db.commit()
    db.refresh(project)
    return get_project(db, user, project.project_id)


def list_projects(
    db: Session,
    user: User,
    *,
    page: int,
    page_size: int,
    status: str | None = None,
    topic_id: uuid.UUID | None = None,
    query: str | None = None,
) -> tuple[list[ProjectOut], int, int, int]:
    """Return one filtered page of Projects."""

    safe_page, safe_size, offset = clean_page(page, page_size)
    filters = [Project.user_id == user.user_id]
    if status is not None:
        filters.append(Project.status == status)
    if topic_id is not None:
        owned_topic(db, user, topic_id)
        filters.append(
            Project.project_id.in_(
                select(ProjectTopic.project_id).where(ProjectTopic.topic_id == topic_id)
            )
        )
    if query:
        pattern = f"%{query.strip().lower()}%"
        filters.append(func.lower(Project.name).like(pattern))

    total = db.scalar(select(func.count(Project.project_id)).where(*filters)) or 0
    rows = db.scalars(
        select(Project)
        .where(*filters)
        .order_by(Project.updated_at.desc(), Project.project_id.asc())
        .offset(offset)
        .limit(safe_size)
    ).all()
    grouped = _topics_for_projects(db, [row.project_id for row in rows])
    return (
        [_project_out(row, grouped.get(row.project_id, [])) for row in rows],
        safe_page,
        safe_size,
        total,
    )


def get_project(db: Session, user: User, project_id: uuid.UUID) -> ProjectOut:
    """Return one Project with its Topic references."""

    project = owned_project(db, user, project_id)
    grouped = _topics_for_projects(db, [project.project_id])
    return _project_out(project, grouped.get(project.project_id, []))


def update_project(
    db: Session, user: User, project_id: uuid.UUID, payload: ProjectUpdate
) -> ProjectOut:
    """Apply a partial update to one Project."""

    project = owned_project(db, user, project_id)
    changes = payload.model_dump(exclude_unset=True)
    if "name" in changes and changes["name"] is not None:
        if _name_exists(db, user, changes["name"], project_id):
            raise AppError(409, "duplicate_project_name", "A Project with this name already exists.")
        project.name = changes["name"]
    if "description" in changes:
        project.description = changes["description"]
    if "status" in changes and changes["status"] is not None:
        project.status = str(changes["status"])
    if "topic_ids" in changes and changes["topic_ids"] is not None:
        topics = owned_topics(db, user, changes["topic_ids"])
        db.execute(delete(ProjectTopic).where(ProjectTopic.project_id == project_id))
        for topic in topics:
            db.add(ProjectTopic(project_id=project_id, topic_id=topic.topic_id))
    project.updated_at = utc_now()
    db.commit()
    return get_project(db, user, project_id)


def delete_project(db: Session, user: User, project_id: uuid.UUID) -> None:
    """Delete one Project and its associations.  Topics remain."""

    project = owned_project(db, user, project_id)
    db.execute(delete(ProjectTopic).where(ProjectTopic.project_id == project_id))
    db.delete(project)
    db.commit()


def add_topic(
    db: Session, user: User, project_id: uuid.UUID, topic_id: uuid.UUID
) -> ProjectOut:
    """Add one Topic to a Project.  A repeat call has no side effect."""

    owned_project(db, user, project_id)
    owned_topic(db, user, topic_id)
    existing = db.scalar(
        select(ProjectTopic).where(
            ProjectTopic.project_id == project_id,
            ProjectTopic.topic_id == topic_id,
        )
    )
    if existing is None:
        db.add(ProjectTopic(project_id=project_id, topic_id=topic_id))
        db.commit()
    return get_project(db, user, project_id)


def remove_topic(db: Session, user: User, project_id: uuid.UUID, topic_id: uuid.UUID) -> None:
    """Remove one Topic association from a Project."""

    owned_project(db, user, project_id)
    owned_topic(db, user, topic_id)
    db.execute(
        delete(ProjectTopic).where(
            ProjectTopic.project_id == project_id,
            ProjectTopic.topic_id == topic_id,
        )
    )
    db.commit()


def replace_topics(
    db: Session, user: User, project_id: uuid.UUID, topic_ids: list[uuid.UUID]
) -> ProjectOut:
    """Replace all Topic associations for a Project."""

    owned_project(db, user, project_id)
    topics = owned_topics(db, user, topic_ids)
    db.execute(delete(ProjectTopic).where(ProjectTopic.project_id == project_id))
    for topic in topics:
        db.add(ProjectTopic(project_id=project_id, topic_id=topic.topic_id))
    db.commit()
    return get_project(db, user, project_id)


def active_projects(db: Session, user: User, limit: int = 3) -> list[ProjectOut]:
    """Return active Projects for the Dashboard."""

    rows = db.scalars(
        select(Project)
        .where(
            Project.user_id == user.user_id,
            Project.status == ProjectStatus.ACTIVE.value,
        )
        .order_by(Project.updated_at.desc())
        .limit(limit)
    ).all()
    grouped = _topics_for_projects(db, [row.project_id for row in rows])
    return [_project_out(row, grouped.get(row.project_id, [])) for row in rows]

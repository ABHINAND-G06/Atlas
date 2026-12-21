"""Topic organization endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_csrf
from app.db.models import User
from app.db.session import get_db
from app.schemas.common import Paginated
from app.schemas.resource import ResourceOut
from app.schemas.session import SessionOut
from app.schemas.task import TaskOut
from app.schemas.topic import TopicCreate, TopicOut, TopicTreeOut, TopicUpdate
from app.services import resource_service, session_service, task_service, topic_service
from app.services.pagination import build_page_meta

router = APIRouter(
    prefix="/topics",
    tags=["Topics"],
    dependencies=[Depends(get_current_user), Depends(require_csrf)],
)


@router.get("", response_model=Paginated[TopicOut])
def list_topics(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    parent_id: uuid.UUID | None = None,
    root: bool = False,
    status: str | None = Query(default=None, pattern="^(active|archived)$"),
    q: str | None = Query(default=None, max_length=120),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Paginated[TopicOut]:
    """Return a filtered page of Topics."""

    items, safe_page, safe_size, total = topic_service.list_topics(
        db,
        user,
        page=page,
        page_size=page_size,
        parent_id=parent_id,
        root_only=root,
        status=status,
        query=q,
    )
    return Paginated[TopicOut](
        data=items,
        pagination=build_page_meta(safe_page, safe_size, total),
    )


@router.get("/tree", response_model=list[TopicTreeOut])
def tree(
    status: str | None = Query(default="active", pattern="^(active|archived)$"),
    q: str | None = Query(default=None, max_length=120),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[TopicTreeOut]:
    """Return the nested Topic hierarchy."""

    return topic_service.topic_tree(db, user, status=status, query=q)


@router.post("", response_model=TopicOut, status_code=status.HTTP_201_CREATED)
def create_topic(
    payload: TopicCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TopicOut:
    """Create one Topic."""

    return topic_service.create_topic(
        db,
        user,
        name=payload.name,
        description=payload.description,
        parent_topic_id=payload.parent_topic_id,
    )


@router.get("/{topic_id}", response_model=TopicOut)
def get_topic(
    topic_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TopicOut:
    """Return one Topic with context."""

    return topic_service.get_topic_detail(db, user, topic_id)


@router.patch("/{topic_id}", response_model=TopicOut)
def update_topic(
    topic_id: uuid.UUID,
    payload: TopicUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TopicOut:
    """Update one Topic or move it in the hierarchy."""

    changes = payload.model_dump(exclude_unset=True)
    return topic_service.update_topic(
        db,
        user,
        topic_id,
        name=payload.name,
        description=payload.description,
        parent_topic_id=payload.parent_topic_id,
        move_to_root=payload.move_to_root,
        status=payload.status,
        update_fields=set(changes.keys()),
    )


@router.get("/{topic_id}/children", response_model=list[TopicOut])
def children(
    topic_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[TopicOut]:
    """Return direct child Topics."""

    return topic_service.list_children(db, user, topic_id)


@router.get("/{topic_id}/resources", response_model=Paginated[ResourceOut])
def topic_resources(
    topic_id: uuid.UUID,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Paginated[ResourceOut]:
    """Return Resources associated with one Topic."""

    items, safe_page, safe_size, total = resource_service.list_resources(
        db, user, page=page, page_size=page_size, topic_id=topic_id
    )
    return Paginated[ResourceOut](
        data=items,
        pagination=build_page_meta(safe_page, safe_size, total),
    )


@router.get("/{topic_id}/sessions", response_model=Paginated[SessionOut])
def topic_sessions(
    topic_id: uuid.UUID,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Paginated[SessionOut]:
    """Return Learning Sessions associated with one Topic."""

    items, safe_page, safe_size, total = session_service.list_sessions(
        db, user, page=page, page_size=page_size, topic_id=topic_id
    )
    return Paginated[SessionOut](
        data=items,
        pagination=build_page_meta(safe_page, safe_size, total),
    )


@router.get("/{topic_id}/tasks", response_model=list[TaskOut])
def topic_tasks(
    topic_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[TaskOut]:
    """Return Learning Tasks associated with one Topic."""

    return task_service.tasks_for_topic(db, user, topic_id)

"""Project endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_csrf
from app.db.models import User
from app.db.session import get_db
from app.schemas.common import Paginated
from app.schemas.learning_path import (
    TopicAssociationReplace,
    TopicAssociationRequest,
)
from app.schemas.project import ProjectCreate, ProjectOut, ProjectUpdate
from app.services import project_service
from app.services.pagination import build_page_meta

router = APIRouter(
    prefix="/projects",
    tags=["Projects"],
    dependencies=[Depends(get_current_user), Depends(require_csrf)],
)


@router.get("", response_model=Paginated[ProjectOut])
def list_projects(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status_filter: str | None = Query(
        default=None,
        alias="status",
        pattern="^(planning|active|completed|archived)$",
    ),
    topic_id: uuid.UUID | None = None,
    q: str | None = Query(default=None, max_length=120),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Paginated[ProjectOut]:
    """Return a filtered page of Projects."""

    items, safe_page, safe_size, total = project_service.list_projects(
        db,
        user,
        page=page,
        page_size=page_size,
        status=status_filter,
        topic_id=topic_id,
        query=q,
    )
    return Paginated[ProjectOut](
        data=items,
        pagination=build_page_meta(safe_page, safe_size, total),
    )


@router.post("", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProjectOut:
    """Create one Project with optional Topic associations."""

    return project_service.create_project(db, user, payload)


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(
    project_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProjectOut:
    """Return one Project."""

    return project_service.get_project(db, user, project_id)


@router.patch("/{project_id}", response_model=ProjectOut)
def update_project(
    project_id: uuid.UUID,
    payload: ProjectUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProjectOut:
    """Update one Project or replace its Topic associations."""

    return project_service.update_project(db, user, project_id, payload)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Delete one Project.  Its Topics remain."""

    project_service.delete_project(db, user, project_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{project_id}/topics", response_model=ProjectOut)
def add_topic(
    project_id: uuid.UUID,
    payload: TopicAssociationRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProjectOut:
    """Add one Topic association to a Project."""

    return project_service.add_topic(db, user, project_id, payload.topic_id)


@router.put("/{project_id}/topics", response_model=ProjectOut)
def replace_topics(
    project_id: uuid.UUID,
    payload: TopicAssociationReplace,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProjectOut:
    """Replace all Topic associations for a Project."""

    return project_service.replace_topics(db, user, project_id, payload.topic_ids)


@router.delete("/{project_id}/topics/{topic_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_topic(
    project_id: uuid.UUID,
    topic_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Remove one Topic association from a Project."""

    project_service.remove_topic(db, user, project_id, topic_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

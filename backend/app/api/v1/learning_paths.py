"""Learning Path endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_csrf
from app.db.models import User
from app.db.session import get_db
from app.schemas.common import Paginated
from app.schemas.learning_path import (
    LearningPathCreate,
    LearningPathDetail,
    LearningPathOut,
    LearningPathUpdate,
    TopicAssociationReplace,
    TopicAssociationRequest,
)
from app.schemas.topic import TopicOut
from app.services import learning_path_service
from app.services.pagination import build_page_meta

router = APIRouter(
    prefix="/learning-paths",
    tags=["Learning Paths"],
    dependencies=[Depends(get_current_user), Depends(require_csrf)],
)


@router.get("", response_model=Paginated[LearningPathOut])
def list_paths(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status_filter: str | None = Query(
        default=None,
        alias="status",
        pattern="^(active|paused|completed|archived)$",
    ),
    q: str | None = Query(default=None, max_length=120),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Paginated[LearningPathOut]:
    """Return a filtered page of Learning Paths."""

    items, safe_page, safe_size, total = learning_path_service.list_learning_paths(
        db,
        user,
        page=page,
        page_size=page_size,
        status=status_filter,
        query=q,
    )
    return Paginated[LearningPathOut](
        data=items,
        pagination=build_page_meta(safe_page, safe_size, total),
    )


@router.post("", response_model=LearningPathDetail, status_code=status.HTTP_201_CREATED)
def create_path(
    payload: LearningPathCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LearningPathDetail:
    """Create a Learning Path with Topic associations."""

    return learning_path_service.create_learning_path(db, user, payload)


@router.get("/{path_id}", response_model=LearningPathDetail)
def get_path(
    path_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LearningPathDetail:
    """Return one Learning Path with Topics and derived progress."""

    return learning_path_service.get_learning_path(db, user, path_id)


@router.patch("/{path_id}", response_model=LearningPathDetail)
def update_path(
    path_id: uuid.UUID,
    payload: LearningPathUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LearningPathDetail:
    """Update one Learning Path."""

    return learning_path_service.update_learning_path(db, user, path_id, payload)


@router.delete("/{path_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_path(
    path_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Delete a Learning Path.  Its Topics remain."""

    learning_path_service.delete_learning_path(db, user, path_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{path_id}/topics", response_model=list[TopicOut])
def path_topics(
    path_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[TopicOut]:
    """Return Topics associated with one Learning Path."""

    return learning_path_service.get_learning_path(db, user, path_id).topics


@router.post("/{path_id}/topics", response_model=LearningPathDetail)
def add_topic(
    path_id: uuid.UUID,
    payload: TopicAssociationRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LearningPathDetail:
    """Add one Topic to a Learning Path."""

    return learning_path_service.add_topic(db, user, path_id, payload.topic_id)


@router.put("/{path_id}/topics", response_model=LearningPathDetail)
def replace_topics(
    path_id: uuid.UUID,
    payload: TopicAssociationReplace,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LearningPathDetail:
    """Replace all Topic associations for a Learning Path."""

    return learning_path_service.replace_topics(db, user, path_id, payload.topic_ids)


@router.delete("/{path_id}/topics/{topic_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_topic(
    path_id: uuid.UUID,
    topic_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Remove one Topic association from a Learning Path."""

    learning_path_service.remove_topic(db, user, path_id, topic_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

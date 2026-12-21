"""Progress read endpoints for Topics and Learning Paths."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_csrf
from app.db.models import User
from app.db.session import get_db
from app.schemas.progress import (
    LearningPathProgressOut,
    ProgressOverviewOut,
    TopicProgressOut,
)
from app.services import learning_path_service, progress_service
from app.services.ownership import owned_path, owned_topic

router = APIRouter(
    prefix="/progress",
    tags=["Progress"],
    dependencies=[Depends(get_current_user), Depends(require_csrf)],
)


@router.get("", response_model=ProgressOverviewOut)
def progress_overview(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> ProgressOverviewOut:
    """Return progress for all active Topics."""

    return progress_service.progress_overview(db, user)


@router.get("/topics/{topic_id}", response_model=TopicProgressOut)
def topic_progress(
    topic_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TopicProgressOut:
    """Return authoritative progress for one owned Topic."""

    topic = owned_topic(db, user, topic_id)
    return progress_service.get_topic_progress_out(db, user, topic)


@router.get(
    "/learning-paths/{path_id}",
    response_model=LearningPathProgressOut,
)
def learning_path_progress(
    path_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LearningPathProgressOut:
    """Return derived progress for one owned Learning Path."""

    path = owned_path(db, user, path_id)
    return progress_service.learning_path_progress(
        db, user, path.learning_path_id, path.name, path.status
    )

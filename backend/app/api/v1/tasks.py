"""Learning Task endpoints."""

from __future__ import annotations

import uuid
from datetime import date

from fastapi import APIRouter, Depends, Header, Query, Response, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_csrf
from app.db.models import User
from app.db.session import get_db
from app.schemas.common import Paginated
from app.schemas.task import TaskCreate, TaskOut, TaskUpdate
from app.services import idempotency_service, task_service
from app.services.pagination import build_page_meta

router = APIRouter(
    prefix="/tasks",
    tags=["Learning Tasks"],
    dependencies=[Depends(get_current_user), Depends(require_csrf)],
)


@router.get("", response_model=Paginated[TaskOut])
def list_tasks(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    topic_id: uuid.UUID | None = None,
    status_filter: str | None = Query(
        default=None,
        alias="status",
        pattern="^(pending|in_progress|completed)$",
    ),
    priority: str | None = Query(default=None, pattern="^(low|medium|high)$"),
    due_from: date | None = None,
    due_to: date | None = None,
    q: str | None = Query(default=None, max_length=120),
    include_archived: bool = False,
    overdue: bool = False,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Paginated[TaskOut]:
    """Return a filtered page of Learning Tasks."""

    items, safe_page, safe_size, total = task_service.list_tasks(
        db,
        user,
        page=page,
        page_size=page_size,
        topic_id=topic_id,
        status=status_filter,
        priority=priority,
        due_from=due_from,
        due_to=due_to,
        query=q,
        include_archived=include_archived,
        overdue_only=overdue,
    )
    return Paginated[TaskOut](
        data=items,
        pagination=build_page_meta(safe_page, safe_size, total),
    )


@router.post("", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
def create_task(
    payload: TaskCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskOut:
    """Create one Learning Task."""

    return task_service.create_task(db, user, payload)


@router.get("/{task_id}", response_model=TaskOut)
def get_task(
    task_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskOut:
    """Return one Learning Task."""

    return task_service.get_task(db, user, task_id)


@router.patch("/{task_id}", response_model=TaskOut)
def update_task(
    task_id: uuid.UUID,
    payload: TaskUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskOut:
    """Update one Learning Task."""

    return task_service.update_task(db, user, task_id, payload)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def archive_task(
    task_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Archive one Learning Task."""

    task_service.archive_task(db, user, task_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{task_id}/complete", response_model=TaskOut)
def complete_task(
    task_id: uuid.UUID,
    idempotency_key: str | None = Header(default=None, alias="X-Idempotency-Key"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Complete one Learning Task and award XP once."""

    guard = idempotency_service.begin(
        db,
        user,
        "task.complete",
        idempotency_key,
        {"task_id": str(task_id)},
    )
    if guard.is_replay:
        return JSONResponse(
            status_code=guard.replay_status or 200,
            content=guard.replay_body or {},
            headers={"Idempotent-Replay": "true"},
        )
    try:
        result = task_service.complete_task(db, user, task_id)
    except Exception:
        idempotency_service.abort(db, guard)
        raise
    idempotency_service.finish(db, guard, 200, result.model_dump(mode="json"))
    return result

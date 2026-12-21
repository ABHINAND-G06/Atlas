"""Learning Session endpoints."""

from __future__ import annotations

import uuid
from datetime import date

from fastapi import APIRouter, Depends, Header, Query, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_csrf
from app.db.models import User
from app.db.session import get_db
from app.schemas.common import Paginated
from app.schemas.session import (
    SessionComplete,
    SessionCreate,
    SessionDetail,
    SessionOut,
    SessionUpdate,
)
from app.services import idempotency_service, session_service
from app.services.pagination import build_page_meta

router = APIRouter(
    prefix="/sessions",
    tags=["Learning Sessions"],
    dependencies=[Depends(get_current_user), Depends(require_csrf)],
)


@router.get("", response_model=Paginated[SessionOut])
def list_sessions(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    topic_id: uuid.UUID | None = None,
    status_filter: str | None = Query(
        default=None, alias="status", pattern="^(active|completed)$"
    ),
    date_from: date | None = None,
    date_to: date | None = None,
    q: str | None = Query(default=None, max_length=200),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Paginated[SessionOut]:
    """Return a filtered page of Learning Sessions."""

    items, safe_page, safe_size, total = session_service.list_sessions(
        db,
        user,
        page=page,
        page_size=page_size,
        topic_id=topic_id,
        status=status_filter,
        date_from=date_from,
        date_to=date_to,
        query=q,
    )
    return Paginated[SessionOut](
        data=items,
        pagination=build_page_meta(safe_page, safe_size, total),
    )


@router.post("", response_model=SessionDetail, status_code=status.HTTP_201_CREATED)
def start_session(
    payload: SessionCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SessionDetail:
    """Start one Learning Session."""

    return session_service.start_session(db, user, payload)


@router.get("/{session_id}", response_model=SessionDetail)
def get_session(
    session_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SessionDetail:
    """Return one Learning Session with full context."""

    return session_service.get_session_detail(db, user, session_id)


@router.patch("/{session_id}", response_model=SessionDetail)
def update_session(
    session_id: uuid.UUID,
    payload: SessionUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SessionDetail:
    """Update Session notes or summary."""

    return session_service.update_session(db, user, session_id, payload)


@router.post("/{session_id}/complete", response_model=SessionDetail)
def complete_session(
    session_id: uuid.UUID,
    payload: SessionComplete,
    idempotency_key: str | None = Header(default=None, alias="X-Idempotency-Key"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Complete one Learning Session and record its context.

    Atlas creates the progress, XP, streak and Achievement effects in the
    same transaction.  The endpoint supports the X-Idempotency-Key header.
    """

    guard = idempotency_service.begin(
        db,
        user,
        "session.complete",
        idempotency_key,
        {"session_id": str(session_id), **payload.model_dump(mode="json")},
    )
    if guard.is_replay:
        return JSONResponse(
            status_code=guard.replay_status or 200,
            content=guard.replay_body or {},
            headers={"Idempotent-Replay": "true"},
        )
    try:
        result = session_service.complete_session(db, user, session_id, payload)
    except Exception:
        idempotency_service.abort(db, guard)
        raise
    idempotency_service.finish(db, guard, 200, result.model_dump(mode="json"))
    return result

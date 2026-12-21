"""Learner profile endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_csrf
from app.db.models import User
from app.db.session import get_db
from app.schemas.auth import ProfileUpdateRequest, UserOut
from app.services import auth_service

router = APIRouter(prefix="/users", tags=["Learners"])


@router.get("/me", response_model=UserOut)
def get_profile(user: User = Depends(get_current_user)) -> UserOut:
    """Return the authenticated learner profile."""

    return auth_service.user_out(user)


@router.patch("/me", response_model=UserOut, dependencies=[Depends(require_csrf)])
def update_profile(
    payload: ProfileUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserOut:
    """Update the learner's display name, timezone or goal."""

    updated = auth_service.update_profile(db, user, payload)
    return auth_service.user_out(updated)

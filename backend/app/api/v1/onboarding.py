"""Onboarding endpoints for first-use setup."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_csrf
from app.db.models import User
from app.db.session import get_db
from app.schemas.onboarding import (
    OnboardingCompleteOut,
    OnboardingCompleteRequest,
    OnboardingOut,
    OnboardingUpdate,
)
from app.services import onboarding_service

router = APIRouter(prefix="/onboarding", tags=["Onboarding"])


@router.get("", response_model=OnboardingOut)
def get_state(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> OnboardingOut:
    """Return onboarding progress and suggestions."""

    return onboarding_service.get_onboarding(db, user)


@router.patch("", response_model=OnboardingOut, dependencies=[Depends(require_csrf)])
def update_state(
    payload: OnboardingUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OnboardingOut:
    """Save partial onboarding progress."""

    return onboarding_service.update_onboarding(db, user, payload)


@router.post("/complete", response_model=OnboardingCompleteOut, dependencies=[Depends(require_csrf)])
def complete(
    payload: OnboardingCompleteRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OnboardingCompleteOut:
    """Complete onboarding and create optional starter learning data."""

    return onboarding_service.complete_onboarding(db, user, payload)


@router.post("/skip", response_model=OnboardingOut, dependencies=[Depends(require_csrf)])
def skip(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> OnboardingOut:
    """Skip onboarding without creating starter data."""

    return onboarding_service.skip_onboarding(db, user)

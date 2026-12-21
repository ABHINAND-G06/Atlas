"""Advisory AI Mentor endpoints.

The endpoints read authorized context and never change learner records.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_csrf
from app.core.config import get_settings
from app.core.rate_limit import limiter
from app.db.models import User
from app.db.session import get_db
from app.schemas.ai import (
    AiResponseOut,
    ExplanationRequest,
    GreetingRequest,
    NextStepsRequest,
    OrganizationSuggestionsRequest,
    RecapRequest,
    RelationshipsRequest,
    ResourceRecommendationRequest,
    RevisionRequest,
)
from app.services import ai_service

router = APIRouter(
    prefix="/ai",
    tags=["AI Mentor"],
    dependencies=[Depends(get_current_user), Depends(require_csrf)],
)


def _allow(user: User) -> None:
    """Apply the per-learner AI request limit."""

    settings = get_settings()
    limiter.check(
        f"ai:{user.user_id}",
        limit=settings.ai_rate_limit_per_hour,
        window_seconds=3600,
    )


@router.post("/greeting", response_model=AiResponseOut)
def greeting(
    payload: GreetingRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AiResponseOut:
    """Return a contextual, non-blocking greeting."""

    _allow(user)
    return ai_service.greeting(db, user, payload)


@router.post("/recap", response_model=AiResponseOut)
def recap(
    payload: RecapRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AiResponseOut:
    """Return a recap of recent completed learning."""

    _allow(user)
    return ai_service.recap(db, user, payload)


@router.post("/explanations", response_model=AiResponseOut)
def explanations(
    payload: ExplanationRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AiResponseOut:
    """Return an explanation for an explicit learner question."""

    _allow(user)
    return ai_service.explanation(db, user, payload)


@router.post("/recommendations/next-steps", response_model=AiResponseOut)
def next_steps(
    payload: NextStepsRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AiResponseOut:
    """Return advisory next-step guidance."""

    _allow(user)
    return ai_service.next_steps(db, user, payload)


@router.post("/recommendations/resources", response_model=AiResponseOut)
def resource_recommendations(
    payload: ResourceRecommendationRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AiResponseOut:
    """Return advisory Resource recommendations."""

    _allow(user)
    return ai_service.resource_recommendations(db, user, payload)


@router.post("/recommendations/revision", response_model=AiResponseOut)
def revision(
    payload: RevisionRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AiResponseOut:
    """Return advisory revision guidance."""

    _allow(user)
    return ai_service.revision(db, user, payload)


@router.post("/relationships", response_model=AiResponseOut)
def relationships(
    payload: RelationshipsRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AiResponseOut:
    """Return suggested Topic relationships.  No relationship is saved."""

    _allow(user)
    return ai_service.relationships(db, user, payload)


@router.post("/organization/suggestions", response_model=AiResponseOut)
def organization_suggestions(
    payload: OrganizationSuggestionsRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AiResponseOut:
    """Return organization suggestions that need learner confirmation."""

    _allow(user)
    return ai_service.organization(db, user, payload)

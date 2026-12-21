"""Dashboard and Learning Continuity endpoints."""

from __future__ import annotations

import uuid
from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_csrf
from app.db.models import User
from app.db.session import get_db
from app.schemas.common import Paginated
from app.schemas.dashboard import (
    ContinuationOut,
    DashboardOut,
    DashboardSummaryResponse,
    LastLearnedTopicResponse,
    LearningHistoryDetailOut,
    PreviousDayResponse,
    RecentActivityResponse,
    ResumeOut,
    ResumeRequest,
    StatisticsResponse,
)
from app.schemas.gamification import StreakOut
from app.schemas.session import SessionOut
from app.services import dashboard_service, gamification_service
from app.services.pagination import build_page_meta

router = APIRouter(
    prefix="/dashboard",
    tags=["Dashboard"],
    dependencies=[Depends(get_current_user), Depends(require_csrf)],
)


@router.get("", response_model=DashboardOut)
def get_dashboard(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> DashboardOut:
    """Return all Dashboard data in one response."""

    return dashboard_service.dashboard(db, user)


@router.get("/summary", response_model=DashboardSummaryResponse)
def get_summary(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> DashboardSummaryResponse:
    """Return compact counts, streak and local date."""

    return DashboardSummaryResponse(
        summary=dashboard_service.summary(db, user),
        streak=gamification_service.streak_out(
            gamification_service.get_streak(db, user.user_id)
        ),
        today=dashboard_service.local_today(user.timezone),
        timezone=user.timezone,
    )


@router.get("/recent-activity", response_model=RecentActivityResponse)
def get_recent_activity(
    limit: int = Query(default=10, ge=1, le=50),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RecentActivityResponse:
    """Return recent learner activity in newest-first order."""

    return dashboard_service.recent_activity_response(db, user, limit=limit)


@router.get("/statistics", response_model=StatisticsResponse)
def get_statistics(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> StatisticsResponse:
    """Return a 14-day activity series and all-time statistics."""

    return dashboard_service.statistics_response(db, user)


@router.get("/previous-day", response_model=PreviousDayResponse)
def get_previous_day(
    day: date | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PreviousDayResponse:
    """Return the Previous-Day Snapshot in the learner's timezone."""

    return PreviousDayResponse(previous_day=dashboard_service.previous_day(db, user, day))


@router.get("/last-learned-topic", response_model=LastLearnedTopicResponse)
def get_last_learned_topic(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> LastLearnedTopicResponse:
    """Return the latest meaningful learning context."""

    return LastLearnedTopicResponse(
        last_learned_topic=dashboard_service.last_learned_topic(db, user)
    )


@router.post("/resume", response_model=ResumeOut)
def resume(
    payload: ResumeRequest | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResumeOut:
    """Return authorized context for continuing learning.

    The operation is read-only.  It never reactivates an old Session.
    """

    request = payload or ResumeRequest()
    return dashboard_service.resume(
        db,
        user,
        topic_id=request.topic_id,
        session_id=request.session_id,
    )


@router.get("/learning-history", response_model=Paginated[SessionOut])
def learning_history(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    topic_id: uuid.UUID | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Paginated[SessionOut]:
    """Return completed Learning Sessions for the continuity view."""

    items, safe_page, safe_size, total = dashboard_service.learning_history(
        db,
        user,
        page=page,
        page_size=page_size,
        topic_id=topic_id,
    )
    return Paginated[SessionOut](
        data=items,
        pagination=build_page_meta(safe_page, safe_size, total),
    )


@router.get(
    "/learning-history/{session_id}",
    response_model=LearningHistoryDetailOut,
)
def learning_history_detail(
    session_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LearningHistoryDetailOut:
    """Return one historical Session and its Topic progress."""

    session, percent = dashboard_service.history_detail(db, user, session_id)
    return LearningHistoryDetailOut(session=session, topic_progress=percent)


@router.get("/continuation", response_model=ContinuationOut)
def continuation(
    limit: int = Query(default=3, ge=1, le=10),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ContinuationOut:
    """Return advisory continuation options without changing data."""

    return dashboard_service.continuation(db, user, limit=limit)


def _streak_out(user: User, db: Session) -> StreakOut:
    """Return the learner's streak in API form."""

    return gamification_service.streak_out(gamification_service.get_streak(db, user.user_id))

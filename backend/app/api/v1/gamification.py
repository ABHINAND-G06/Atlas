"""Experience Point, streak and Achievement endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_csrf
from app.db.models import User
from app.db.session import get_db
from app.schemas.common import Paginated
from app.schemas.gamification import (
    AchievementOut,
    GamificationSummaryOut,
    StreakOut,
    XpRecordOut,
)
from app.services import gamification_service
from app.services.pagination import build_page_meta

router = APIRouter(
    prefix="/gamification",
    tags=["Gamification"],
    dependencies=[Depends(get_current_user), Depends(require_csrf)],
)


@router.get("", response_model=GamificationSummaryOut)
def get_summary(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> GamificationSummaryOut:
    """Return XP, level, streak and Achievement state."""

    return gamification_service.summary(db, user)


@router.get("/xp", response_model=Paginated[XpRecordOut])
def xp_history(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Paginated[XpRecordOut]:
    """Return one page of Experience Point history."""

    items, total = gamification_service.xp_history(db, user, page, page_size)
    return Paginated[XpRecordOut](
        data=items,
        pagination=build_page_meta(page, page_size, total),
    )


@router.get("/achievements", response_model=list[AchievementOut])
def achievements(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[AchievementOut]:
    """Return all Achievement definitions and earned state."""

    return gamification_service.achievement_list(db, user)


@router.get("/streak", response_model=StreakOut)
def streak(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> StreakOut:
    """Return the learner's streak state."""

    return gamification_service.streak_out(gamification_service.get_streak(db, user.user_id))

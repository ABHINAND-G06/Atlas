"""Experience Points, streaks and Achievements for Atlas."""

from __future__ import annotations

import uuid
from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.base import utc_now
from app.db.models import (
    Achievement,
    LearningPath,
    LearningSession,
    Streak,
    Task,
    Topic,
    User,
    UserAchievement,
    XpRecord,
)
from app.domain.constants import (
    AchievementMetric,
    SessionStatus,
    TaskStatus,
    XpSource,
)
from app.schemas.gamification import (
    AchievementOut,
    GamificationSummaryOut,
    StreakOut,
    XpRecordOut,
)
from app.services.time_utils import ensure_utc, local_date

ACHIEVEMENT_SEEDS: list[dict[str, object]] = [
    {
        "code": "first_session",
        "name": "First Light",
        "description": "Record your first completed Learning Session.",
        "metric": AchievementMetric.SESSIONS_COMPLETED.value,
        "threshold": 1,
        "xp_reward": 25,
    },
    {
        "code": "five_sessions",
        "name": "Steady Rhythm",
        "description": "Complete five Learning Sessions.",
        "metric": AchievementMetric.SESSIONS_COMPLETED.value,
        "threshold": 5,
        "xp_reward": 50,
    },
    {
        "code": "first_task",
        "name": "First Step",
        "description": "Complete your first Learning Task.",
        "metric": AchievementMetric.TASKS_COMPLETED.value,
        "threshold": 1,
        "xp_reward": 15,
    },
    {
        "code": "ten_tasks",
        "name": "Task Tamer",
        "description": "Complete ten Learning Tasks.",
        "metric": AchievementMetric.TASKS_COMPLETED.value,
        "threshold": 10,
        "xp_reward": 50,
    },
    {
        "code": "streak_3",
        "name": "Three-Day Trail",
        "description": "Learn on three days in a row.",
        "metric": AchievementMetric.STREAK_DAYS.value,
        "threshold": 3,
        "xp_reward": 30,
    },
    {
        "code": "streak_7",
        "name": "Week of Momentum",
        "description": "Learn on seven days in a row.",
        "metric": AchievementMetric.STREAK_DAYS.value,
        "threshold": 7,
        "xp_reward": 70,
    },
    {
        "code": "organizer_5",
        "name": "Cartographer",
        "description": "Create five Topics.",
        "metric": AchievementMetric.TOPICS_CREATED.value,
        "threshold": 5,
        "xp_reward": 25,
    },
    {
        "code": "path_builder",
        "name": "Path Finder",
        "description": "Create your first Learning Path.",
        "metric": AchievementMetric.PATHS_CREATED.value,
        "threshold": 1,
        "xp_reward": 20,
    },
]


def seed_achievements(db: Session) -> None:
    """Create missing Achievement definitions.  The operation is idempotent."""

    existing = set(db.scalars(select(Achievement.code)).all())
    changed = False
    for item in ACHIEVEMENT_SEEDS:
        code = str(item["code"])
        if code in existing:
            continue
        db.add(
            Achievement(
                code=code,
                name=str(item["name"]),
                description=str(item["description"]),
                metric=str(item["metric"]),
                threshold=int(item["threshold"]),
                xp_reward=int(item["xp_reward"]),
            )
        )
        changed = True
    if changed:
        db.commit()


def award_xp(
    db: Session,
    user_id: uuid.UUID,
    amount: int,
    source: str,
    source_id: str,
    *,
    commit: bool = False,
) -> XpRecord | None:
    """Award Experience Points once for one source record.

    The unique database constraint on (user_id, source, source_id) makes
    duplicate awards impossible.
    """

    if amount <= 0:
        return None
    existing = db.scalar(
        select(XpRecord).where(
            XpRecord.user_id == user_id,
            XpRecord.source == source,
            XpRecord.source_id == source_id,
        )
    )
    if existing is not None:
        return None
    record = XpRecord(
        user_id=user_id,
        amount=amount,
        source=source,
        source_id=source_id,
    )
    db.add(record)
    db.flush()
    if commit:
        db.commit()
    return record


def record_streak_activity(
    db: Session, user: User, activity_at, *, commit: bool = False
) -> Streak:
    """Update the learner's streak for one meaningful activity event.

    The streak uses the learner's saved timezone.  A retry on the same
    local day does not increase the streak.
    """

    activity_day = local_date(activity_at, user.timezone) or local_date(utc_now(), user.timezone)
    if activity_day is None:
        activity_day = utc_now().date()

    streak = db.scalar(select(Streak).where(Streak.user_id == user.user_id))
    if streak is None:
        streak = Streak(
            user_id=user.user_id,
            current_length=0,
            longest_length=0,
        )
        db.add(streak)

    last_day = streak.last_activity_date
    if last_day is None:
        streak.current_length = 1
    elif activity_day == last_day:
        streak.current_length = max(1, streak.current_length)
    elif activity_day == last_day + timedelta(days=1):
        streak.current_length += 1
    elif activity_day > last_day:
        streak.current_length = 1
    else:
        # An older activity must not reduce a newer streak.
        streak.current_length = max(1, streak.current_length)

    streak.last_activity_date = max(activity_day, last_day) if last_day else activity_day
    streak.longest_length = max(streak.longest_length, streak.current_length)
    db.flush()
    if commit:
        db.commit()
    return streak


def _achievement_value(
    db: Session,
    user: User,
    metric: str,
    streak: Streak | None,
) -> int:
    """Return the current metric value used to evaluate Achievements."""

    if metric == AchievementMetric.SESSIONS_COMPLETED.value:
        return db.scalar(
            select(func.count(LearningSession.session_id)).where(
                LearningSession.user_id == user.user_id,
                LearningSession.status == SessionStatus.COMPLETED.value,
            )
        ) or 0
    if metric == AchievementMetric.TASKS_COMPLETED.value:
        return db.scalar(
            select(func.count(Task.task_id)).where(
                Task.user_id == user.user_id,
                Task.status == TaskStatus.COMPLETED.value,
            )
        ) or 0
    if metric == AchievementMetric.STREAK_DAYS.value:
        if streak is None:
            return 0
        return max(streak.current_length, streak.longest_length)
    if metric == AchievementMetric.TOPICS_CREATED.value:
        return db.scalar(
            select(func.count(Topic.topic_id)).where(Topic.user_id == user.user_id)
        ) or 0
    if metric == AchievementMetric.PATHS_CREATED.value:
        return db.scalar(
            select(func.count(LearningPath.learning_path_id)).where(
                LearningPath.user_id == user.user_id
            )
        ) or 0
    return 0


def check_achievements(db: Session, user: User, *, commit: bool = False) -> list[Achievement]:
    """Award all newly earned Achievements and their XP rewards."""

    streak = db.scalar(select(Streak).where(Streak.user_id == user.user_id))
    earned_ids = set(
        db.scalars(
            select(UserAchievement.achievement_id).where(UserAchievement.user_id == user.user_id)
        ).all()
    )
    definitions = db.scalars(select(Achievement)).all()
    newly_earned: list[Achievement] = []

    for definition in definitions:
        if definition.achievement_id in earned_ids:
            continue
        value = _achievement_value(db, user, definition.metric, streak)
        if value < definition.threshold:
            continue
        db.add(
            UserAchievement(
                user_id=user.user_id,
                achievement_id=definition.achievement_id,
            )
        )
        if definition.xp_reward > 0:
            award_xp(
                db,
                user.user_id,
                definition.xp_reward,
                XpSource.ACHIEVEMENT_EARNED.value,
                definition.code,
            )
        newly_earned.append(definition)

    db.flush()
    if commit:
        db.commit()
    return newly_earned


def xp_total(db: Session, user_id: uuid.UUID) -> int:
    """Return the learner's total Experience Points."""

    return db.scalar(select(func.coalesce(func.sum(XpRecord.amount), 0)).where(XpRecord.user_id == user_id)) or 0


def get_streak(db: Session, user_id: uuid.UUID) -> Streak | None:
    """Return the streak record for the learner."""

    return db.scalar(select(Streak).where(Streak.user_id == user_id))


def streak_out(streak: Streak | None) -> StreakOut:
    """Convert a streak record to API form."""

    if streak is None:
        return StreakOut(current_length=0, longest_length=0, last_activity_date=None)
    return StreakOut(
        current_length=streak.current_length,
        longest_length=streak.longest_length,
        last_activity_date=streak.last_activity_date.isoformat() if streak.last_activity_date else None,
    )


def achievement_list(db: Session, user: User) -> list[AchievementOut]:
    """Return all Achievement definitions and the learner's earned state."""

    rows = db.execute(
        select(Achievement, UserAchievement.earned_at)
        .outerjoin(
            UserAchievement,
            (UserAchievement.achievement_id == Achievement.achievement_id)
            & (UserAchievement.user_id == user.user_id),
        )
        .order_by(Achievement.threshold.asc(), Achievement.name.asc())
    ).all()
    return [
        AchievementOut(
            achievement_id=definition.achievement_id,
            code=definition.code,
            name=definition.name,
            description=definition.description,
            metric=definition.metric,
            threshold=definition.threshold,
            xp_reward=definition.xp_reward,
            earned=earned_at is not None,
            earned_at=earned_at,
        )
        for definition, earned_at in rows
    ]


def summary(db: Session, user: User) -> GamificationSummaryOut:
    """Return the learner's XP, streak and Achievement summary."""

    total = xp_total(db, user.user_id)
    level = 1 + total // 250
    into_level = total % 250
    recent = db.scalars(
        select(XpRecord)
        .where(XpRecord.user_id == user.user_id)
        .order_by(XpRecord.created_at.desc())
        .limit(10)
    ).all()
    return GamificationSummaryOut(
        xp_total=total,
        level=level,
        xp_into_level=into_level,
        xp_for_next_level=250,
        streak=streak_out(get_streak(db, user.user_id)),
        achievements=achievement_list(db, user),
        recent_xp=[
            XpRecordOut(
                xp_record_id=item.xp_record_id,
                amount=item.amount,
                source=item.source,
                source_id=item.source_id,
                created_at=item.created_at,
            )
            for item in recent
        ],
    )


def xp_history(db: Session, user: User, page: int, page_size: int) -> tuple[list[XpRecordOut], int]:
    """Return one page of Experience Point history."""

    total = db.scalar(select(func.count(XpRecord.xp_record_id)).where(XpRecord.user_id == user.user_id)) or 0
    rows = db.scalars(
        select(XpRecord)
        .where(XpRecord.user_id == user.user_id)
        .order_by(XpRecord.created_at.desc(), XpRecord.xp_record_id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    items = [
        XpRecordOut(
            xp_record_id=item.xp_record_id,
            amount=item.amount,
            source=item.source,
            source_id=item.source_id,
            created_at=item.created_at,
        )
        for item in rows
    ]
    return items, total


def streak_ending_on(activity_days: set[date], day: date) -> int:
    """Return the consecutive-day streak that ends on the supplied day."""

    length = 0
    cursor = day
    while cursor in activity_days:
        length += 1
        cursor -= timedelta(days=1)
    return length


def activity_days_between(
    db: Session, user: User, start_utc, end_utc
) -> set[date]:
    """Return local activity dates with completed Sessions or Tasks."""

    sessions = db.execute(
        select(LearningSession.ended_at, LearningSession.started_at).where(
            LearningSession.user_id == user.user_id,
            LearningSession.status == SessionStatus.COMPLETED.value,
            LearningSession.ended_at.is_not(None),
            LearningSession.ended_at >= start_utc,
            LearningSession.ended_at < end_utc,
        )
    ).all()
    tasks = db.scalars(
        select(Task.completed_at).where(
            Task.user_id == user.user_id,
            Task.status == TaskStatus.COMPLETED.value,
            Task.completed_at.is_not(None),
            Task.completed_at >= start_utc,
            Task.completed_at < end_utc,
        )
    ).all()
    days: set[date] = set()
    for ended_at, started_at in sessions:
        converted = local_date(ended_at or started_at, user.timezone)
        if converted:
            days.add(converted)
    for completed_at in tasks:
        converted = local_date(completed_at, user.timezone)
        if converted:
            days.add(converted)
    return days


def normalize_activity(value) -> object:
    """Return an activity datetime in UTC.  Kept for service symmetry."""

    return ensure_utc(value)

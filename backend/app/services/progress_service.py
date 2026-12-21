"""Progress calculation for Topics and derived Learning Path progress."""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.base import utc_now
from app.db.models import (
    LearningPathTopic,
    LearningSession,
    Task,
    Topic,
    TopicProgress,
    User,
)
from app.domain.constants import SESSION_TARGET_FOR_PROGRESS, SessionStatus, TaskStatus
from app.schemas.progress import (
    LearningPathProgressOut,
    PathTopicProgress,
    ProgressOverviewOut,
    TopicProgressOut,
)
from app.services.time_utils import ensure_utc


def calculate_percent(
    *, completed_tasks: int, total_tasks: int, completed_sessions: int
) -> int:
    """Return a transparent Topic progress percentage.

    The formula uses 70 percent task completion and 30 percent session
    engagement.  Session engagement reaches its target after three
    completed Sessions.  A Topic without Tasks uses Session engagement
    alone.  The result is always between 0 and 100.
    """

    if total_tasks > 0:
        task_ratio = min(max(completed_tasks / total_tasks, 0.0), 1.0)
        session_ratio = min(max(completed_sessions / SESSION_TARGET_FOR_PROGRESS, 0.0), 1.0)
        percent = round(100 * (0.7 * task_ratio + 0.3 * session_ratio))
    else:
        session_ratio = min(max(completed_sessions / SESSION_TARGET_FOR_PROGRESS, 0.0), 1.0)
        percent = round(100 * session_ratio)
    return max(0, min(percent, 100))


def recompute_topic_progress(
    db: Session, user: User, topic_id: uuid.UUID, *, commit: bool = True
) -> TopicProgress:
    """Recalculate and persist progress for one Topic.

    The function counts authoritative Tasks and Sessions.  It is safe to
    call after a retry because it replaces values instead of adding them.
    """

    total_tasks = db.scalar(
        select(func.count(Task.task_id)).where(
            Task.user_id == user.user_id,
            Task.topic_id == topic_id,
            Task.archived_at.is_(None),
        )
    ) or 0
    completed_tasks = db.scalar(
        select(func.count(Task.task_id)).where(
            Task.user_id == user.user_id,
            Task.topic_id == topic_id,
            Task.archived_at.is_(None),
            Task.status == TaskStatus.COMPLETED.value,
        )
    ) or 0
    completed_sessions = db.scalar(
        select(func.count(LearningSession.session_id)).where(
            LearningSession.user_id == user.user_id,
            LearningSession.topic_id == topic_id,
            LearningSession.status == SessionStatus.COMPLETED.value,
        )
    ) or 0

    last_session_at = db.scalar(
        select(func.max(LearningSession.ended_at)).where(
            LearningSession.user_id == user.user_id,
            LearningSession.topic_id == topic_id,
            LearningSession.status == SessionStatus.COMPLETED.value,
        )
    )
    last_task_at = db.scalar(
        select(func.max(Task.completed_at)).where(
            Task.user_id == user.user_id,
            Task.topic_id == topic_id,
            Task.status == TaskStatus.COMPLETED.value,
        )
    )
    activity_values = [value for value in (last_session_at, last_task_at) if value is not None]
    last_activity_at = max(activity_values) if activity_values else None

    percent = calculate_percent(
        completed_tasks=completed_tasks,
        total_tasks=total_tasks,
        completed_sessions=completed_sessions,
    )

    record = db.scalar(
        select(TopicProgress).where(
            TopicProgress.user_id == user.user_id,
            TopicProgress.topic_id == topic_id,
        )
    )
    if record is None:
        record = TopicProgress(user_id=user.user_id, topic_id=topic_id)
        db.add(record)

    record.percent = percent
    record.completed_tasks = completed_tasks
    record.total_tasks = total_tasks
    record.completed_sessions = completed_sessions
    record.last_activity_at = ensure_utc(last_activity_at)
    record.updated_at = utc_now()
    db.flush()

    if commit:
        db.commit()
        db.refresh(record)
    return record


def get_topic_progress(db: Session, user: User, topic_id: uuid.UUID) -> TopicProgress:
    """Return progress for one Topic, creating a zero record when needed."""

    record = db.scalar(
        select(TopicProgress).where(
            TopicProgress.user_id == user.user_id,
            TopicProgress.topic_id == topic_id,
        )
    )
    if record is None:
        record = recompute_topic_progress(db, user, topic_id)
    return record


def get_topic_progress_out(db: Session, user: User, topic: Topic) -> TopicProgressOut:
    """Return progress for one Topic in API form."""

    record = get_topic_progress(db, user, topic.topic_id)
    return TopicProgressOut(
        topic_id=topic.topic_id,
        topic_name=topic.name,
        percent=record.percent,
        completed_tasks=record.completed_tasks,
        total_tasks=record.total_tasks,
        completed_sessions=record.completed_sessions,
        last_activity_at=record.last_activity_at,
        updated_at=record.updated_at,
    )


def progress_map(db: Session, user_id: uuid.UUID, topic_ids: list[uuid.UUID]) -> dict[uuid.UUID, int]:
    """Return Topic progress percentages in one query."""

    if not topic_ids:
        return {}
    rows = db.execute(
        select(TopicProgress.topic_id, TopicProgress.percent).where(
            TopicProgress.user_id == user_id,
            TopicProgress.topic_id.in_(topic_ids),
        )
    ).all()
    return {row[0]: row[1] for row in rows}


def path_progress_percent(db: Session, user_id: uuid.UUID, path_id: uuid.UUID) -> int | None:
    """Return derived progress for one Learning Path.

    An empty Learning Path has undefined progress and returns None.
    """

    topic_ids = list(
        db.scalars(
            select(LearningPathTopic.topic_id).where(
                LearningPathTopic.learning_path_id == path_id
            )
        ).all()
    )
    if not topic_ids:
        return None
    values = progress_map(db, user_id, topic_ids)
    total = sum(values.get(topic_id, 0) for topic_id in topic_ids)
    return round(total / len(topic_ids))


def learning_path_progress(
    db: Session, user: User, path_id: uuid.UUID, path_name: str, status: str
) -> LearningPathProgressOut:
    """Return full derived progress for one Learning Path."""

    rows = db.execute(
        select(Topic, TopicProgress)
        .join(LearningPathTopic, LearningPathTopic.topic_id == Topic.topic_id)
        .outerjoin(
            TopicProgress,
            (TopicProgress.topic_id == Topic.topic_id)
            & (TopicProgress.user_id == user.user_id),
        )
        .where(LearningPathTopic.learning_path_id == path_id)
        .order_by(Topic.name.asc())
    ).all()

    topics = [
        PathTopicProgress(
            topic_id=topic.topic_id,
            topic_name=topic.name,
            percent=progress.percent if progress else 0,
            completed_tasks=progress.completed_tasks if progress else 0,
            total_tasks=progress.total_tasks if progress else 0,
            completed_sessions=progress.completed_sessions if progress else 0,
        )
        for topic, progress in rows
    ]
    percent = round(sum(item.percent for item in topics) / len(topics)) if topics else None
    return LearningPathProgressOut(
        learning_path_id=path_id,
        name=path_name,
        status=status,
        progress_percent=percent,
        topic_count=len(topics),
        topics=topics,
    )


def progress_overview(db: Session, user: User) -> ProgressOverviewOut:
    """Return all active Topic progress records for the learner."""

    rows = db.execute(
        select(Topic, TopicProgress)
        .outerjoin(
            TopicProgress,
            (TopicProgress.topic_id == Topic.topic_id)
            & (TopicProgress.user_id == user.user_id),
        )
        .where(Topic.user_id == user.user_id, Topic.status == "active")
        .order_by(Topic.name.asc())
    ).all()

    items: list[TopicProgressOut] = []
    for topic, record in rows:
        if record is None:
            record = recompute_topic_progress(db, user, topic.topic_id, commit=False)
        items.append(
            TopicProgressOut(
                topic_id=topic.topic_id,
                topic_name=topic.name,
                percent=record.percent,
                completed_tasks=record.completed_tasks,
                total_tasks=record.total_tasks,
                completed_sessions=record.completed_sessions,
                last_activity_at=record.last_activity_at,
                updated_at=record.updated_at,
            )
        )
    db.commit()
    average = round(sum(item.percent for item in items) / len(items)) if items else 0
    return ProgressOverviewOut(data=items, average_percent=average)

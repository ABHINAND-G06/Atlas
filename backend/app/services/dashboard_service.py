"""Dashboard aggregation and learning continuity services.

This module is read-oriented.  It reads authoritative records from the
domain services and does not own or modify their data.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.db.base import utc_now
from app.db.models import (
    LearningPath,
    LearningSession,
    Project,
    Resource,
    SessionResource,
    Task,
    Topic,
    TopicProgress,
    TopicResource,
    User,
    XpRecord,
)
from app.domain.constants import (
    ProjectStatus,
    ResourceStatus,
    SessionStatus,
    TaskStatus,
)
from app.schemas.dashboard import (
    ActivityOut,
    ContinuationItemOut,
    ContinuationOut,
    DailyActivityOut,
    DashboardOut,
    DashboardStatisticsOut,
    DashboardSummaryOut,
    LastLearnedTopicOut,
    PreviousDayOut,
    RecentActivityResponse,
    ResumeOut,
    StatisticsResponse,
    TopTopicOut,
)
from app.schemas.gamification import AchievementOut
from app.schemas.topic import TopicRef
from app.services import (
    gamification_service,
    learning_path_service,
    progress_service,
    resource_service,
    session_service,
    task_service,
    topic_service,
)
from app.services.ownership import owned_session, owned_topic
from app.services.time_utils import (
    day_bounds,
    duration_minutes,
    ensure_utc,
    local_date,
    local_now,
    local_today,
)


def greeting_for(user: User) -> str:
    """Return a time-aware greeting with the learner's first name."""

    hour = local_now(user.timezone).hour
    if hour < 12:
        part = "Good morning"
    elif hour < 18:
        part = "Good afternoon"
    else:
        part = "Good evening"
    first_name = user.display_name.strip().split(" ")[0] or "learner"
    return f"{part}, {first_name}."


def _count(db: Session, statement) -> int:
    """Return one scalar count as a non-negative integer."""

    return int(db.scalar(statement) or 0)


def _topic_name(db: Session, topic_id: uuid.UUID | None) -> str | None:
    """Return a Topic name or None."""

    if topic_id is None:
        return None
    return db.scalar(select(Topic.name).where(Topic.topic_id == topic_id))


def _session_minutes(db: Session, user: User, start: datetime, end: datetime) -> int:
    """Return total completed Session minutes inside a UTC range."""

    rows = db.execute(
        select(LearningSession.started_at, LearningSession.ended_at).where(
            LearningSession.user_id == user.user_id,
            LearningSession.status == SessionStatus.COMPLETED.value,
            LearningSession.ended_at.is_not(None),
            LearningSession.ended_at >= start,
            LearningSession.ended_at < end,
        )
    ).all()
    return sum(duration_minutes(started, ended) for started, ended in rows)


def last_learned_topic(db: Session, user: User) -> LastLearnedTopicOut | None:
    """Return the latest meaningful learning context.

    A completed Session qualifies first.  If the learner has no completed
    Session, the latest completed Task provides the context.  Starting a
    Session or viewing a Resource does not qualify by itself.
    """

    session = session_service.latest_completed_session(db, user)
    if session is not None:
        topic = db.get(Topic, session.topic_id)
        if topic is None:
            return None
        resource_rows = db.execute(
            select(Resource.resource_id, Resource.title, Resource.resource_type, Resource.location)
            .join(SessionResource, SessionResource.resource_id == Resource.resource_id)
            .where(SessionResource.session_id == session.session_id)
            .order_by(Resource.title.asc())
        ).all()
        open_tasks = _count(
            db,
            select(func.count(Task.task_id)).where(
                Task.user_id == user.user_id,
                Task.topic_id == topic.topic_id,
                Task.archived_at.is_(None),
                Task.status != TaskStatus.COMPLETED.value,
            ),
        )
        ended_at = ensure_utc(session.ended_at) or ensure_utc(session.started_at) or utc_now()
        return LastLearnedTopicOut(
            topic=TopicRef(topic_id=topic.topic_id, name=topic.name),
            source_type="session",
            session_id=session.session_id,
            completed_at=ended_at,
            summary=session.summary,
            notes=session.notes,
            duration_minutes=duration_minutes(session.started_at, session.ended_at),
            resources=[
                {
                    "resource_id": str(resource_id),
                    "title": title,
                    "resource_type": resource_type,
                    "location": location,
                }
                for resource_id, title, resource_type, location in resource_rows
            ],
            open_task_count=open_tasks,
        )

    task = task_service.latest_completed_task(db, user)
    if task is None:
        return None
    topic = db.get(Topic, task.topic_id)
    if topic is None:
        return None
    completed_at = ensure_utc(task.completed_at) or utc_now()
    open_tasks = _count(
        db,
        select(func.count(Task.task_id)).where(
            Task.user_id == user.user_id,
            Task.topic_id == topic.topic_id,
            Task.archived_at.is_(None),
            Task.status != TaskStatus.COMPLETED.value,
        ),
    )
    return LastLearnedTopicOut(
        topic=TopicRef(topic_id=topic.topic_id, name=topic.name),
        source_type="task",
        session_id=None,
        completed_at=completed_at,
        summary=task.title,
        notes=task.description,
        duration_minutes=0,
        resources=[],
        open_task_count=open_tasks,
    )


def previous_day(db: Session, user: User, day: date | None = None) -> PreviousDayOut:
    """Return the Previous-Day Snapshot in the learner's timezone.

    The snapshot covers one local calendar day, not a rolling 24-hour
    period.
    """

    target_day = day or (local_today(user.timezone) - timedelta(days=1))
    start, end = day_bounds(target_day, user.timezone)

    sessions_completed = _count(
        db,
        select(func.count(LearningSession.session_id)).where(
            LearningSession.user_id == user.user_id,
            LearningSession.status == SessionStatus.COMPLETED.value,
            LearningSession.ended_at.is_not(None),
            LearningSession.ended_at >= start,
            LearningSession.ended_at < end,
        ),
    )
    tasks_completed = _count(
        db,
        select(func.count(Task.task_id)).where(
            Task.user_id == user.user_id,
            Task.status == TaskStatus.COMPLETED.value,
            Task.completed_at.is_not(None),
            Task.completed_at >= start,
            Task.completed_at < end,
        ),
    )
    xp_earned = int(
        db.scalar(
            select(func.coalesce(func.sum(XpRecord.amount), 0)).where(
                XpRecord.user_id == user.user_id,
                XpRecord.created_at >= start,
                XpRecord.created_at < end,
            )
        )
        or 0
    )
    minutes = _session_minutes(db, user, start, end)

    history_start = day_bounds(target_day - timedelta(days=90), user.timezone)[0]
    activity_days = gamification_service.activity_days_between(db, user, history_start, end)
    streak_at_end = gamification_service.streak_ending_on(activity_days, target_day)

    return PreviousDayOut(
        day=target_day,
        timezone=user.timezone,
        sessions_completed=sessions_completed,
        tasks_completed=tasks_completed,
        minutes_learned=minutes,
        xp_earned=xp_earned,
        streak_at_end=streak_at_end,
    )


def summary(db: Session, user: User) -> DashboardSummaryOut:
    """Return compact counts for the Dashboard summary."""

    today = local_today(user.timezone)
    week_start = day_bounds(today - timedelta(days=6), user.timezone)[0]
    today_start, today_end = day_bounds(today, user.timezone)

    total_sessions = _count(
        db,
        select(func.count(LearningSession.session_id)).where(
            LearningSession.user_id == user.user_id,
            LearningSession.status == SessionStatus.COMPLETED.value,
        ),
    )
    sessions_this_week = _count(
        db,
        select(func.count(LearningSession.session_id)).where(
            LearningSession.user_id == user.user_id,
            LearningSession.status == SessionStatus.COMPLETED.value,
            LearningSession.ended_at >= week_start,
        ),
    )
    minutes_today = _session_minutes(db, user, today_start, today_end)
    xp_total_value = gamification_service.xp_total(db, user.user_id)
    streak = gamification_service.get_streak(db, user.user_id)

    return DashboardSummaryOut(
        topics=_count(
            db,
            select(func.count(Topic.topic_id)).where(
                Topic.user_id == user.user_id, Topic.status == "active"
            ),
        ),
        learning_paths=_count(
            db,
            select(func.count(LearningPath.learning_path_id)).where(
                LearningPath.user_id == user.user_id
            ),
        ),
        active_learning_paths=_count(
            db,
            select(func.count(LearningPath.learning_path_id)).where(
                LearningPath.user_id == user.user_id,
                LearningPath.status == "active",
            ),
        ),
        resources=_count(
            db,
            select(func.count(Resource.resource_id)).where(
                Resource.user_id == user.user_id,
                Resource.status == ResourceStatus.ACTIVE.value,
            ),
        ),
        sessions=total_sessions,
        sessions_this_week=sessions_this_week,
        tasks_open=task_service.count_tasks(db, user, completed=False),
        tasks_overdue=task_service.overdue_count(db, user),
        tasks_completed_this_week=_count(
            db,
            select(func.count(Task.task_id)).where(
                Task.user_id == user.user_id,
                Task.status == TaskStatus.COMPLETED.value,
                Task.completed_at >= week_start,
            ),
        ),
        projects=_count(
            db,
            select(func.count(Project.project_id)).where(Project.user_id == user.user_id),
        ),
        active_projects=_count(
            db,
            select(func.count(Project.project_id)).where(
                Project.user_id == user.user_id,
                Project.status == ProjectStatus.ACTIVE.value,
            ),
        ),
        xp_total=xp_total_value,
        streak_current=streak.current_length if streak else 0,
        streak_longest=streak.longest_length if streak else 0,
        daily_goal_minutes=user.daily_goal_minutes,
        minutes_today=minutes_today,
    )


def recent_activity(db: Session, user: User, limit: int = 8) -> list[ActivityOut]:
    """Return a merged, newest-first list of recent learning activity."""

    activities: list[ActivityOut] = []

    sessions = db.execute(
        select(
            LearningSession.session_id,
            LearningSession.topic_id,
            LearningSession.summary,
            LearningSession.notes,
            LearningSession.ended_at,
            LearningSession.started_at,
            Topic.name,
        )
        .join(Topic, Topic.topic_id == LearningSession.topic_id)
        .where(
            LearningSession.user_id == user.user_id,
            LearningSession.status == SessionStatus.COMPLETED.value,
        )
        .order_by(LearningSession.ended_at.desc())
        .limit(limit)
    ).all()
    for session_id, topic_id, session_summary, notes, ended_at, started_at, topic_name in sessions:
        occurred = ensure_utc(ended_at or started_at) or utc_now()
        activities.append(
            ActivityOut(
                activity_id=f"session:{session_id}",
                activity_type="session_completed",
                title="Learning Session completed",
                detail=session_summary or notes,
                topic_id=topic_id,
                topic_name=topic_name,
                occurred_at=occurred,
            )
        )

    tasks = db.execute(
        select(
            Task.task_id,
            Task.topic_id,
            Task.title,
            Task.description,
            Task.completed_at,
            Topic.name,
        )
        .join(Topic, Topic.topic_id == Task.topic_id)
        .where(
            Task.user_id == user.user_id,
            Task.status == TaskStatus.COMPLETED.value,
            Task.completed_at.is_not(None),
        )
        .order_by(Task.completed_at.desc())
        .limit(limit)
    ).all()
    for task_id, topic_id, title, description, completed_at, topic_name in tasks:
        activities.append(
            ActivityOut(
                activity_id=f"task:{task_id}",
                activity_type="task_completed",
                title=title,
                detail=description,
                topic_id=topic_id,
                topic_name=topic_name,
                occurred_at=ensure_utc(completed_at) or utc_now(),
            )
        )

    resources = db.execute(
        select(Resource.resource_id, Resource.title, Resource.created_at)
        .where(Resource.user_id == user.user_id)
        .order_by(Resource.created_at.desc())
        .limit(limit)
    ).all()
    for resource_id, title, created_at in resources:
        activities.append(
            ActivityOut(
                activity_id=f"resource:{resource_id}",
                activity_type="resource_added",
                title=title,
                detail="Resource added to the library.",
                topic_id=None,
                topic_name=None,
                occurred_at=ensure_utc(created_at) or utc_now(),
            )
        )

    topics = db.execute(
        select(Topic.topic_id, Topic.name, Topic.created_at)
        .where(Topic.user_id == user.user_id)
        .order_by(Topic.created_at.desc())
        .limit(limit)
    ).all()
    for topic_id, name, created_at in topics:
        activities.append(
            ActivityOut(
                activity_id=f"topic:{topic_id}",
                activity_type="topic_created",
                title=f"Topic created: {name}",
                detail=None,
                topic_id=topic_id,
                topic_name=name,
                occurred_at=ensure_utc(created_at) or utc_now(),
            )
        )

    activities.sort(key=lambda item: item.occurred_at, reverse=True)
    return activities[:limit]


def statistics(db: Session, user: User) -> DashboardStatisticsOut:
    """Return 14-day activity series and all-time learning statistics."""

    today = local_today(user.timezone)
    start_day = today - timedelta(days=13)
    start_utc, _ = day_bounds(start_day, user.timezone)
    _, end_utc = day_bounds(today, user.timezone)

    daily: dict[date, dict[str, int]] = {
        start_day + timedelta(days=index): {"sessions": 0, "tasks": 0, "minutes": 0, "xp": 0}
        for index in range(14)
    }

    session_rows = db.execute(
        select(LearningSession.started_at, LearningSession.ended_at).where(
            LearningSession.user_id == user.user_id,
            LearningSession.status == SessionStatus.COMPLETED.value,
            LearningSession.ended_at.is_not(None),
            LearningSession.ended_at >= start_utc,
            LearningSession.ended_at < end_utc,
        )
    ).all()
    for started_at, ended_at in session_rows:
        day = local_date(ended_at or started_at, user.timezone)
        if day in daily:
            daily[day]["sessions"] += 1
            daily[day]["minutes"] += duration_minutes(started_at, ended_at)

    task_rows = db.scalars(
        select(Task.completed_at).where(
            Task.user_id == user.user_id,
            Task.status == TaskStatus.COMPLETED.value,
            Task.completed_at.is_not(None),
            Task.completed_at >= start_utc,
            Task.completed_at < end_utc,
        )
    ).all()
    for completed_at in task_rows:
        day = local_date(completed_at, user.timezone)
        if day in daily:
            daily[day]["tasks"] += 1

    xp_rows = db.execute(
        select(XpRecord.amount, XpRecord.created_at).where(
            XpRecord.user_id == user.user_id,
            XpRecord.created_at >= start_utc,
            XpRecord.created_at < end_utc,
        )
    ).all()
    for amount, created_at in xp_rows:
        day = local_date(created_at, user.timezone)
        if day in daily:
            daily[day]["xp"] += amount

    series = [
        DailyActivityOut(
            day=day,
            sessions=values["sessions"],
            tasks=values["tasks"],
            minutes=values["minutes"],
            xp=values["xp"],
        )
        for day, values in sorted(daily.items())
    ]

    total_sessions = _count(
        db,
        select(func.count(LearningSession.session_id)).where(
            LearningSession.user_id == user.user_id,
            LearningSession.status == SessionStatus.COMPLETED.value,
        ),
    )
    total_tasks = _count(
        db,
        select(func.count(Task.task_id)).where(
            Task.user_id == user.user_id,
            Task.status == TaskStatus.COMPLETED.value,
        ),
    )
    all_sessions = db.execute(
        select(LearningSession.started_at, LearningSession.ended_at).where(
            LearningSession.user_id == user.user_id,
            LearningSession.status == SessionStatus.COMPLETED.value,
            LearningSession.ended_at.is_not(None),
        )
    ).all()
    total_minutes = sum(duration_minutes(started, ended) for started, ended in all_sessions)

    progress_rows = db.execute(
        select(Topic.topic_id, Topic.name, TopicProgress.percent, TopicProgress.completed_sessions)
        .join(TopicProgress, TopicProgress.topic_id == Topic.topic_id)
        .where(Topic.user_id == user.user_id, Topic.status == "active")
        .order_by(TopicProgress.percent.desc(), TopicProgress.completed_sessions.desc())
    ).all()
    average_progress = (
        round(sum(row[2] for row in progress_rows) / len(progress_rows)) if progress_rows else 0
    )
    top_topics = [
        TopTopicOut(
            topic_id=row[0],
            topic_name=row[1],
            percent=row[2],
            completed_sessions=row[3],
        )
        for row in progress_rows[:5]
    ]

    return DashboardStatisticsOut(
        activity_series=series,
        top_topics=top_topics,
        total_sessions=total_sessions,
        total_tasks_completed=total_tasks,
        total_minutes=total_minutes,
        total_xp=gamification_service.xp_total(db, user.user_id),
        average_topic_progress=average_progress,
    )


def dashboard(db: Session, user: User) -> DashboardOut:
    """Return the complete Dashboard response."""

    achievements = [
        item
        for item in gamification_service.achievement_list(db, user)
        if item.earned
    ]
    achievements.sort(
        key=lambda item: item.earned_at or datetime.min.replace(tzinfo=utc_now().tzinfo),
        reverse=True,
    )
    return DashboardOut(
        greeting=greeting_for(user),
        today=local_today(user.timezone),
        timezone=user.timezone,
        summary=summary(db, user),
        last_learned_topic=last_learned_topic(db, user),
        previous_day=previous_day(db, user),
        active_learning_paths=learning_path_service.active_paths(db, user, limit=3),
        pending_tasks=task_service.pending_tasks(db, user, limit=5),
        recent_activity=recent_activity(db, user, limit=6),
        streak=gamification_service.streak_out(gamification_service.get_streak(db, user.user_id)),
        recent_achievements=achievements[:3],
    )


def _continuation_note(context: LastLearnedTopicOut | None, pending_count: int) -> str:
    """Build a short factual resume note."""

    if context is None:
        return "Start a Learning Session to create your first continuity context."
    if context.summary:
        summary = " ".join(context.summary.split())
        if len(summary) > 180:
            summary = summary[:177].rstrip() + "..."
        base = f"Last time you recorded: {summary}"
    elif context.notes:
        notes = " ".join(context.notes.split())
        if len(notes) > 180:
            notes = notes[:177].rstrip() + "..."
        base = f"Your last note says: {notes}"
    else:
        base = "Your last Session has no summary. Add one to strengthen continuity."
    if pending_count:
        base += f" {pending_count} open Task(s) remain in this Topic."
    return base


def resume(
    db: Session,
    user: User,
    *,
    topic_id: uuid.UUID | None = None,
    session_id: uuid.UUID | None = None,
) -> ResumeOut:
    """Return authorized context for continuing learning.

    The function does not reactivate an old Session and does not write
    learner data.
    """

    selected_session: LearningSession | None = None
    target_topic: Topic | None = None

    if session_id is not None:
        selected_session = owned_session(db, user, session_id)
        target_topic = owned_topic(db, user, selected_session.topic_id)
    elif topic_id is not None:
        target_topic = owned_topic(db, user, topic_id)
    else:
        context = last_learned_topic(db, user)
        if context is None:
            raise AppError(
                404,
                "no_resume_context",
                "No completed learning activity exists yet.",
            )
        target_topic = owned_topic(db, user, context.topic.topic_id)

    topic_detail = topic_service.get_topic_detail(db, user, target_topic.topic_id)
    if selected_session is not None:
        last_session = session_service.get_session_detail(db, user, selected_session.session_id)
    else:
        latest = session_service.latest_completed_session(db, user, target_topic.topic_id)
        last_session = (
            session_service.get_session_detail(db, user, latest.session_id) if latest else None
        )

    resources, _, _, _ = resource_service.list_resources(
        db,
        user,
        page=1,
        page_size=8,
        topic_id=target_topic.topic_id,
        status=ResourceStatus.ACTIVE.value,
    )
    pending = [
        item
        for item in task_service.tasks_for_topic(
            db, user, target_topic.topic_id, include_completed=False
        )
        if item.archived_at is None
    ][:5]
    context = last_learned_topic(db, user)
    note = _continuation_note(context, len(pending))

    return ResumeOut(
        topic=topic_detail,
        last_session=last_session,
        resources=[item.model_dump(mode="json") for item in resources],
        pending_tasks=pending,
        continuation_note=note,
        advisory=True,
    )


def continuation(db: Session, user: User, limit: int = 3) -> ContinuationOut:
    """Return advisory next-step options without changing learner data."""

    items: list[ContinuationItemOut] = []
    seen: set[uuid.UUID] = set()

    context = last_learned_topic(db, user)
    if context is not None:
        seen.add(context.topic.topic_id)
        items.append(
            ContinuationItemOut(
                topic=context.topic,
                reason="This is your most recent learning context.",
                suggested_action="Start a new Session and continue from your last note.",
                priority="high",
            )
        )

    pending = task_service.pending_tasks(db, user, limit=8)
    for task in pending:
        if task.topic_id in seen:
            continue
        seen.add(task.topic_id)
        items.append(
            ContinuationItemOut(
                topic=TopicRef(topic_id=task.topic_id, name=task.topic_name),
                reason=f"An open Task is waiting: {task.title}",
                suggested_action="Complete the Task, then record a short Session summary.",
                priority="high" if task.due_at and ensure_utc(task.due_at) < utc_now() else "medium",
            )
        )
        if len(items) >= limit:
            break

    if len(items) < limit:
        for path in learning_path_service.active_paths(db, user, limit=3):
            detail = learning_path_service.get_learning_path(db, user, path.learning_path_id)
            for topic in detail.topics:
                if topic.topic_id in seen:
                    continue
                seen.add(topic.topic_id)
                items.append(
                    ContinuationItemOut(
                        topic=TopicRef(topic_id=topic.topic_id, name=topic.name),
                        reason=f"Part of {detail.name} with {topic.progress_percent}% progress.",
                        suggested_action="Add a focused Session to move this Topic forward.",
                        priority="medium",
                    )
                )
                break
            if len(items) >= limit:
                break

    if len(items) < limit and context is not None:
        last_day = local_date(context.completed_at, user.timezone)
        today = local_today(user.timezone)
        if last_day is not None and (today - last_day).days >= 7:
            items.append(
                ContinuationItemOut(
                    topic=context.topic,
                    reason=f"It has been {(today - last_day).days} days since your last Session here.",
                    suggested_action="Review your summary and run a short revision Session.",
                    priority="medium",
                )
            )

    return ContinuationOut(items=items[:limit], generated_at=utc_now(), advisory=True)


def learning_history(
    db: Session, user: User, *, page: int, page_size: int, topic_id: uuid.UUID | None = None
) -> tuple[list, int, int, int]:
    """Return Learning Session history for the continuity view."""

    return session_service.list_sessions(
        db,
        user,
        page=page,
        page_size=page_size,
        status=SessionStatus.COMPLETED.value,
        topic_id=topic_id,
    )


def history_detail(db: Session, user: User, session_id: uuid.UUID):
    """Return one historical Session and its Topic progress."""

    session = session_service.get_session_detail(db, user, session_id)
    progress = progress_service.get_topic_progress(db, user, session.topic.topic_id)
    return session, progress.percent


def recent_activity_response(db: Session, user: User, limit: int = 10) -> RecentActivityResponse:
    """Return the recent-activity response model."""

    return RecentActivityResponse(data=recent_activity(db, user, limit=limit))


def statistics_response(db: Session, user: User) -> StatisticsResponse:
    """Return the statistics response model."""

    return StatisticsResponse(statistics=statistics(db, user))


def resource_ids_for_topic(db: Session, user: User, topic_id: uuid.UUID) -> list[uuid.UUID]:
    """Return active Resource identifiers for one Topic."""

    return list(
        db.scalars(
            select(TopicResource.resource_id)
            .join(Resource, Resource.resource_id == TopicResource.resource_id)
            .where(
                TopicResource.topic_id == topic_id,
                Resource.user_id == user.user_id,
                Resource.status == ResourceStatus.ACTIVE.value,
            )
        ).all()
    )


def default_achievement_sort(item: AchievementOut) -> str:
    """Return a stable sort key for Achievement display."""

    return item.code

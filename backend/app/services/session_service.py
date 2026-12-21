"""Learning Session and continuity services."""

from __future__ import annotations

import uuid
from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.db.base import utc_now
from app.db.models import (
    LearningSession,
    Resource,
    SessionResource,
    SessionTask,
    Task,
    Topic,
    User,
)
from app.domain.constants import (
    SESSION_XP,
    SessionStatus,
    XpSource,
)
from app.schemas.session import (
    SessionComplete,
    SessionCreate,
    SessionDetail,
    SessionOut,
    SessionResourceRef,
    SessionTaskRef,
    SessionUpdate,
)
from app.schemas.topic import TopicRef
from app.services import gamification_service, progress_service
from app.services.ownership import owned_resource, owned_session, owned_task, owned_topic
from app.services.pagination import clean_page
from app.services.time_utils import day_bounds, duration_minutes, ensure_utc


def _topic_map(db: Session, topic_ids: list[uuid.UUID]) -> dict[uuid.UUID, Topic]:
    """Return Topics by identifier."""

    if not topic_ids:
        return {}
    rows = db.scalars(select(Topic).where(Topic.topic_id.in_(topic_ids))).all()
    return {row.topic_id: row for row in rows}


def _related_counts(
    db: Session, session_ids: list[uuid.UUID]
) -> tuple[dict[uuid.UUID, int], dict[uuid.UUID, int]]:
    """Return Resource and Task counts for many Sessions."""

    if not session_ids:
        return {}, {}
    resource_rows = db.execute(
        select(SessionResource.session_id, func.count(SessionResource.resource_id))
        .where(SessionResource.session_id.in_(session_ids))
        .group_by(SessionResource.session_id)
    ).all()
    task_rows = db.execute(
        select(SessionTask.session_id, func.count(SessionTask.task_id))
        .where(SessionTask.session_id.in_(session_ids))
        .group_by(SessionTask.session_id)
    ).all()
    return (
        {row[0]: row[1] for row in resource_rows},
        {row[0]: row[1] for row in task_rows},
    )


def _serialize_session(session: LearningSession, topic: Topic, resource_count: int, task_count: int) -> SessionOut:
    """Convert a Session to API form."""

    ended_at = ensure_utc(session.ended_at)
    started_at = ensure_utc(session.started_at) or utc_now()
    return SessionOut(
        session_id=session.session_id,
        topic=TopicRef(topic_id=topic.topic_id, name=topic.name),
        status=session.status,
        started_at=started_at,
        ended_at=ended_at,
        notes=session.notes,
        summary=session.summary,
        duration_minutes=duration_minutes(started_at, ended_at),
        resource_count=resource_count,
        task_count=task_count,
        created_at=session.created_at,
        updated_at=session.updated_at,
    )


def get_session_detail(db: Session, user: User, session_id: uuid.UUID) -> SessionDetail:
    """Return one Session with its Topic, Resources and Tasks."""

    session = owned_session(db, user, session_id)
    topic = db.get(Topic, session.topic_id)
    if topic is None:
        raise AppError(404, "topic_not_found", "The requested record does not exist.")

    resources = db.scalars(
        select(Resource)
        .join(SessionResource, SessionResource.resource_id == Resource.resource_id)
        .where(SessionResource.session_id == session_id)
        .order_by(Resource.title.asc())
    ).all()
    tasks = db.scalars(
        select(Task)
        .join(SessionTask, SessionTask.task_id == Task.task_id)
        .where(SessionTask.session_id == session_id)
        .order_by(Task.title.asc())
    ).all()
    base = _serialize_session(session, topic, len(resources), len(tasks))
    return SessionDetail(
        **base.model_dump(),
        resources=[
            SessionResourceRef(
                resource_id=item.resource_id,
                title=item.title,
                resource_type=item.resource_type,
                location=item.location,
            )
            for item in resources
        ],
        tasks=[
            SessionTaskRef(
                task_id=item.task_id,
                title=item.title,
                status=item.status,
            )
            for item in tasks
        ],
    )


def start_session(db: Session, user: User, payload: SessionCreate) -> SessionDetail:
    """Start one Learning Session for an owned Topic."""

    topic = owned_topic(db, user, payload.topic_id)
    active = db.scalar(
        select(LearningSession).where(
            LearningSession.user_id == user.user_id,
            LearningSession.topic_id == topic.topic_id,
            LearningSession.status == SessionStatus.ACTIVE.value,
        )
    )
    if active is not None:
        raise AppError(
            409,
            "session_already_active",
            "A Learning Session is already active for this Topic. Complete it first.",
        )

    started_at = ensure_utc(payload.started_at) or utc_now()
    now = utc_now()
    if started_at > now + timedelta(minutes=5):
        raise AppError(422, "future_start", "started_at cannot be more than five minutes in the future.")

    session = LearningSession(
        user_id=user.user_id,
        topic_id=topic.topic_id,
        started_at=started_at,
        notes=payload.notes,
        status=SessionStatus.ACTIVE.value,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return get_session_detail(db, user, session.session_id)


def list_sessions(
    db: Session,
    user: User,
    *,
    page: int,
    page_size: int,
    topic_id: uuid.UUID | None = None,
    status: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    query: str | None = None,
) -> tuple[list[SessionOut], int, int, int]:
    """Return one filtered page of Learning Sessions."""

    safe_page, safe_size, offset = clean_page(page, page_size)
    filters = [LearningSession.user_id == user.user_id]
    if topic_id is not None:
        owned_topic(db, user, topic_id)
        filters.append(LearningSession.topic_id == topic_id)
    if status is not None:
        filters.append(LearningSession.status == status)
    if date_from is not None:
        start, _ = day_bounds(date_from, user.timezone)
        filters.append(LearningSession.started_at >= start)
    if date_to is not None:
        _, end = day_bounds(date_to, user.timezone)
        filters.append(LearningSession.started_at < end)
    if query:
        pattern = f"%{query.strip().lower()}%"
        filters.append(
            func.lower(func.coalesce(LearningSession.summary, "")).like(pattern)
            | func.lower(func.coalesce(LearningSession.notes, "")).like(pattern)
        )

    total = db.scalar(select(func.count(LearningSession.session_id)).where(*filters)) or 0
    rows = db.scalars(
        select(LearningSession)
        .where(*filters)
        .order_by(LearningSession.started_at.desc(), LearningSession.session_id.desc())
        .offset(offset)
        .limit(safe_size)
    ).all()
    topics = _topic_map(db, list({row.topic_id for row in rows}))
    resource_counts, task_counts = _related_counts(db, [row.session_id for row in rows])
    items = [
        _serialize_session(
            row,
            topics[row.topic_id],
            resource_counts.get(row.session_id, 0),
            task_counts.get(row.session_id, 0),
        )
        for row in rows
        if row.topic_id in topics
    ]
    return items, safe_page, safe_size, total


def update_session(
    db: Session, user: User, session_id: uuid.UUID, payload: SessionUpdate
) -> SessionDetail:
    """Update notes or summary for one Session."""

    session = owned_session(db, user, session_id)
    changes = payload.model_dump(exclude_unset=True)
    if "notes" in changes:
        session.notes = changes["notes"]
    if "summary" in changes:
        session.summary = changes["summary"]
    db.commit()
    return get_session_detail(db, user, session_id)


def complete_session(
    db: Session, user: User, session_id: uuid.UUID, payload: SessionComplete
) -> SessionDetail:
    """Complete one Session and record its learning context.

    The operation updates Topic progress, XP, the streak and Achievements
    in one transaction.  A repeated completion returns the stored context.
    """

    session = owned_session(db, user, session_id)
    if session.status == SessionStatus.COMPLETED.value:
        return get_session_detail(db, user, session_id)

    completion_time = utc_now()
    started_at = ensure_utc(session.started_at) or completion_time
    ended_at = max(completion_time, started_at + timedelta(seconds=1))

    if payload.notes is not None:
        session.notes = payload.notes
    if payload.summary is not None:
        session.summary = payload.summary
    session.status = SessionStatus.COMPLETED.value
    session.ended_at = ended_at

    existing_resource_ids = set(
        db.scalars(
            select(SessionResource.resource_id).where(SessionResource.session_id == session_id)
        ).all()
    )
    for resource_id in dict.fromkeys(payload.resource_ids):
        owned_resource(db, user, resource_id)
        if resource_id not in existing_resource_ids:
            db.add(SessionResource(session_id=session_id, resource_id=resource_id))
            existing_resource_ids.add(resource_id)

    existing_task_ids = set(
        db.scalars(select(SessionTask.task_id).where(SessionTask.session_id == session_id)).all()
    )
    for task_id in dict.fromkeys(payload.task_ids):
        owned_task(db, user, task_id)
        if task_id not in existing_task_ids:
            db.add(SessionTask(session_id=session_id, task_id=task_id))
            existing_task_ids.add(task_id)

    db.flush()
    progress_service.recompute_topic_progress(
        db, user, session.topic_id, commit=False
    )
    gamification_service.award_xp(
        db,
        user.user_id,
        SESSION_XP,
        XpSource.SESSION_COMPLETED.value,
        str(session.session_id),
    )
    gamification_service.record_streak_activity(db, user, ended_at)
    gamification_service.check_achievements(db, user)
    db.commit()
    return get_session_detail(db, user, session_id)


def latest_completed_session(
    db: Session, user: User, topic_id: uuid.UUID | None = None
) -> LearningSession | None:
    """Return the latest completed Session, optionally for one Topic."""

    filters = [
        LearningSession.user_id == user.user_id,
        LearningSession.status == SessionStatus.COMPLETED.value,
    ]
    if topic_id is not None:
        filters.append(LearningSession.topic_id == topic_id)
    return db.scalar(
        select(LearningSession)
        .where(*filters)
        .order_by(LearningSession.ended_at.desc(), LearningSession.session_id.desc())
        .limit(1)
    )


def recent_completed_sessions(
    db: Session, user: User, *, limit: int = 5, topic_id: uuid.UUID | None = None
) -> list[LearningSession]:
    """Return recent completed Sessions for dashboard and AI context."""

    filters = [
        LearningSession.user_id == user.user_id,
        LearningSession.status == SessionStatus.COMPLETED.value,
    ]
    if topic_id is not None:
        filters.append(LearningSession.topic_id == topic_id)
    return list(
        db.scalars(
            select(LearningSession)
            .where(*filters)
            .order_by(LearningSession.ended_at.desc())
            .limit(limit)
        ).all()
    )


def sessions_for_topic(db: Session, user: User, topic_id: uuid.UUID, limit: int = 20) -> list[SessionOut]:
    """Return recent Sessions for one Topic."""

    items, _, _, _ = list_sessions(
        db,
        user,
        page=1,
        page_size=limit,
        topic_id=topic_id,
    )
    return items

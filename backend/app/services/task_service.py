"""Learning Task management and completion services."""

from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.db.base import utc_now
from app.db.models import Task, Topic, User
from app.domain.constants import TASK_XP, TaskPriority, TaskStatus, TopicStatus, XpSource
from app.schemas.task import TaskCreate, TaskOut, TaskUpdate
from app.services import gamification_service, progress_service
from app.services.ownership import owned_task, owned_topic
from app.services.pagination import clean_page
from app.services.time_utils import day_bounds, ensure_utc

_PRIORITY_ORDER = case(
    (Task.priority == TaskPriority.HIGH.value, 0),
    (Task.priority == TaskPriority.MEDIUM.value, 1),
    else_=2,
)


def _task_out(db: Session, task: Task, topic_names: dict[uuid.UUID, str] | None = None) -> TaskOut:
    """Convert a Task to API form."""

    name = None
    if topic_names is not None:
        name = topic_names.get(task.topic_id)
    if name is None:
        topic = db.get(Topic, task.topic_id)
        name = topic.name if topic else "Unknown Topic"
    return TaskOut(
        task_id=task.task_id,
        topic_id=task.topic_id,
        topic_name=name,
        title=task.title,
        description=task.description,
        status=task.status,
        priority=task.priority,
        due_at=ensure_utc(task.due_at),
        completed_at=ensure_utc(task.completed_at),
        archived_at=ensure_utc(task.archived_at),
        created_at=task.created_at,
        updated_at=task.updated_at,
    )


def _topic_names(db: Session, topic_ids: list[uuid.UUID]) -> dict[uuid.UUID, str]:
    """Return Topic names for many identifiers."""

    if not topic_ids:
        return {}
    rows = db.execute(select(Topic.topic_id, Topic.name).where(Topic.topic_id.in_(topic_ids))).all()
    return {row[0]: row[1] for row in rows}


def create_task(db: Session, user: User, payload: TaskCreate) -> TaskOut:
    """Create one Learning Task for an owned Topic."""

    topic = owned_topic(db, user, payload.topic_id)
    if topic.status == TopicStatus.ARCHIVED.value:
        raise AppError(409, "topic_archived", "A Task cannot be added to an archived Topic.")
    task = Task(
        user_id=user.user_id,
        topic_id=topic.topic_id,
        title=payload.title,
        description=payload.description,
        priority=str(payload.priority),
        due_at=ensure_utc(payload.due_at),
        status=TaskStatus.PENDING.value,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return _task_out(db, task, {topic.topic_id: topic.name})


def get_task(db: Session, user: User, task_id: uuid.UUID) -> TaskOut:
    """Return one Learning Task."""

    task = owned_task(db, user, task_id)
    return _task_out(db, task)


def list_tasks(
    db: Session,
    user: User,
    *,
    page: int,
    page_size: int,
    topic_id: uuid.UUID | None = None,
    status: str | None = None,
    priority: str | None = None,
    due_from: date | None = None,
    due_to: date | None = None,
    query: str | None = None,
    include_archived: bool = False,
    overdue_only: bool = False,
) -> tuple[list[TaskOut], int, int, int]:
    """Return one filtered page of Learning Tasks."""

    safe_page, safe_size, offset = clean_page(page, page_size)
    filters = [Task.user_id == user.user_id]
    if not include_archived:
        filters.append(Task.archived_at.is_(None))
    if topic_id is not None:
        owned_topic(db, user, topic_id)
        filters.append(Task.topic_id == topic_id)
    if status is not None:
        filters.append(Task.status == status)
    if priority is not None:
        filters.append(Task.priority == priority)
    if due_from is not None:
        start, _ = day_bounds(due_from, user.timezone)
        filters.append(Task.due_at.is_not(None), Task.due_at >= start)
    if due_to is not None:
        _, end = day_bounds(due_to, user.timezone)
        filters.append(Task.due_at.is_not(None), Task.due_at < end)
    if query:
        pattern = f"%{query.strip().lower()}%"
        filters.append(func.lower(Task.title).like(pattern))
    if overdue_only:
        filters.append(Task.due_at.is_not(None), Task.due_at < utc_now())
        filters.append(Task.status != TaskStatus.COMPLETED.value)

    total = db.scalar(select(func.count(Task.task_id)).where(*filters)) or 0
    rows = db.scalars(
        select(Task)
        .where(*filters)
        .order_by(
            case((Task.status == TaskStatus.COMPLETED.value, 1), else_=0),
            _PRIORITY_ORDER,
            Task.due_at.is_(None),
            Task.due_at.asc(),
            Task.created_at.desc(),
            Task.task_id.asc(),
        )
        .offset(offset)
        .limit(safe_size)
    ).all()
    names = _topic_names(db, list({row.topic_id for row in rows}))
    return (
        [_task_out(db, row, names) for row in rows],
        safe_page,
        safe_size,
        total,
    )


def update_task(
    db: Session, user: User, task_id: uuid.UUID, payload: TaskUpdate
) -> TaskOut:
    """Apply a partial update to one Learning Task."""

    task = owned_task(db, user, task_id)
    if task.archived_at is not None:
        raise AppError(409, "task_archived", "An archived Task cannot be changed.")
    changes = payload.model_dump(exclude_unset=True)
    if "status" in changes and changes["status"] is not None:
        new_status = str(changes["status"])
        if new_status == TaskStatus.COMPLETED.value:
            raise AppError(
                409,
                "use_complete_operation",
                "Use the completion endpoint to complete a Task.",
            )
        task.status = new_status
    if "title" in changes and changes["title"] is not None:
        task.title = changes["title"]
    if "description" in changes:
        task.description = changes["description"]
    if "priority" in changes and changes["priority"] is not None:
        task.priority = str(changes["priority"])
    if "due_at" in changes:
        task.due_at = ensure_utc(changes["due_at"])
    db.commit()
    db.refresh(task)
    return _task_out(db, task)


def complete_task(db: Session, user: User, task_id: uuid.UUID) -> TaskOut:
    """Complete one Learning Task and update related progress once.

    A repeated call returns the stored Task without a second XP award.
    """

    task = owned_task(db, user, task_id)
    if task.archived_at is not None:
        raise AppError(409, "task_archived", "An archived Task cannot be completed.")
    if task.status == TaskStatus.COMPLETED.value:
        return _task_out(db, task)

    completed_at = utc_now()
    task.status = TaskStatus.COMPLETED.value
    task.completed_at = completed_at
    db.flush()

    progress_service.recompute_topic_progress(db, user, task.topic_id, commit=False)
    gamification_service.award_xp(
        db,
        user.user_id,
        TASK_XP,
        XpSource.TASK_COMPLETED.value,
        str(task.task_id),
    )
    gamification_service.record_streak_activity(db, user, completed_at)
    gamification_service.check_achievements(db, user)
    db.commit()
    db.refresh(task)
    return _task_out(db, task)


def archive_task(db: Session, user: User, task_id: uuid.UUID) -> None:
    """Archive one Learning Task.  The operation is idempotent."""

    task = owned_task(db, user, task_id)
    if task.archived_at is None:
        task.archived_at = utc_now()
        db.commit()


def pending_tasks(db: Session, user: User, limit: int = 5) -> list[TaskOut]:
    """Return pending and in-progress Tasks ordered for action."""

    rows = db.scalars(
        select(Task)
        .where(
            Task.user_id == user.user_id,
            Task.archived_at.is_(None),
            Task.status != TaskStatus.COMPLETED.value,
        )
        .order_by(
            _PRIORITY_ORDER,
            Task.due_at.is_(None),
            Task.due_at.asc(),
            Task.created_at.asc(),
        )
        .limit(limit)
    ).all()
    names = _topic_names(db, list({row.topic_id for row in rows}))
    return [_task_out(db, row, names) for row in rows]


def tasks_for_topic(
    db: Session, user: User, topic_id: uuid.UUID, *, include_completed: bool = True
) -> list[TaskOut]:
    """Return Tasks for one Topic."""

    filters = [
        Task.user_id == user.user_id,
        Task.topic_id == topic_id,
        Task.archived_at.is_(None),
    ]
    if not include_completed:
        filters.append(Task.status != TaskStatus.COMPLETED.value)
    rows = db.scalars(
        select(Task)
        .where(*filters)
        .order_by(Task.created_at.desc())
    ).all()
    names = _topic_names(db, [topic_id])
    return [_task_out(db, row, names) for row in rows]


def overdue_count(db: Session, user: User) -> int:
    """Return the number of overdue incomplete Tasks."""

    return db.scalar(
        select(func.count(Task.task_id)).where(
            Task.user_id == user.user_id,
            Task.archived_at.is_(None),
            Task.status != TaskStatus.COMPLETED.value,
            Task.due_at.is_not(None),
            Task.due_at < utc_now(),
        )
    ) or 0


def count_tasks(db: Session, user: User, *, completed: bool | None = None) -> int:
    """Return a count of non-archived Tasks."""

    filters = [Task.user_id == user.user_id, Task.archived_at.is_(None)]
    if completed is True:
        filters.append(Task.status == TaskStatus.COMPLETED.value)
    elif completed is False:
        filters.append(or_(Task.status == TaskStatus.PENDING.value, Task.status == TaskStatus.IN_PROGRESS.value))
    return db.scalar(select(func.count(Task.task_id)).where(*filters)) or 0


def latest_completed_task(db: Session, user: User, topic_id: uuid.UUID | None = None) -> Task | None:
    """Return the latest completed Task, optionally for one Topic."""

    filters = [
        Task.user_id == user.user_id,
        Task.status == TaskStatus.COMPLETED.value,
        Task.completed_at.is_not(None),
    ]
    if topic_id is not None:
        filters.append(Task.topic_id == topic_id)
    return db.scalar(
        select(Task)
        .where(*filters)
        .order_by(Task.completed_at.desc(), Task.task_id.desc())
        .limit(1)
    )


def normalize_due(value: datetime | None) -> datetime | None:
    """Return a due datetime in UTC."""

    return ensure_utc(value)

"""Onboarding state and quick-setup services."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.base import utc_now
from app.db.models import LearningPath, LearningPathTopic, Streak, Topic, User
from app.domain.constants import ExperienceLevel
from app.schemas.onboarding import (
    OnboardingCompleteOut,
    OnboardingCompleteRequest,
    OnboardingOut,
    OnboardingUpdate,
)

SUGGESTIONS = {
    ExperienceLevel.BEGINNER.value: [
        "Programming Basics",
        "Web Foundations",
        "Data Basics",
    ],
    ExperienceLevel.INTERMEDIATE.value: [
        "Databases",
        "API Design",
        "System Design",
    ],
    ExperienceLevel.ADVANCED.value: [
        "Distributed Systems",
        "Performance Engineering",
        "Architecture Patterns",
    ],
}


def get_onboarding(db: Session, user: User) -> OnboardingOut:
    """Return the onboarding state for one learner."""

    suggested = SUGGESTIONS.get(user.experience_level, SUGGESTIONS[ExperienceLevel.BEGINNER.value])
    return OnboardingOut(
        step=user.onboarding_step,
        completed=user.onboarding_completed_at is not None,
        completed_at=user.onboarding_completed_at,
        experience_level=user.experience_level,
        timezone=user.timezone,
        daily_goal_minutes=user.daily_goal_minutes,
        suggested_topics=suggested,
    )


def update_onboarding(db: Session, user: User, payload: OnboardingUpdate) -> OnboardingOut:
    """Apply a partial onboarding update."""

    changes = payload.model_dump(exclude_unset=True)
    for field, value in changes.items():
        setattr(user, field, value)
    db.commit()
    db.refresh(user)
    return get_onboarding(db, user)


def complete_onboarding(
    db: Session, user: User, payload: OnboardingCompleteRequest
) -> OnboardingCompleteOut:
    """Complete onboarding and optionally create starter learning data.

    Repeated calls are safe.  A completed account does not create a second
    Learning Path or duplicate Topics.
    """

    if user.onboarding_completed_at is not None:
        return OnboardingCompleteOut(completed=True, learning_path_id=None, topic_ids=[])

    if payload.timezone is not None:
        user.timezone = payload.timezone
    if payload.daily_goal_minutes is not None:
        user.daily_goal_minutes = payload.daily_goal_minutes
    if payload.experience_level is not None:
        user.experience_level = str(payload.experience_level)

    path_id: uuid.UUID | None = None
    topic_ids: list[uuid.UUID] = []

    if not payload.skip:
        topics: list[Topic] = []
        seen: set[str] = set()
        for item in payload.starter_topics:
            key = item.name.casefold()
            if key in seen:
                continue
            seen.add(key)
            topic = Topic(
                user_id=user.user_id,
                name=item.name,
                description=item.description,
                parent_topic_id=None,
            )
            db.add(topic)
            topics.append(topic)

        if topics:
            db.flush()
            topic_ids = [topic.topic_id for topic in topics]

        path_name = (payload.learning_path_name or "").strip()
        if path_name:
            learning_path = LearningPath(user_id=user.user_id, name=path_name)
            db.add(learning_path)
            db.flush()
            for topic in topics:
                db.add(
                    LearningPathTopic(
                        learning_path_id=learning_path.learning_path_id,
                        topic_id=topic.topic_id,
                    )
                )
            path_id = learning_path.learning_path_id

    user.onboarding_step = 3
    user.onboarding_completed_at = utc_now()
    streak = db.scalar(select(Streak).where(Streak.user_id == user.user_id))
    if streak is None:
        db.add(Streak(user_id=user.user_id, current_length=0, longest_length=0))

    db.commit()
    return OnboardingCompleteOut(
        completed=True,
        learning_path_id=path_id,
        topic_ids=topic_ids,
    )


def skip_onboarding(db: Session, user: User) -> OnboardingOut:
    """Mark onboarding complete without creating starter data."""

    complete_onboarding(db, user, OnboardingCompleteRequest(skip=True))
    db.refresh(user)
    return get_onboarding(db, user)

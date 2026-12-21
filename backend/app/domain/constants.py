"""Controlled vocabulary and business constants for Atlas.

The database stores these values as short strings.  The application uses
the enum classes to prevent spelling drift.
"""

from __future__ import annotations

from enum import StrEnum


class TopicStatus(StrEnum):
    """Lifecycle states for a Topic."""

    ACTIVE = "active"
    ARCHIVED = "archived"


class LearningPathStatus(StrEnum):
    """Lifecycle states for a Learning Path."""

    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    ARCHIVED = "archived"


class ResourceStatus(StrEnum):
    """Lifecycle states for a Resource."""

    ACTIVE = "active"
    ARCHIVED = "archived"


class ResourceType(StrEnum):
    """Supported kinds of learning Resource."""

    ARTICLE = "article"
    VIDEO = "video"
    DOCUMENTATION = "documentation"
    BOOK = "book"
    PDF = "pdf"
    COURSE = "course"
    REPOSITORY = "repository"
    NOTE = "note"
    OTHER = "other"


class SessionStatus(StrEnum):
    """Lifecycle states for a Learning Session."""

    ACTIVE = "active"
    COMPLETED = "completed"


class TaskStatus(StrEnum):
    """Lifecycle states for a Learning Task."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class TaskPriority(StrEnum):
    """Priority levels for a Learning Task."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ProjectStatus(StrEnum):
    """Lifecycle states for a Project."""

    PLANNING = "planning"
    ACTIVE = "active"
    COMPLETED = "completed"
    ARCHIVED = "archived"


class ExperienceLevel(StrEnum):
    """Learner experience levels used during onboarding."""

    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class XpSource(StrEnum):
    """Stable sources of Experience Points."""

    SESSION_COMPLETED = "session_completed"
    TASK_COMPLETED = "task_completed"
    ACHIEVEMENT_EARNED = "achievement_earned"


class AchievementMetric(StrEnum):
    """Measurable conditions that can award an Achievement."""

    SESSIONS_COMPLETED = "sessions_completed"
    TASKS_COMPLETED = "tasks_completed"
    STREAK_DAYS = "streak_days"
    TOPICS_CREATED = "topics_created"
    PATHS_CREATED = "paths_created"


class ActivityType(StrEnum):
    """Kinds of activity shown in continuity views."""

    SESSION_COMPLETED = "session_completed"
    TASK_COMPLETED = "task_completed"
    TOPIC_CREATED = "topic_created"
    RESOURCE_ADDED = "resource_added"


SESSION_XP = 15
TASK_XP = 20
SESSION_TARGET_FOR_PROGRESS = 3
MAX_ONBOARDING_STEP = 3
AI_CONTEXT_RESOURCE_LIMIT = 8
AI_CONTEXT_SESSION_LIMIT = 5
AI_CONTEXT_TASK_LIMIT = 8

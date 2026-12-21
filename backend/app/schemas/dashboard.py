"""Dashboard and learning continuity schemas."""

from __future__ import annotations

import uuid
from datetime import date, datetime

from pydantic import BaseModel, Field, model_validator

from app.schemas.gamification import AchievementOut, StreakOut
from app.schemas.learning_path import LearningPathOut
from app.schemas.session import SessionDetail, SessionOut
from app.schemas.task import TaskOut
from app.schemas.topic import TopicOut, TopicRef


class LastLearnedTopicOut(BaseModel):
    """Return the latest meaningful learning context for a Topic."""

    topic: TopicRef
    source_type: str
    session_id: uuid.UUID | None
    completed_at: datetime
    summary: str | None
    notes: str | None
    duration_minutes: int
    resources: list[dict] = Field(default_factory=list)
    open_task_count: int


class PreviousDayOut(BaseModel):
    """Return the Previous-Day Snapshot for the learner's timezone."""

    day: date
    timezone: str
    sessions_completed: int
    tasks_completed: int
    minutes_learned: int
    xp_earned: int
    streak_at_end: int


class DashboardSummaryOut(BaseModel):
    """Return the compact counts shown on the Dashboard."""

    topics: int
    learning_paths: int
    active_learning_paths: int
    resources: int
    sessions: int
    sessions_this_week: int
    tasks_open: int
    tasks_overdue: int
    tasks_completed_this_week: int
    projects: int
    active_projects: int
    xp_total: int
    streak_current: int
    streak_longest: int
    daily_goal_minutes: int
    minutes_today: int


class ActivityOut(BaseModel):
    """Return one recent learning activity entry."""

    activity_id: str
    activity_type: str
    title: str
    detail: str | None
    topic_id: uuid.UUID | None
    topic_name: str | None
    occurred_at: datetime


class DailyActivityOut(BaseModel):
    """Return one day of learning activity."""

    day: date
    sessions: int
    tasks: int
    minutes: int
    xp: int


class TopTopicOut(BaseModel):
    """Return one Topic in the statistics ranking."""

    topic_id: uuid.UUID
    topic_name: str
    percent: int
    completed_sessions: int


class DashboardStatisticsOut(BaseModel):
    """Return statistics for charts and summaries."""

    activity_series: list[DailyActivityOut]
    top_topics: list[TopTopicOut]
    total_sessions: int
    total_tasks_completed: int
    total_minutes: int
    total_xp: int
    average_topic_progress: int


class DashboardOut(BaseModel):
    """Return all data that the Dashboard needs in one response."""

    greeting: str
    today: date
    timezone: str
    summary: DashboardSummaryOut
    last_learned_topic: LastLearnedTopicOut | None
    previous_day: PreviousDayOut
    active_learning_paths: list[LearningPathOut]
    pending_tasks: list[TaskOut]
    recent_activity: list[ActivityOut]
    streak: StreakOut
    recent_achievements: list[AchievementOut]


class ResumeRequest(BaseModel):
    """Accept a Topic or Session for context retrieval."""

    topic_id: uuid.UUID | None = None
    session_id: uuid.UUID | None = None


class ResumeOut(BaseModel):
    """Return authorized context to continue learning."""

    topic: TopicOut
    last_session: SessionDetail | None
    resources: list[dict] = Field(default_factory=list)
    pending_tasks: list[TaskOut] = Field(default_factory=list)
    continuation_note: str
    advisory: bool = True


class ContinuationItemOut(BaseModel):
    """Return one advisory continuation option."""

    topic: TopicRef
    reason: str
    suggested_action: str
    priority: str


class ContinuationOut(BaseModel):
    """Return advisory next-step options without changing data."""

    items: list[ContinuationItemOut]
    generated_at: datetime
    advisory: bool = True


class LearningHistoryOut(BaseModel):
    """Return one page of Learning Session history."""

    data: list[SessionOut]


class LearningHistoryDetailOut(BaseModel):
    """Return the full context of one historical Session."""

    session: SessionDetail
    topic_progress: int


class DashboardSummaryResponse(BaseModel):
    """Return the Dashboard summary."""

    summary: DashboardSummaryOut
    streak: StreakOut
    today: date
    timezone: str


class RecentActivityResponse(BaseModel):
    """Return recent learning activity."""

    data: list[ActivityOut]


class StatisticsResponse(BaseModel):
    """Return Dashboard statistics."""

    statistics: DashboardStatisticsOut


class PreviousDayResponse(BaseModel):
    """Return the Previous-Day Snapshot."""

    previous_day: PreviousDayOut


class LastLearnedTopicResponse(BaseModel):
    """Return the Last Learned Topic result."""

    last_learned_topic: LastLearnedTopicOut | None


class DailyGoalUpdate(BaseModel):
    """Accept a new daily learning goal."""

    minutes: int = Field(ge=5, le=480)


class ContinuationQuery(BaseModel):
    """Accept optional filters for continuation guidance."""

    limit: int = Field(default=3, ge=1, le=10)

    @model_validator(mode="after")
    def check_limit(self) -> "ContinuationQuery":
        """Return the validated query."""

        return self

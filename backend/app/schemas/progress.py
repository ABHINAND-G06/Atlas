"""Progress schemas for the Atlas API."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class TopicProgressOut(BaseModel):
    """Return persisted progress for one Topic."""

    topic_id: uuid.UUID
    topic_name: str
    percent: int = Field(ge=0, le=100)
    completed_tasks: int
    total_tasks: int
    completed_sessions: int
    last_activity_at: datetime | None
    updated_at: datetime | None


class PathTopicProgress(BaseModel):
    """Return one Topic's progress inside a Learning Path."""

    topic_id: uuid.UUID
    topic_name: str
    percent: int
    completed_tasks: int
    total_tasks: int
    completed_sessions: int


class LearningPathProgressOut(BaseModel):
    """Return derived progress for one Learning Path."""

    learning_path_id: uuid.UUID
    name: str
    status: str
    progress_percent: int | None
    topic_count: int
    topics: list[PathTopicProgress] = []


class ProgressOverviewOut(BaseModel):
    """Return all Topic progress records for the learner."""

    data: list[TopicProgressOut]
    average_percent: int

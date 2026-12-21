"""Learning Task schemas for the Atlas API."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.domain.constants import TaskPriority, TaskStatus
from app.schemas.common import OrmModel


class TaskCreate(BaseModel):
    """Accept the input for a new Learning Task."""

    topic_id: uuid.UUID
    title: str = Field(min_length=1, max_length=240)
    description: str | None = Field(default=None, max_length=8000)
    priority: TaskPriority = TaskPriority.MEDIUM
    due_at: datetime | None = None

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        """Trim the title and reject a blank value."""

        cleaned = value.strip()
        if not cleaned:
            raise ValueError("title must not be blank")
        return cleaned


class TaskUpdate(BaseModel):
    """Accept a partial update of a Learning Task."""

    title: str | None = Field(default=None, min_length=1, max_length=240)
    description: str | None = Field(default=None, max_length=8000)
    priority: TaskPriority | None = None
    status: TaskStatus | None = None
    due_at: datetime | None = None

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str | None) -> str | None:
        """Trim the title when supplied."""

        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("title must not be blank")
        return cleaned


class TaskOut(OrmModel):
    """Return one Learning Task with its Topic name."""

    task_id: uuid.UUID
    topic_id: uuid.UUID
    topic_name: str
    title: str
    description: str | None
    status: str
    priority: str
    due_at: datetime | None
    completed_at: datetime | None
    archived_at: datetime | None
    created_at: datetime
    updated_at: datetime


class TaskList(BaseModel):
    """Return a list of Learning Tasks."""

    data: list[TaskOut]

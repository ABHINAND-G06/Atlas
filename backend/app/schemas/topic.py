"""Topic schemas for the Atlas API."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.domain.constants import TopicStatus
from app.schemas.common import OrmModel


class TopicRef(OrmModel):
    """Identify a Topic with its display name."""

    topic_id: uuid.UUID
    name: str


class TopicCreate(BaseModel):
    """Accept the input for a new Topic."""

    name: str = Field(min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=4000)
    parent_topic_id: uuid.UUID | None = None

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        """Trim the Topic name and reject a blank value."""

        cleaned = value.strip()
        if not cleaned:
            raise ValueError("name must not be blank")
        return cleaned


class TopicUpdate(BaseModel):
    """Accept a partial update of a Topic."""

    name: str | None = Field(default=None, min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=4000)
    parent_topic_id: uuid.UUID | None = None
    status: TopicStatus | None = None
    move_to_root: bool = False

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str | None) -> str | None:
        """Trim the Topic name when supplied."""

        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("name must not be blank")
        return cleaned


class TopicOut(OrmModel):
    """Return one Topic with useful learning context."""

    topic_id: uuid.UUID
    parent_topic_id: uuid.UUID | None
    name: str
    description: str | None
    status: str
    progress_percent: int = 0
    child_count: int = 0
    resource_count: int = 0
    session_count: int = 0
    task_count: int = 0
    open_task_count: int = 0
    last_learned_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class TopicTreeOut(TopicOut):
    """Return a Topic and its child Topics."""

    children: list["TopicTreeOut"] = Field(default_factory=list)


TopicTreeOut.model_rebuild()


class TopicList(BaseModel):
    """Return a list of Topics."""

    data: list[TopicOut]

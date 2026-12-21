"""Learning Session schemas for the Atlas API."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.domain.constants import ResourceType, SessionStatus
from app.schemas.common import OrmModel
from app.schemas.topic import TopicRef


class SessionResourceRef(OrmModel):
    """Identify a Resource used during a Learning Session."""

    resource_id: uuid.UUID
    title: str
    resource_type: str
    location: str | None


class SessionTaskRef(OrmModel):
    """Identify a Learning Task linked to a Learning Session."""

    task_id: uuid.UUID
    title: str
    status: str


class SessionCreate(BaseModel):
    """Accept the input for a new Learning Session."""

    topic_id: uuid.UUID
    notes: str | None = Field(default=None, max_length=8000)
    started_at: datetime | None = None


class SessionUpdate(BaseModel):
    """Accept a partial update of Session notes or summary."""

    notes: str | None = Field(default=None, max_length=8000)
    summary: str | None = Field(default=None, max_length=8000)


class SessionComplete(BaseModel):
    """Accept the context to record when a Session completes."""

    notes: str | None = Field(default=None, max_length=8000)
    summary: str | None = Field(default=None, max_length=8000)
    resource_ids: list[uuid.UUID] = Field(default_factory=list, max_length=50)
    task_ids: list[uuid.UUID] = Field(default_factory=list, max_length=50)


class SessionOut(OrmModel):
    """Return one Learning Session with derived duration."""

    session_id: uuid.UUID
    topic: TopicRef
    status: str
    started_at: datetime
    ended_at: datetime | None
    notes: str | None
    summary: str | None
    duration_minutes: int = 0
    resource_count: int = 0
    task_count: int = 0
    created_at: datetime
    updated_at: datetime


class SessionDetail(SessionOut):
    """Return a Session with its full learning context."""

    resources: list[SessionResourceRef] = Field(default_factory=list)
    tasks: list[SessionTaskRef] = Field(default_factory=list)


class SessionList(BaseModel):
    """Return a list of Learning Sessions."""

    data: list[SessionOut]

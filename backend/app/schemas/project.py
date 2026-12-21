"""Project schemas for the Atlas API."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.domain.constants import ProjectStatus
from app.schemas.common import OrmModel
from app.schemas.topic import TopicRef


class ProjectCreate(BaseModel):
    """Accept the input for a new Project."""

    name: str = Field(min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=8000)
    status: ProjectStatus = ProjectStatus.PLANNING
    topic_ids: list[uuid.UUID] = Field(default_factory=list, max_length=100)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        """Trim the name and reject a blank value."""

        cleaned = value.strip()
        if not cleaned:
            raise ValueError("name must not be blank")
        return cleaned


class ProjectUpdate(BaseModel):
    """Accept a partial update of a Project."""

    name: str | None = Field(default=None, min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=8000)
    status: ProjectStatus | None = None
    topic_ids: list[uuid.UUID] | None = Field(default=None, max_length=100)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str | None) -> str | None:
        """Trim the name when supplied."""

        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("name must not be blank")
        return cleaned


class ProjectOut(OrmModel):
    """Return one Project with its Topic associations."""

    project_id: uuid.UUID
    name: str
    description: str | None
    status: str
    topics: list[TopicRef] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class ProjectList(BaseModel):
    """Return a list of Projects."""

    data: list[ProjectOut]

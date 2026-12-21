"""Learning Path schemas for the Atlas API."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.domain.constants import LearningPathStatus
from app.schemas.common import OrmModel
from app.schemas.topic import TopicOut, TopicRef


class LearningPathCreate(BaseModel):
    """Accept the input for a new Learning Path."""

    name: str = Field(min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=4000)
    topic_ids: list[uuid.UUID] = Field(default_factory=list, max_length=200)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        """Trim the name and reject a blank value."""

        cleaned = value.strip()
        if not cleaned:
            raise ValueError("name must not be blank")
        return cleaned


class LearningPathUpdate(BaseModel):
    """Accept a partial update of a Learning Path."""

    name: str | None = Field(default=None, min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=4000)
    status: LearningPathStatus | None = None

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


class LearningPathOut(OrmModel):
    """Return one Learning Path and its derived progress."""

    learning_path_id: uuid.UUID
    name: str
    description: str | None
    status: str
    topic_count: int = 0
    progress_percent: int | None = None
    created_at: datetime
    updated_at: datetime


class LearningPathDetail(LearningPathOut):
    """Return a Learning Path and its associated Topics."""

    topics: list[TopicOut] = Field(default_factory=list)


class PathTopicRef(TopicRef):
    """Identify a Topic inside a Learning Path."""

    progress_percent: int = 0


class TopicAssociationRequest(BaseModel):
    """Accept one Topic identifier for an association change."""

    topic_id: uuid.UUID


class TopicAssociationReplace(BaseModel):
    """Accept a full replacement list of Topic identifiers."""

    topic_ids: list[uuid.UUID] = Field(default_factory=list, max_length=200)


class LearningPathList(BaseModel):
    """Return a list of Learning Paths."""

    data: list[LearningPathOut]

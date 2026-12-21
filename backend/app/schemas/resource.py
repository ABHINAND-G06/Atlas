"""Resource schemas for the Atlas API."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.domain.constants import ResourceStatus, ResourceType
from app.schemas.common import OrmModel
from app.schemas.topic import TopicRef


class ResourceCreate(BaseModel):
    """Accept the input for a new Resource."""

    title: str = Field(min_length=1, max_length=240)
    description: str | None = Field(default=None, max_length=8000)
    resource_type: ResourceType = ResourceType.OTHER
    location: str | None = Field(default=None, max_length=2048)
    topic_ids: list[uuid.UUID] = Field(min_length=1, max_length=50)

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        """Trim the title and reject a blank value."""

        cleaned = value.strip()
        if not cleaned:
            raise ValueError("title must not be blank")
        return cleaned

    @field_validator("location")
    @classmethod
    def clean_location(cls, value: str | None) -> str | None:
        """Trim the location and treat an empty value as missing."""

        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class ResourceUpdate(BaseModel):
    """Accept a partial update of a Resource."""

    title: str | None = Field(default=None, min_length=1, max_length=240)
    description: str | None = Field(default=None, max_length=8000)
    resource_type: ResourceType | None = None
    location: str | None = Field(default=None, max_length=2048)
    status: ResourceStatus | None = None
    topic_ids: list[uuid.UUID] | None = Field(default=None, min_length=1, max_length=50)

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

    @field_validator("location")
    @classmethod
    def clean_location(cls, value: str | None) -> str | None:
        """Trim the location and treat an empty value as missing."""

        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class ResourceOut(OrmModel):
    """Return one Resource with its Topic associations."""

    resource_id: uuid.UUID
    title: str
    description: str | None
    resource_type: str
    location: str | None
    status: str
    archived_at: datetime | None
    topic_ids: list[uuid.UUID] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class ResourceDetail(ResourceOut):
    """Return a Resource and full Topic references."""

    topics: list[TopicRef] = Field(default_factory=list)


class ResourceAssociationReplace(BaseModel):
    """Accept a full replacement list of Topic identifiers."""

    topic_ids: list[uuid.UUID] = Field(min_length=1, max_length=50)


class ResourceList(BaseModel):
    """Return a list of Resources."""

    data: list[ResourceOut]

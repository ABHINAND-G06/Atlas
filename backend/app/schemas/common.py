"""Shared schema types for the Atlas API."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class OrmModel(BaseModel):
    """Base model that can read values from ORM objects."""

    model_config = ConfigDict(from_attributes=True)


class PaginationMeta(BaseModel):
    """Describe one page of a paginated collection."""

    page: int = Field(ge=1)
    page_size: int = Field(ge=1, le=100)
    total_items: int = Field(ge=0)
    total_pages: int = Field(ge=0)


class Paginated(BaseModel, Generic[T]):
    """Return a page of records and its pagination metadata."""

    data: list[T]
    pagination: PaginationMeta


class IdRef(BaseModel):
    """Identify one record by its identifier."""

    id: uuid.UUID


class Timestamped(OrmModel):
    """Add common timestamps to a response model."""

    created_at: datetime
    updated_at: datetime

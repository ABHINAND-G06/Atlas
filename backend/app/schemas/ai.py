"""AI Mentor request and response schemas."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class AiRequestBase(BaseModel):
    """Hold optional learning context for an AI request."""

    topic_id: uuid.UUID | None = None
    question: str | None = Field(default=None, max_length=2000)

    @field_validator("question")
    @classmethod
    def clean_question(cls, value: str | None) -> str | None:
        """Trim the question and treat an empty value as missing."""

        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class GreetingRequest(AiRequestBase):
    """Accept optional context for a contextual greeting."""


class RecapRequest(AiRequestBase):
    """Accept optional context for a learning recap."""

    session_limit: int = Field(default=5, ge=1, le=10)


class ExplanationRequest(AiRequestBase):
    """Require a question for an on-demand explanation."""

    question: str = Field(min_length=3, max_length=2000)


class NextStepsRequest(AiRequestBase):
    """Accept optional focus for next-step recommendations."""


class ResourceRecommendationRequest(AiRequestBase):
    """Accept optional goal for Resource recommendations."""


class RevisionRequest(AiRequestBase):
    """Accept optional context for revision suggestions."""


class RelationshipsRequest(AiRequestBase):
    """Accept optional Topic identifiers for relationship suggestions."""

    topic_ids: list[uuid.UUID] = Field(default_factory=list, max_length=10)


class OrganizationSuggestionsRequest(AiRequestBase):
    """Accept optional context for organization suggestions."""


class AiResponseOut(BaseModel):
    """Return advisory AI Mentor guidance."""

    kind: str
    text: str
    source: str
    degraded: bool = False
    advisory: bool = True
    context_summary: list[str] = Field(default_factory=list)
    generated_at: datetime

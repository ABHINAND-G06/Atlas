"""Onboarding schemas for Atlas."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.domain.constants import ExperienceLevel, MAX_ONBOARDING_STEP
from app.schemas.auth import validate_timezone_name


class OnboardingOut(BaseModel):
    """Describe the onboarding state of the learner."""

    step: int
    completed: bool
    completed_at: datetime | None
    experience_level: str
    timezone: str
    daily_goal_minutes: int
    suggested_topics: list[str]


class OnboardingUpdate(BaseModel):
    """Accept a partial onboarding update."""

    step: int | None = Field(default=None, ge=0, le=MAX_ONBOARDING_STEP)
    experience_level: ExperienceLevel | None = None
    timezone: str | None = Field(default=None, max_length=64)
    daily_goal_minutes: int | None = Field(default=None, ge=5, le=480)

    @field_validator("timezone")
    @classmethod
    def check_timezone(cls, value: str | None) -> str | None:
        """Check the timezone name when supplied."""

        return None if value is None else validate_timezone_name(value)


class StarterTopic(BaseModel):
    """Define one starter Topic for quick setup."""

    name: str = Field(min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=2000)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        """Trim the Topic name and reject a blank value."""

        cleaned = value.strip()
        if not cleaned:
            raise ValueError("name must not be blank")
        return cleaned


class OnboardingCompleteRequest(BaseModel):
    """Accept the final choices of the onboarding flow."""

    learning_path_name: str | None = Field(default=None, max_length=160)
    starter_topics: list[StarterTopic] = Field(default_factory=list, max_length=12)
    timezone: str | None = Field(default=None, max_length=64)
    daily_goal_minutes: int | None = Field(default=None, ge=5, le=480)
    experience_level: ExperienceLevel | None = None
    skip: bool = False

    @field_validator("timezone")
    @classmethod
    def check_timezone(cls, value: str | None) -> str | None:
        """Check the timezone name when supplied."""

        return None if value is None else validate_timezone_name(value)

    @field_validator("learning_path_name")
    @classmethod
    def clean_path_name(cls, value: str | None) -> str | None:
        """Trim the Learning Path name when supplied."""

        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class OnboardingCompleteOut(BaseModel):
    """Return the created onboarding records."""

    completed: bool
    learning_path_id: uuid.UUID | None
    topic_ids: list[uuid.UUID]

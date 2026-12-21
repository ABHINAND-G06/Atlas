"""Authentication and learner profile schemas."""

from __future__ import annotations

import uuid
from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.domain.constants import ExperienceLevel
from app.schemas.common import OrmModel


def validate_timezone_name(value: str) -> str:
    """Return a valid IANA timezone name or raise a clear error."""

    candidate = value.strip()
    try:
        ZoneInfo(candidate)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValueError("timezone must be a valid IANA name such as Europe/London") from exc
    return candidate


class RegisterRequest(BaseModel):
    """Accept the input for a new learner account."""

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(min_length=1, max_length=120)
    timezone: str = Field(default="UTC", max_length=64)

    @field_validator("display_name")
    @classmethod
    def clean_display_name(cls, value: str) -> str:
        """Trim the display name and reject a blank value."""

        cleaned = value.strip()
        if not cleaned:
            raise ValueError("display_name must not be blank")
        return cleaned

    @field_validator("timezone")
    @classmethod
    def check_timezone(cls, value: str) -> str:
        """Check the timezone name."""

        return validate_timezone_name(value)

    @field_validator("password")
    @classmethod
    def check_password_strength(cls, value: str) -> str:
        """Require a letter and a number for a basic password policy."""

        if not any(char.isalpha() for char in value):
            raise ValueError("password must contain a letter")
        if not any(char.isdigit() for char in value):
            raise ValueError("password must contain a number")
        return value


class LoginRequest(BaseModel):
    """Accept the input for a login request."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserOut(OrmModel):
    """Return the authenticated learner profile."""

    user_id: uuid.UUID
    email: str
    display_name: str
    timezone: str
    experience_level: str
    daily_goal_minutes: int
    onboarding_step: int
    onboarding_completed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class ProfileUpdateRequest(BaseModel):
    """Accept a partial update of the learner profile."""

    display_name: str | None = Field(default=None, min_length=1, max_length=120)
    timezone: str | None = Field(default=None, max_length=64)
    experience_level: ExperienceLevel | None = None
    daily_goal_minutes: int | None = Field(default=None, ge=5, le=480)

    @field_validator("display_name")
    @classmethod
    def clean_display_name(cls, value: str | None) -> str | None:
        """Trim the display name when supplied."""

        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("display_name must not be blank")
        return cleaned

    @field_validator("timezone")
    @classmethod
    def check_timezone(cls, value: str | None) -> str | None:
        """Check the timezone name when supplied."""

        return None if value is None else validate_timezone_name(value)


class PasswordResetRequest(BaseModel):
    """Accept the email address for a password reset request."""

    email: EmailStr


class PasswordResetConfirm(BaseModel):
    """Accept a reset token and the new password."""

    token: str = Field(min_length=20, max_length=256)
    new_password: str = Field(min_length=10, max_length=128)

    @field_validator("new_password")
    @classmethod
    def check_password_strength(cls, value: str) -> str:
        """Require a letter and a number for a basic password policy."""

        if not any(char.isalpha() for char in value):
            raise ValueError("new_password must contain a letter")
        if not any(char.isdigit() for char in value):
            raise ValueError("new_password must contain a number")
        return value


class PasswordResetRequestOut(BaseModel):
    """Return a neutral password reset acknowledgement."""

    message: str
    debug_reset_token: str | None = None


class CsrfOut(BaseModel):
    """Return the double-submit CSRF token."""

    csrf_token: str


class MessageOut(BaseModel):
    """Return a short status message."""

    message: str

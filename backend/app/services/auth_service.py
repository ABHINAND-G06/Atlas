"""Authentication, profile and password recovery services."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError
from app.core.security import (
    generate_session_token,
    hash_password,
    token_digest,
    verify_password,
)
from app.db.base import utc_now
from app.db.models import AuthSession, PasswordResetToken, Streak, User
from app.schemas.auth import ProfileUpdateRequest, RegisterRequest, UserOut

_DUMMY_HASH = hash_password("atlas-dummy-password-1")


def normalize_email(email: str) -> str:
    """Return a canonical email address for lookup and storage."""

    return email.strip().lower()


def email_exists(db: Session, email: str) -> bool:
    """Return True when the normalized email is already registered."""

    normalized = normalize_email(email)
    return db.scalar(select(User.user_id).where(func.lower(User.email) == normalized)) is not None


def register_user(db: Session, payload: RegisterRequest) -> User:
    """Create one learner account and its initial streak record.

    The function raises 409 for a duplicate email.  It stores only a
    password hash, never the original password.
    """

    email = normalize_email(str(payload.email))
    if email_exists(db, email):
        raise AppError(409, "email_in_use", "An account with this email already exists.")

    user = User(
        email=email,
        password_hash=hash_password(payload.password),
        display_name=payload.display_name.strip(),
        timezone=payload.timezone,
    )
    db.add(user)
    db.flush()
    db.add(Streak(user_id=user.user_id, current_length=0, longest_length=0))
    db.commit()
    db.refresh(user)
    return user


def authenticate(db: Session, email: str, password: str) -> User:
    """Return the learner for valid credentials or raise 401."""

    normalized = normalize_email(email)
    user = db.scalar(select(User).where(func.lower(User.email) == normalized))
    if user is None:
        verify_password(password, _DUMMY_HASH)
        raise AppError(401, "invalid_credentials", "The email or password is incorrect.")
    if not verify_password(password, user.password_hash):
        raise AppError(401, "invalid_credentials", "The email or password is incorrect.")
    return user


def create_auth_session(db: Session, user: User, user_agent: str | None) -> tuple[str, AuthSession]:
    """Create one server-side session and return its raw token.

    Only the token digest is stored in the database.
    """

    settings = get_settings()
    raw_token = generate_session_token()
    now = utc_now()
    record = AuthSession(
        user_id=user.user_id,
        token_hash=token_digest(raw_token),
        created_at=now,
        expires_at=now + timedelta(days=settings.session_ttl_days),
        last_seen_at=now,
        user_agent=(user_agent or "")[:255] or None,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return raw_token, record


def resolve_session(db: Session, raw_token: str) -> tuple[User, AuthSession] | None:
    """Return the user and session for a valid raw token."""

    if not raw_token:
        return None
    digest = token_digest(raw_token)
    row = db.execute(
        select(User, AuthSession)
        .join(AuthSession, AuthSession.user_id == User.user_id)
        .where(AuthSession.token_hash == digest)
    ).first()
    if row is None:
        return None
    user, auth_session = row
    now = utc_now()
    expires_at = auth_session.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if auth_session.revoked_at is not None or expires_at <= now:
        return None
    last_seen = auth_session.last_seen_at
    if last_seen.tzinfo is None:
        last_seen = last_seen.replace(tzinfo=timezone.utc)
    if now - last_seen > timedelta(minutes=5):
        auth_session.last_seen_at = now
        db.commit()
    return user, auth_session


def revoke_session(db: Session, auth_session: AuthSession) -> None:
    """Revoke one authentication session.  The operation is idempotent."""

    if auth_session.revoked_at is None:
        auth_session.revoked_at = utc_now()
        db.commit()


def revoke_all_sessions(db: Session, user_id: uuid.UUID) -> None:
    """Revoke every authentication session for one learner."""

    db.execute(
        update(AuthSession)
        .where(AuthSession.user_id == user_id, AuthSession.revoked_at.is_(None))
        .values(revoked_at=utc_now())
    )
    db.commit()


def update_profile(db: Session, user: User, payload: ProfileUpdateRequest) -> User:
    """Apply a partial profile update and return the saved learner."""

    changes = payload.model_dump(exclude_unset=True)
    for field, value in changes.items():
        setattr(user, field, value)
    db.commit()
    db.refresh(user)
    return user


def user_out(user: User) -> UserOut:
    """Convert a User model to its API representation."""

    return UserOut.model_validate(user)


def request_password_reset(
    db: Session, email: str, requested_by_ip: str | None
) -> tuple[bool, str | None]:
    """Create a password reset token without revealing account existence.

    The function returns a flag and the raw token.  The API returns the raw
    token only in development mode for manual testing.
    """

    normalized = normalize_email(email)
    user = db.scalar(select(User).where(func.lower(User.email) == normalized))
    if user is None:
        return False, None

    settings = get_settings()
    raw_token = generate_session_token() + generate_session_token()
    now = datetime.now(timezone.utc)
    record = PasswordResetToken(
        user_id=user.user_id,
        token_hash=token_digest(raw_token),
        created_at=now,
        expires_at=now + timedelta(minutes=settings.password_reset_ttl_minutes),
        requested_by_ip=(requested_by_ip or "")[:64] or None,
    )
    db.add(record)
    db.commit()
    return True, raw_token


def reset_password(db: Session, raw_token: str, new_password: str) -> None:
    """Set a new password for a valid single-use reset token."""

    digest = token_digest(raw_token)
    record = db.scalar(select(PasswordResetToken).where(PasswordResetToken.token_hash == digest))
    now = utc_now()
    if record is None:
        raise AppError(422, "invalid_reset_token", "The reset token is not valid.")
    expires_at = record.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if record.used_at is not None or expires_at <= now:
        raise AppError(422, "invalid_reset_token", "The reset token is not valid.")

    user = db.get(User, record.user_id)
    if user is None:
        raise AppError(422, "invalid_reset_token", "The reset token is not valid.")

    user.password_hash = hash_password(new_password)
    record.used_at = now
    db.flush()
    revoke_all_sessions(db, user.user_id)
    db.commit()

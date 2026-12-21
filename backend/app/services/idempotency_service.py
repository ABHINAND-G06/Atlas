"""Idempotency support for retry-sensitive operations."""

from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.db.base import utc_now
from app.db.models import IdempotencyKey, User

RETENTION_HOURS = 24
MAX_KEY_LENGTH = 200
MIN_KEY_LENGTH = 8


@dataclass
class IdempotencyContext:
    """Hold the state of one idempotent operation."""

    record: IdempotencyKey | None
    replay_status: int | None = None
    replay_body: dict[str, Any] | None = None

    @property
    def is_replay(self) -> bool:
        """Return True when the stored result must be returned."""

        return self.replay_body is not None


def request_hash(payload: dict[str, Any]) -> str:
    """Return a stable SHA-256 hash for one logical request body."""

    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def begin(
    db: Session,
    user: User,
    operation: str,
    key: str | None,
    payload: dict[str, Any],
) -> IdempotencyContext:
    """Start or replay one idempotent operation.

    An empty key disables idempotency for the call.  A repeated key with a
    different body returns 409.
    """

    if not key:
        return IdempotencyContext(record=None)

    cleaned = key.strip()
    if len(cleaned) < MIN_KEY_LENGTH or len(cleaned) > MAX_KEY_LENGTH:
        raise AppError(
            422,
            "invalid_idempotency_key",
            f"X-Idempotency-Key must contain {MIN_KEY_LENGTH} to {MAX_KEY_LENGTH} characters.",
        )

    now = utc_now()
    db.execute(
        delete(IdempotencyKey).where(
            IdempotencyKey.user_id == user.user_id,
            IdempotencyKey.expires_at < now,
        )
    )

    digest = request_hash(payload)
    existing = db.scalar(
        select(IdempotencyKey).where(
            IdempotencyKey.user_id == user.user_id,
            IdempotencyKey.operation == operation,
            IdempotencyKey.key == cleaned,
        )
    )
    if existing is not None:
        if existing.request_hash != digest:
            raise AppError(
                409,
                "idempotency_conflict",
                "This idempotency key was used with a different request.",
            )
        if existing.status == "in_progress":
            raise AppError(
                409,
                "idempotency_in_progress",
                "A request with this key is still in progress.",
            )
        body = json.loads(existing.response_body) if existing.response_body else {}
        return IdempotencyContext(
            record=existing,
            replay_status=existing.response_status or 200,
            replay_body=body,
        )

    record = IdempotencyKey(
        user_id=user.user_id,
        operation=operation,
        key=cleaned,
        request_hash=digest,
        status="in_progress",
        expires_at=now + timedelta(hours=RETENTION_HOURS),
    )
    db.add(record)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = db.scalar(
            select(IdempotencyKey).where(
                IdempotencyKey.user_id == user.user_id,
                IdempotencyKey.operation == operation,
                IdempotencyKey.key == cleaned,
            )
        )
        if existing is None:
            raise
        if existing.request_hash != digest:
            raise AppError(
                409,
                "idempotency_conflict",
                "This idempotency key was used with a different request.",
            ) from None
        if existing.status == "in_progress":
            raise AppError(
                409,
                "idempotency_in_progress",
                "A request with this key is still in progress.",
            ) from None
        body = json.loads(existing.response_body) if existing.response_body else {}
        return IdempotencyContext(
            record=existing,
            replay_status=existing.response_status or 200,
            replay_body=body,
        )
    db.refresh(record)
    return IdempotencyContext(record=record)


def finish(
    db: Session, context: IdempotencyContext, status_code: int, body: dict[str, Any]
) -> None:
    """Store the completed result for one idempotent operation."""

    record = context.record
    if record is None:
        return
    record.status = "completed"
    record.response_status = status_code
    record.response_body = json.dumps(body, default=str)
    db.commit()


def abort(db: Session, context: IdempotencyContext) -> None:
    """Remove the marker after a known failure so a retry can proceed."""

    record = context.record
    if record is None:
        return
    db.execute(delete(IdempotencyKey).where(IdempotencyKey.idempotency_id == record.idempotency_id))
    db.commit()


def build_key(operation: str, user_id: uuid.UUID) -> str:
    """Return a deterministic key.  Tests and internal callers use it."""

    return f"{operation}:{user_id}"

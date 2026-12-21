"""Timezone and duration helpers for learning continuity."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.core.errors import AppError


def ensure_utc(value: datetime | None) -> datetime | None:
    """Return a timezone-aware UTC datetime or None.

    Naive database values are interpreted as UTC.
    """

    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def get_zone(name: str | None) -> ZoneInfo:
    """Return a ZoneInfo for the name, with UTC as the safe fallback."""

    try:
        return ZoneInfo(name or "UTC")
    except (ZoneInfoNotFoundError, ValueError):
        return ZoneInfo("UTC")


def local_now(name: str | None) -> datetime:
    """Return the current time in the learner's timezone."""

    return datetime.now(timezone.utc).astimezone(get_zone(name))


def local_today(name: str | None) -> date:
    """Return the current calendar date in the learner's timezone."""

    return local_now(name).date()


def day_bounds(day: date, timezone_name: str | None) -> tuple[datetime, datetime]:
    """Return the UTC start and end for one local calendar day."""

    zone = get_zone(timezone_name)
    start_local = datetime.combine(day, time.min, tzinfo=zone)
    end_local = start_local + timedelta(days=1)
    return start_local.astimezone(timezone.utc), end_local.astimezone(timezone.utc)


def local_date(value: datetime | None, timezone_name: str | None) -> date | None:
    """Convert a datetime to the learner's local calendar date."""

    utc_value = ensure_utc(value)
    if utc_value is None:
        return None
    return utc_value.astimezone(get_zone(timezone_name)).date()


def duration_minutes(started_at: datetime, ended_at: datetime | None) -> int:
    """Return a non-negative whole-minute duration."""

    start = ensure_utc(started_at)
    end = ensure_utc(ended_at)
    if start is None or end is None:
        return 0
    seconds = (end - start).total_seconds()
    return max(0, int(round(seconds / 60)))


def parse_day(value: str, field_name: str = "day") -> date:
    """Parse an ISO date string and raise a clear 422 error on failure."""

    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise AppError(
            422,
            "invalid_date",
            f"{field_name} must use YYYY-MM-DD format.",
        ) from exc


def min_datetime(*values: datetime | None) -> datetime | None:
    """Return the earliest non-null datetime."""

    cleaned = [ensure_utc(value) for value in values if value is not None]
    return min(cleaned) if cleaned else None


def max_datetime(*values: datetime | None) -> datetime | None:
    """Return the latest non-null datetime."""

    cleaned = [ensure_utc(value) for value in values if value is not None]
    return max(cleaned) if cleaned else None

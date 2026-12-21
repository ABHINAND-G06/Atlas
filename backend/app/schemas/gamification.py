"""Gamification schemas for the Atlas API."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel


class XpRecordOut(BaseModel):
    """Return one Experience Point record."""

    xp_record_id: uuid.UUID
    amount: int
    source: str
    source_id: str
    created_at: datetime


class AchievementOut(BaseModel):
    """Return one Achievement definition and its earned state."""

    achievement_id: uuid.UUID
    code: str
    name: str
    description: str
    metric: str
    threshold: int
    xp_reward: int
    earned: bool
    earned_at: datetime | None


class StreakOut(BaseModel):
    """Return the learner's streak state."""

    current_length: int
    longest_length: int
    last_activity_date: str | None


class GamificationSummaryOut(BaseModel):
    """Return the learner's motivation summary."""

    xp_total: int
    level: int
    xp_into_level: int
    xp_for_next_level: int
    streak: StreakOut
    achievements: list[AchievementOut]
    recent_xp: list[XpRecordOut]

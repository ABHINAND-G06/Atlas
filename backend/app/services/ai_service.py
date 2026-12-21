"""AI Mentor services.

The AI Mentor is advisory.  It reads a minimum authorized context and
never writes learner data.  When no provider is configured, deterministic
fallback guidance keeps the feature useful.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta
from typing import Any

import httpx
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.base import utc_now
from app.db.models import (
    LearningPath,
    LearningPathTopic,
    LearningSession,
    Resource,
    Task,
    Topic,
    TopicProgress,
    TopicResource,
    User,
)
from app.domain.constants import (
    AI_CONTEXT_RESOURCE_LIMIT,
    AI_CONTEXT_SESSION_LIMIT,
    AI_CONTEXT_TASK_LIMIT,
    SessionStatus,
    TaskStatus,
)
from app.schemas.ai import (
    AiRequestBase,
    AiResponseOut,
    ExplanationRequest,
    GreetingRequest,
    NextStepsRequest,
    OrganizationSuggestionsRequest,
    RecapRequest,
    RelationshipsRequest,
    ResourceRecommendationRequest,
    RevisionRequest,
)
from app.services.ownership import owned_topic, owned_topics
from app.services.time_utils import ensure_utc, local_date, local_now, local_today

LOGGER = logging.getLogger("atlas.ai")
SYSTEM_PROMPT = (
    "You are the Atlas AI Mentor. Atlas is a human-controlled learning manager. "
    "Give short, calm, practical guidance based only on the supplied context. "
    "Use at most 180 words. Do not invent sources, facts, or learner activity. "
    "Do not claim that you changed data. Use plain language. "
    "Mark uncertainty with 'likely' or 'check'. End with one clear next action."
)


def _recent_sessions(
    db: Session, user: User, topic_id, limit: int
) -> list[LearningSession]:
    """Return recent completed Sessions for AI context."""

    filters = [
        LearningSession.user_id == user.user_id,
        LearningSession.status == SessionStatus.COMPLETED.value,
    ]
    if topic_id is not None:
        filters.append(LearningSession.topic_id == topic_id)
    return list(
        db.scalars(
            select(LearningSession)
            .where(*filters)
            .order_by(LearningSession.ended_at.desc())
            .limit(limit)
        ).all()
    )


def _topic_resources(db: Session, user: User, topic_id, limit: int) -> list[Resource]:
    """Return active Resources for one Topic or the learner."""

    statement = select(Resource).where(
        Resource.user_id == user.user_id,
        Resource.status == "active",
    )
    if topic_id is not None:
        statement = statement.join(
            TopicResource, TopicResource.resource_id == Resource.resource_id
        ).where(TopicResource.topic_id == topic_id)
    return list(
        db.scalars(statement.order_by(Resource.updated_at.desc()).limit(limit)).all()
    )


def _open_tasks(db: Session, user: User, topic_id, limit: int) -> list[Task]:
    """Return open Tasks for AI context."""

    filters = [
        Task.user_id == user.user_id,
        Task.archived_at.is_(None),
        Task.status != TaskStatus.COMPLETED.value,
    ]
    if topic_id is not None:
        filters.append(Task.topic_id == topic_id)
    return list(
        db.scalars(
            select(Task)
            .where(*filters)
            .order_by(Task.due_at.is_(None), Task.due_at.asc(), Task.created_at.desc())
            .limit(limit)
        ).all()
    )


def _collect_context(
    db: Session, user: User, payload: AiRequestBase, *, session_limit: int = AI_CONTEXT_SESSION_LIMIT
) -> tuple[dict[str, Any], list[str]]:
    """Build the minimum authorized context for one AI request."""

    topic = None
    if payload.topic_id is not None:
        topic = owned_topic(db, user, payload.topic_id)

    sessions = _recent_sessions(db, user, topic.topic_id if topic else None, session_limit)
    resources = _topic_resources(db, user, topic.topic_id if topic else None, AI_CONTEXT_RESOURCE_LIMIT)
    tasks = _open_tasks(db, user, topic.topic_id if topic else None, AI_CONTEXT_TASK_LIMIT)
    streak = db.scalar(select(func.count(TopicProgress.progress_id)).where(TopicProgress.user_id == user.user_id))

    session_rows = [
        {
            "topic": topic.name if topic else (db.get(Topic, item.topic_id).name if db.get(Topic, item.topic_id) else "Unknown"),
            "summary": (item.summary or item.notes or "No summary recorded.")[:600],
            "ended_at": (ensure_utc(item.ended_at) or ensure_utc(item.started_at) or utc_now()).isoformat(),
            "minutes": max(
                0,
                int(
                    (
                        (ensure_utc(item.ended_at) or ensure_utc(item.started_at) or utc_now())
                        - (ensure_utc(item.started_at) or utc_now())
                    ).total_seconds()
                    // 60
                ),
            ),
        }
        for item in sessions
    ]
    resource_rows = [
        {
            "title": item.title[:200],
            "type": item.resource_type,
            "has_location": bool(item.location),
        }
        for item in resources
    ]
    task_rows = [
        {"title": item.title[:200], "priority": item.priority, "has_due_date": item.due_at is not None}
        for item in tasks
    ]

    context: dict[str, Any] = {
        "learner_name": user.display_name[:120],
        "timezone": user.timezone,
        "local_date": local_today(user.timezone).isoformat(),
        "topic": (
            {"name": topic.name, "description": (topic.description or "")[:500]} if topic else None
        ),
        "recent_sessions": session_rows,
        "resources": resource_rows,
        "open_tasks": task_rows,
        "topic_progress_count": streak or 0,
    }

    summary_lines = [
        f"Context: {len(session_rows)} recent Session(s), {len(resource_rows)} Resource(s), "
        f"{len(task_rows)} open Task(s).",
    ]
    if topic is not None:
        summary_lines.append(f"Topic: {topic.name}.")
    return context, summary_lines


def _call_provider(instruction: str, context: dict[str, Any]) -> str:
    """Call an OpenAI-compatible chat completion endpoint."""

    settings = get_settings()
    url = settings.ai_base_url.rstrip("/") + "/chat/completions"
    user_content = (
        instruction
        + "\n\nAuthorized learner context (JSON):\n"
        + json.dumps(context, ensure_ascii=True)
    )
    response = httpx.post(
        url,
        headers={
            "Authorization": f"Bearer {settings.ai_api_key}",
            "Content-Type": "application/json",
        },
        json={
            "model": settings.ai_model,
            "temperature": 0.3,
            "max_tokens": 400,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_content},
            ],
        },
        timeout=settings.ai_timeout_seconds,
    )
    response.raise_for_status()
    body = response.json()
    content = body.get("choices", [{}])[0].get("message", {}).get("content")
    if not isinstance(content, str) or not content.strip():
        raise ValueError("AI provider returned no text")
    return content.strip()


def _format_recent(context: dict[str, Any]) -> str:
    """Return a short textual recap from context rows."""

    sessions = context.get("recent_sessions", [])
    if not sessions:
        return "You have no completed Session context yet."
    lines = []
    for item in sessions[:3]:
        lines.append(f"- {item['topic']}: {item['summary'][:180]}")
    return "\n".join(lines)


def _fallback(kind: str, context: dict[str, Any], payload: AiRequestBase) -> str:
    """Return deterministic mentor guidance without an AI provider."""

    sessions = context.get("recent_sessions", [])
    tasks = context.get("open_tasks", [])
    resources = context.get("resources", [])
    topic = context.get("topic")

    if kind == "greeting":
        if sessions:
            latest = sessions[0]
            return (
                f"Welcome back. Your latest Session was on {latest['topic']}: "
                f"{latest['summary'][:160]} "
                f"You have {len(tasks)} open Task(s). Next action: start a short Session "
                "and record one clear summary."
            )
        return (
            "Welcome to Atlas. Create a Topic, add one Resource, and start a short "
            "Learning Session. A recorded Session gives you a clear point to resume."
        )

    if kind == "recap":
        if not sessions:
            return "Atlas has no completed Session to recap. Complete one short Session first."
        return "Recent learning context:\n" + _format_recent(context) + (
            "\nNext action: continue the first Topic and note what changed in your understanding."
        )

    if kind == "explanation":
        question = (payload.question or "").strip()
        base = (
            f"Atlas cannot generate a live explanation without an AI provider. "
            f"Your question was: {question[:200]}. "
        )
        if topic:
            base += f"Review the saved Resources for {topic['name']}. "
        elif resources:
            base += "Review one saved Resource and write a short explanation in your own words. "
        return base + "Next action: add AI_API_KEY to enable live explanations."

    if kind == "next_steps":
        if tasks:
            return (
                f"Your clearest next step is the open Task: {tasks[0]['title'][:180]}. "
                "Complete it first. Then start a Session and record one sentence about the result."
            )
        if sessions:
            return (
                f"You last studied {sessions[0]['topic']}. Start a new Session on the same Topic "
                "and add one small Task that tests your understanding."
            )
        return "Start by creating one Topic and one concrete Task. Small, specific work is easier to resume."

    if kind == "resources":
        if not resources:
            return "No saved Resource matches this context. Add one Resource to the Topic first."
        titles = "; ".join(item["title"] for item in resources[:4])
        return (
            f"Saved Resources for this context: {titles}. "
            "These are Atlas records, not external suggestions. Next action: open one and add a short note."
        )

    if kind == "revision":
        if not sessions:
            return "There is no learned context to revise yet. Complete one Session first."
        latest = sessions[0]
        return (
            f"Revision candidate: {latest['topic']}. "
            f"Recall your last summary without reading it: {latest['summary'][:160]} "
            "Then compare. Next action: schedule a 10-minute review Session."
        )

    if kind == "relationships":
        topic_names = [item.get("name", "") for item in context.get("topics", []) if item.get("name")]
        if len(topic_names) >= 2:
            return (
                f"Candidate relationship: {topic_names[0]} and {topic_names[1]} may support each other. "
                "Check shared Resources and Tasks before you rely on this link. "
                "Next action: add a Project Topic association only after you confirm the connection."
            )
        return (
            "Atlas needs at least two Topic contexts to suggest a relationship. "
            "Open two Topics and request this guidance again."
        )

    if kind == "organization":
        suggestions = context.get("organization", [])
        if not suggestions:
            return "No clear organization issue appeared in the authorized context."
        return (
            "Organization suggestions (advisory):\n- "
            + "\n- ".join(suggestions[:4])
            + "\nConfirm each change in the normal Topic screens. Atlas will not apply it automatically."
        )

    return "Atlas has no guidance for this request."


def _organization_issues(db: Session, user: User) -> list[str]:
    """Return deterministic organization observations for one learner."""

    issues: list[str] = []
    topics = db.scalars(select(Topic).where(Topic.user_id == user.user_id)).all()
    for topic in topics:
        resources = db.scalar(
            select(func.count(TopicResource.resource_id)).where(TopicResource.topic_id == topic.topic_id)
        ) or 0
        tasks = db.scalar(
            select(func.count(Task.task_id)).where(
                Task.user_id == user.user_id,
                Task.topic_id == topic.topic_id,
                Task.archived_at.is_(None),
            )
        ) or 0
        if resources == 0 and tasks == 0:
            issues.append(
                f"{topic.name} has no Resource and no Task. Add one of each or merge it into a parent Topic."
            )
    empty_paths = db.scalars(
        select(LearningPath.name)
        .outerjoin(
            LearningPathTopic,
            LearningPathTopic.learning_path_id == LearningPath.learning_path_id,
        )
        .where(LearningPath.user_id == user.user_id)
        .group_by(LearningPath.learning_path_id, LearningPath.name)
        .having(func.count(LearningPathTopic.topic_id) == 0)
    ).all()
    for name in empty_paths[:5]:
        issues.append(f"Review the Topics in {name} to keep the path focused.")
    return issues[:6]


def _relationships_context(db: Session, user: User, payload: RelationshipsRequest) -> dict[str, Any]:
    """Build a Topic relationship context from supplied identifiers."""

    if not payload.topic_ids:
        return {"topics": []}
    topics = owned_topics(db, user, payload.topic_ids)
    rows = []
    for topic in topics:
        resources = db.scalar(
            select(func.count(TopicResource.resource_id)).where(TopicResource.topic_id == topic.topic_id)
        ) or 0
        tasks = db.scalar(
            select(func.count(Task.task_id)).where(
                Task.user_id == user.user_id,
                Task.topic_id == topic.topic_id,
                Task.archived_at.is_(None),
            )
        ) or 0
        rows.append({"name": topic.name, "resources": resources, "tasks": tasks})
    return {"topics": rows}


def _generate(
    kind: str,
    instruction: str,
    context: dict[str, Any],
    payload: AiRequestBase,
) -> AiResponseOut:
    """Generate an AI response or a safe fallback response."""

    settings = get_settings()
    if settings.ai_enabled:
        try:
            text = _call_provider(instruction, context)
            return AiResponseOut(
                kind=kind,
                text=text,
                source="ai",
                degraded=False,
                advisory=True,
                context_summary=[
                    f"Context rows: {len(context.get('recent_sessions', []))} Sessions, "
                    f"{len(context.get('resources', []))} Resources."
                ],
                generated_at=utc_now(),
            )
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
            LOGGER.warning("AI provider failure: %s", exc)

    return AiResponseOut(
        kind=kind,
        text=_fallback(kind, context, payload),
        source="fallback",
        degraded=True,
        advisory=True,
        context_summary=[
            "Atlas used local, deterministic guidance because the AI provider is unavailable."
        ],
        generated_at=utc_now(),
    )


def greeting(db: Session, user: User, payload: GreetingRequest) -> AiResponseOut:
    """Return a contextual, non-blocking greeting."""

    context, _ = _collect_context(db, user, payload, session_limit=3)
    context["current_local_time"] = local_now(user.timezone).isoformat()
    return _generate(
        "greeting",
        "Write a short greeting. Mention recent learning only when it exists. "
        "Give one next action. Do not use a sales tone.",
        context,
        payload,
    )


def recap(db: Session, user: User, payload: RecapRequest) -> AiResponseOut:
    """Return a learning recap from authorized Session context."""

    context, _ = _collect_context(db, user, payload, session_limit=payload.session_limit)
    return _generate(
        "recap",
        "Summarize the recent learning in no more than five short lines. "
        "Separate recorded facts from interpretation.",
        context,
        payload,
    )


def explanation(db: Session, user: User, payload: ExplanationRequest) -> AiResponseOut:
    """Return an explanation for an explicit question."""

    context, _ = _collect_context(db, user, payload)
    context["question"] = payload.question
    return _generate(
        "explanation",
        "Answer the learner's question. Use the saved context when it applies. "
        "State uncertainty. Do not invent citations.",
        context,
        payload,
    )


def next_steps(db: Session, user: User, payload: NextStepsRequest) -> AiResponseOut:
    """Return advisory next-step recommendations."""

    context, _ = _collect_context(db, user, payload)
    return _generate(
        "next_steps",
        "Recommend one or two next learning actions. Prefer open Tasks and unfinished Topics. "
        "Keep learner control explicit.",
        context,
        payload,
    )


def resource_recommendations(
    db: Session, user: User, payload: ResourceRecommendationRequest
) -> AiResponseOut:
    """Suggest relevant saved Resources or external directions."""

    context, _ = _collect_context(db, user, payload)
    return _generate(
        "resources",
        "Suggest relevant learning material. Clearly separate saved Atlas Resources from "
        "external suggestions. Do not claim to save anything.",
        context,
        payload,
    )


def revision(db: Session, user: User, payload: RevisionRequest) -> AiResponseOut:
    """Return revision suggestions after a meaningful period."""

    context, _ = _collect_context(db, user, payload)
    return _generate(
        "revision",
        "Suggest a short revision action. Use the learner's last summaries. "
        "Do not interrupt with more than one suggestion.",
        context,
        payload,
    )


def relationships(db: Session, user: User, payload: RelationshipsRequest) -> AiResponseOut:
    """Return advisory Topic relationship suggestions."""

    context, _ = _collect_context(db, user, payload)
    context.update(_relationships_context(db, user, payload))
    return _generate(
        "relationships",
        "Suggest possible relationships between the supplied Topics. These are suggestions, "
        "not authoritative graph edges. Mention shared Resources or Tasks when present.",
        context,
        payload,
    )


def organization(db: Session, user: User, payload: OrganizationSuggestionsRequest) -> AiResponseOut:
    """Return advisory organization suggestions.  No data changes occur."""

    context, _ = _collect_context(db, user, payload)
    context["organization"] = _organization_issues(db, user)
    return _generate(
        "organization",
        "Suggest organization improvements. Every suggestion requires learner confirmation. "
        "Do not claim to apply changes.",
        context,
        payload,
    )


def recent_revision_candidates(db: Session, user: User, days: int = 7) -> list[str]:
    """Return Topic names without recent completed Sessions."""

    cutoff = utc_now() - timedelta(days=days)
    topics = db.scalars(
        select(Topic).where(Topic.user_id == user.user_id, Topic.status == "active")
    ).all()
    names: list[str] = []
    for topic in topics:
        latest = db.scalar(
            select(func.max(LearningSession.ended_at)).where(
                LearningSession.user_id == user.user_id,
                LearningSession.topic_id == topic.topic_id,
                LearningSession.status == SessionStatus.COMPLETED.value,
            )
        )
        latest_utc = ensure_utc(latest)
        if latest_utc is None or latest_utc < cutoff:
            names.append(topic.name)
    return names


def local_activity_days(db: Session, user: User, days: int = 30) -> set:
    """Return recent local activity dates for continuity prompts."""

    start = utc_now() - timedelta(days=days)
    rows = db.execute(
        select(LearningSession.ended_at, LearningSession.started_at).where(
            LearningSession.user_id == user.user_id,
            LearningSession.status == SessionStatus.COMPLETED.value,
            LearningSession.ended_at >= start,
        )
    ).all()
    days_set = set()
    for ended_at, started_at in rows:
        day = local_date(ended_at or started_at, user.timezone)
        if day is not None:
            days_set.add(day)
    return days_set

"""Resource management endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Header, Query, Response, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_csrf
from app.db.models import User
from app.db.session import get_db
from app.schemas.common import Paginated
from app.schemas.resource import (
    ResourceAssociationReplace,
    ResourceCreate,
    ResourceDetail,
    ResourceOut,
    ResourceUpdate,
)
from app.schemas.topic import TopicRef
from app.services import idempotency_service, resource_service
from app.services.pagination import build_page_meta

router = APIRouter(
    prefix="/resources",
    tags=["Resources"],
    dependencies=[Depends(get_current_user), Depends(require_csrf)],
)


@router.get("", response_model=Paginated[ResourceOut])
def list_resources(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    topic_id: uuid.UUID | None = None,
    resource_type: str | None = Query(
        default=None,
        pattern="^(article|video|documentation|book|pdf|course|repository|note|other)$",
    ),
    status_filter: str | None = Query(
        default=None, alias="status", pattern="^(active|archived)$"
    ),
    q: str | None = Query(default=None, max_length=120),
    include_archived: bool = False,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Paginated[ResourceOut]:
    """Return a filtered page of Resources."""

    items, safe_page, safe_size, total = resource_service.list_resources(
        db,
        user,
        page=page,
        page_size=page_size,
        topic_id=topic_id,
        resource_type=resource_type,
        status=status_filter,
        query=q,
        include_archived=include_archived,
    )
    return Paginated[ResourceOut](
        data=items,
        pagination=build_page_meta(safe_page, safe_size, total),
    )


@router.post("", response_model=ResourceOut, status_code=status.HTTP_201_CREATED)
def create_resource(
    payload: ResourceCreate,
    idempotency_key: str | None = Header(default=None, alias="X-Idempotency-Key"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a Resource with at least one Topic association."""

    guard = idempotency_service.begin(
        db,
        user,
        "resource.create",
        idempotency_key,
        payload.model_dump(mode="json"),
    )
    if guard.is_replay:
        return JSONResponse(
            status_code=guard.replay_status or 201,
            content=guard.replay_body or {},
            headers={"Idempotent-Replay": "true"},
        )
    try:
        result = resource_service.create_resource(db, user, payload)
    except Exception:
        idempotency_service.abort(db, guard)
        raise
    idempotency_service.finish(db, guard, 201, result.model_dump(mode="json"))
    return result


@router.get("/{resource_id}", response_model=ResourceDetail)
def get_resource(
    resource_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResourceDetail:
    """Return one Resource with Topic references."""

    return resource_service.get_resource(db, user, resource_id)


@router.patch("/{resource_id}", response_model=ResourceDetail)
def update_resource(
    resource_id: uuid.UUID,
    payload: ResourceUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResourceDetail:
    """Update one Resource or replace its Topic associations."""

    return resource_service.update_resource(db, user, resource_id, payload)


@router.delete("/{resource_id}", status_code=status.HTTP_204_NO_CONTENT)
def archive_resource(
    resource_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Archive one Resource and preserve Session history."""

    resource_service.archive_resource(db, user, resource_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{resource_id}/topics", response_model=list[TopicRef])
def resource_topics(
    resource_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[TopicRef]:
    """Return Topic references for one Resource."""

    return resource_service.list_topics_for_resource(db, user, resource_id)


@router.post("/{resource_id}/topics", response_model=ResourceDetail)
def add_topic(
    resource_id: uuid.UUID,
    payload: TopicRef,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResourceDetail:
    """Add one Topic association to a Resource."""

    return resource_service.add_topic(db, user, resource_id, payload.topic_id)


@router.put("/{resource_id}/topics", response_model=ResourceDetail)
def replace_topics(
    resource_id: uuid.UUID,
    payload: ResourceAssociationReplace,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResourceDetail:
    """Replace all Topic associations for a Resource."""

    return resource_service.replace_topics(db, user, resource_id, payload.topic_ids)


@router.delete("/{resource_id}/topics/{topic_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_topic(
    resource_id: uuid.UUID,
    topic_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Remove one Topic association while keeping at least one Topic."""

    resource_service.remove_topic(db, user, resource_id, topic_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

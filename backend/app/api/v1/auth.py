"""Authentication and session endpoints."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import (
    clear_auth_cookies,
    ensure_csrf_cookie,
    get_auth_session,
    get_current_user,
    require_csrf,
    set_session_cookie,
)
from app.core.config import get_settings
from app.core.rate_limit import limiter
from app.db.models import User
from app.db.session import get_db
from app.schemas.auth import (
    CsrfOut,
    LoginRequest,
    MessageOut,
    PasswordResetConfirm,
    PasswordResetRequest,
    PasswordResetRequestOut,
    RegisterRequest,
    UserOut,
)
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])
LOGGER = logging.getLogger("atlas.auth")


def _client_ip(request: Request) -> str:
    """Return the direct client address for rate limiting."""

    return request.client.host if request.client else "unknown"


@router.get("/csrf", response_model=CsrfOut)
def csrf_token(request: Request, response: Response) -> CsrfOut:
    """Return a CSRF token and set its cookie when missing."""

    token = ensure_csrf_cookie(response, request)
    return CsrfOut(csrf_token=token)


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> UserOut:
    """Register one learner and open a server-side session."""

    settings = get_settings()
    limiter.check(
        f"register:{_client_ip(request)}",
        limit=settings.login_rate_limit,
        window_seconds=600,
    )
    user = auth_service.register_user(db, payload)
    raw_token, _ = auth_service.create_auth_session(db, user, request.headers.get("user-agent"))
    set_session_cookie(response, raw_token)
    ensure_csrf_cookie(response, request)
    return auth_service.user_out(user)


@router.post("/login", response_model=UserOut)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> UserOut:
    """Authenticate one learner and rotate the server-side session."""

    settings = get_settings()
    email_key = str(payload.email).strip().lower()
    limiter.check(
        f"login-ip:{_client_ip(request)}",
        limit=settings.login_rate_limit * 2,
        window_seconds=600,
    )
    limiter.check(
        f"login-email:{email_key}",
        limit=settings.login_rate_limit,
        window_seconds=600,
    )
    user = auth_service.authenticate(db, str(payload.email), payload.password)
    raw_token, _ = auth_service.create_auth_session(db, user, request.headers.get("user-agent"))
    set_session_cookie(response, raw_token)
    ensure_csrf_cookie(response, request)
    return auth_service.user_out(user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    request: Request,
    response: Response,
    user: User = Depends(get_current_user),
    auth_session=Depends(get_auth_session),
    _csrf: None = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> Response:
    """Revoke the current session and clear authentication cookies."""

    auth_service.revoke_session(db, auth_session)
    clear_auth_cookies(response)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)) -> UserOut:
    """Return the authenticated learner profile."""

    return auth_service.user_out(user)


@router.post(
    "/password-reset/request",
    response_model=PasswordResetRequestOut,
    status_code=status.HTTP_202_ACCEPTED,
)
def request_password_reset(
    payload: PasswordResetRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> PasswordResetRequestOut:
    """Create a password reset token without revealing account existence."""

    settings = get_settings()
    email_key = str(payload.email).strip().lower()
    limiter.check(
        f"reset-ip:{_client_ip(request)}",
        limit=settings.reset_rate_limit,
        window_seconds=900,
    )
    limiter.check(
        f"reset-email:{email_key}",
        limit=settings.reset_rate_limit,
        window_seconds=900,
    )
    created, raw_token = auth_service.request_password_reset(db, str(payload.email), _client_ip(request))
    debug_token = None
    if created and raw_token and settings.debug and not settings.is_production:
        debug_token = raw_token
        LOGGER.info("Development password reset token for %s: %s", email_key, raw_token)
    return PasswordResetRequestOut(
        message="If the account exists, Atlas created password reset instructions.",
        debug_reset_token=debug_token,
    )


@router.post("/password-reset/confirm", status_code=status.HTTP_204_NO_CONTENT)
def confirm_password_reset(
    payload: PasswordResetConfirm,
    db: Session = Depends(get_db),
) -> Response:
    """Set a new password for a valid single-use reset token."""

    auth_service.reset_password(db, payload.token, payload.new_password)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/session", response_model=MessageOut)
def session_status(user: User = Depends(get_current_user)) -> MessageOut:
    """Confirm that the current session is valid."""

    return MessageOut(message=f"Signed in as {user.email}")

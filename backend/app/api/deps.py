"""Request dependencies for authentication, CSRF and cookies."""

from __future__ import annotations

from fastapi import Depends, Request, Response
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError
from app.core.security import constant_time_equal, generate_csrf_token
from app.db.models import AuthSession, User
from app.db.session import get_db
from app.services import auth_service


def read_session_token(request: Request) -> str | None:
    """Return the session cookie value from the request."""

    settings = get_settings()
    return request.cookies.get(settings.session_cookie_name)


def get_current_user(
    request: Request, db: Session = Depends(get_db)
) -> User:
    """Return the authenticated learner or raise 401."""

    token = read_session_token(request)
    if not token:
        raise AppError(401, "authentication_required", "Sign in to continue.")
    resolved = auth_service.resolve_session(db, token)
    if resolved is None:
        raise AppError(401, "invalid_session", "Your session is not valid. Sign in again.")
    user, auth_session = resolved
    request.state.auth_session = auth_session
    request.state.session_token = token
    return user


def get_auth_session(request: Request) -> AuthSession:
    """Return the current authentication session from request state."""

    auth_session = getattr(request.state, "auth_session", None)
    if auth_session is None:
        raise AppError(401, "authentication_required", "Sign in to continue.")
    return auth_session


def require_csrf(request: Request) -> None:
    """Enforce the double-submit CSRF token for unsafe requests."""

    if request.method in {"GET", "HEAD", "OPTIONS"}:
        return
    settings = get_settings()
    cookie_token = request.cookies.get(settings.csrf_cookie_name, "")
    header_token = request.headers.get("X-CSRF-Token", "")
    if not cookie_token or not header_token or not constant_time_equal(cookie_token, header_token):
        raise AppError(
            403,
            "csrf_failed",
            "The CSRF token is missing or invalid. Refresh the page and try again.",
        )


def ensure_csrf_cookie(response: Response, request: Request) -> str:
    """Return the CSRF token and add its cookie when missing."""

    settings = get_settings()
    token = request.cookies.get(settings.csrf_cookie_name)
    if not token:
        token = generate_csrf_token()
        response.set_cookie(
            key=settings.csrf_cookie_name,
            value=token,
            httponly=False,
            secure=settings.secure_cookies,
            samesite=settings.cookie_samesite,
            path="/",
            max_age=settings.session_ttl_days * 86400,
        )
    return token


def set_session_cookie(response: Response, raw_token: str) -> None:
    """Add the secure session cookie to a response."""

    settings = get_settings()
    response.set_cookie(
        key=settings.session_cookie_name,
        value=raw_token,
        httponly=True,
        secure=settings.secure_cookies,
        samesite=settings.cookie_samesite,
        path="/",
        max_age=settings.session_ttl_days * 86400,
    )


def clear_auth_cookies(response: Response) -> None:
    """Remove the session and CSRF cookies."""

    settings = get_settings()
    response.delete_cookie(settings.session_cookie_name, path="/")
    response.delete_cookie(settings.csrf_cookie_name, path="/")


def idempotency_replay_response(replay_status: int, replay_body: dict) -> JSONResponse:
    """Return the stored result of an idempotent operation."""

    return JSONResponse(
        status_code=replay_status,
        content=replay_body,
        headers={"Idempotent-Replay": "true"},
    )

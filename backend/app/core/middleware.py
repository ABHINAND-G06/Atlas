"""HTTP middleware for request identity, origin checks and safe headers."""

from __future__ import annotations

import logging
import uuid
from collections.abc import Awaitable, Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import get_settings
from app.core.errors import error_payload

LOGGER = logging.getLogger("atlas.http")
UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Attach a request identifier and enforce basic HTTP protections."""

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        """Process one HTTP request and return one HTTP response."""

        settings = get_settings()
        request_id = request.headers.get("X-Request-ID", "").strip()[:64]
        if not request_id:
            request_id = uuid.uuid4().hex
        request.state.request_id = request_id

        origin = request.headers.get("origin")
        if origin and request.method in UNSAFE_METHODS and origin not in settings.allowed_origins:
            from fastapi.responses import JSONResponse

            return JSONResponse(
                status_code=403,
                content=error_payload(
                    request,
                    "origin_rejected",
                    "The request origin is not allowed.",
                ),
            )

        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        if settings.is_production:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        LOGGER.info("%s %s -> %s", request.method, request.url.path, response.status_code)
        return response

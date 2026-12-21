"""Consistent error responses for the Atlas API."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

LOGGER = logging.getLogger("atlas.errors")


class AppError(Exception):
    """Represent an expected application error with a safe response."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        *,
        details: Any | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details
        self.headers = headers or {}


def error_payload(request: Request, code: str, message: str, details: Any = None) -> dict:
    """Build the canonical error body for one request."""

    return {
        "error": {
            "code": code,
            "message": message,
            "details": details,
            "request_id": getattr(request.state, "request_id", None),
        }
    }


def register_exception_handlers(app: FastAPI) -> None:
    """Add all exception handlers to the FastAPI application."""

    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        """Return a controlled business or validation error."""

        return JSONResponse(
            status_code=exc.status_code,
            content=error_payload(request, exc.code, exc.message, exc.details),
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        """Return a stable 422 response for invalid request input."""

        items = []
        for item in exc.errors():
            items.append(
                {
                    "field": ".".join(str(part) for part in item.get("loc", [])),
                    "message": item.get("msg", "Invalid value"),
                    "type": item.get("type", "validation_error"),
                }
            )
        return JSONResponse(
            status_code=422,
            content=error_payload(
                request,
                "validation_error",
                "The request contains invalid input.",
                items,
            ),
        )

    @app.exception_handler(IntegrityError)
    async def handle_integrity_error(
        request: Request, exc: IntegrityError
    ) -> JSONResponse:
        """Return 409 for a database uniqueness or state conflict."""

        LOGGER.warning("Database integrity conflict: %s", exc.orig)
        return JSONResponse(
            status_code=409,
            content=error_payload(
                request,
                "conflict",
                "The change conflicts with an existing record or constraint.",
            ),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        """Return a safe 500 response and log the technical cause."""

        LOGGER.exception("Unhandled error request_id=%s", getattr(request.state, "request_id", None))
        return JSONResponse(
            status_code=500,
            content=error_payload(
                request,
                "internal_error",
                "Atlas could not complete the request. Try again.",
            ),
        )

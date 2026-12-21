"""Pagination helpers for list endpoints."""

from __future__ import annotations

import math

from app.schemas.common import PaginationMeta

DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100


def clean_page(page: int, page_size: int) -> tuple[int, int, int]:
    """Return a safe page number, page size and offset."""

    safe_page = max(1, page)
    safe_size = min(max(1, page_size), MAX_PAGE_SIZE)
    return safe_page, safe_size, (safe_page - 1) * safe_size


def build_page_meta(page: int, page_size: int, total_items: int) -> PaginationMeta:
    """Build pagination metadata for one result page."""

    total_pages = math.ceil(total_items / page_size) if total_items else 0
    return PaginationMeta(
        page=page,
        page_size=page_size,
        total_items=total_items,
        total_pages=total_pages,
    )

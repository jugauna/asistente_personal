"""Helpers de paginación Remasa (servidor)."""

from __future__ import annotations

DEFAULT_LIMIT = 10
MAX_LIMIT = 200
PAGE_SIZES = (10, 25, 50)


def clamp_limit(limit: int) -> int:
    if limit < 1:
        return 1
    if limit > MAX_LIMIT:
        return MAX_LIMIT
    return limit


def clamp_offset(offset: int) -> int:
    return max(0, offset)


def clamp_page(page: int, total: int, page_size: int) -> int:
    if page_size <= 0:
        return 0
    max_page = max(0, (total - 1) // page_size) if total > 0 else 0
    return min(max(0, page), max_page)


def page_offset(page: int, page_size: int) -> int:
    return max(0, page) * page_size


def page_meta(total: int, limit: int, offset: int) -> dict[str, int | str]:
    if total == 0:
        return {
            "start": 0,
            "end": 0,
            "total": 0,
            "page": 0,
            "total_pages": 0,
            "label": "tareas",
        }
    start = offset + 1
    end = min(offset + limit, total)
    page = offset // limit if limit else 0
    total_pages = (total + limit - 1) // limit if limit else 0
    return {
        "start": start,
        "end": end,
        "total": total,
        "page": page,
        "total_pages": total_pages,
        "label": "tareas",
    }

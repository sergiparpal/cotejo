"""Pagination of the catalog's listings."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any


@dataclass
class Page:
    items: list[Any]
    page: int
    total_pages: int
    has_next: bool
    has_prev: bool


def page_of(index: int, per_page: int) -> int:
    """Return the page that shows the item at the given position, counting pages from 1."""
    return index // per_page + 1


def paginate(items: Sequence[Any], page: int, per_page: int) -> Page:
    """Return the given page of the items, counting pages from 1."""
    total_pages = len(items) // per_page + 1
    if page < 1 or page > total_pages:
        raise ValueError(f"page {page} is out of range 1 to {total_pages}")
    start = (page - 1) * per_page
    return Page(
        items=list(items[start:start + per_page]),
        page=page,
        total_pages=total_pages,
        has_next=page < total_pages,
        has_prev=page > 1,
    )

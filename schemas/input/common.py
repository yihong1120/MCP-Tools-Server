from __future__ import annotations

from typing import TypedDict


class PaginationParams(TypedDict, total=False):
    """Common pagination parameters.

    Attributes:
        page: Page number (1-indexed).
        page_size: Number of items per page.
        offset: Alternative to page: number of items to skip.
        limit: Alternative to page_size: maximum items to return.
    """

    page: int
    page_size: int
    offset: int
    limit: int


class FilterParams(TypedDict, total=False):
    """Common filter parameters.

    Attributes:
        filters: Dictionary of field-value pairs for filtering.
        sort_by: Field name to sort by.
        sort_order: Sort order ('asc' or 'desc').
    """

    filters: dict[str, object]
    sort_by: str
    sort_order: str


class UserContextParams(TypedDict, total=False):
    """Common user context parameters for multi-tenant operations.

    Attributes:
        user_id: User identifier for data isolation.
        chat_id: Chat/session identifier for context.
    """

    user_id: str | None
    chat_id: str | None


__all__ = ['PaginationParams', 'FilterParams', 'UserContextParams']

from __future__ import annotations

from typing import TypedDict


class NewsSearchParams(TypedDict, total=False):
    """Parameters for news search requests.

    Attributes:
        query: Search query string (required when total=False not set).
        max_results: Maximum number of results to return.
    """

    query: str
    max_results: int


__all__ = ['NewsSearchParams']

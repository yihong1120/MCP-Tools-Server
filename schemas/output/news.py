from __future__ import annotations

from typing import TypedDict

from schemas.output.common import SourceInfo


class NewsResult(TypedDict, total=False):
    """Structured representation of a single news search result."""

    title: str
    url: str | None
    snippet: str
    date: str | None
    source: str | None
    rank: int
    engine: str


class NewsSearchResponse(TypedDict, total=False):
    """Response structure for news search operations.

    Notes:
        Core functions may omit optional fields like ``sources``/``error``.
    """

    query: str
    results: list[NewsResult]
    sources: list[SourceInfo]  # Unified format: {title, url, type}
    error: str


# Tool-layer names used by ``tools/news/api.py``.
NewsSearchItem = NewsResult
NewsSearchResult = NewsSearchResponse


__all__ = [
    'NewsResult',
    'NewsSearchResponse',
    'NewsSearchItem',
    'NewsSearchResult',
]

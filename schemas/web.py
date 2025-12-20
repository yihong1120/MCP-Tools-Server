from __future__ import annotations

from typing import TypedDict


class WebResult(TypedDict, total=False):
    """Structured representation of a single web search result.

    Attributes:
        title: The title or headline of the web page.
        url: The direct URL to the web page.
        snippet: A brief excerpt from the page content (max 300 characters).
        rank: The position of this result in the search results (1-indexed).
        engine: The search engine identifier (always 'ddg').
    """

    title: str
    url: str | None
    snippet: str
    rank: int
    engine: str


class WebSearchResponse(TypedDict, total=False):
    """Response structure for web search operations.

    Attributes:
        query: The original search query string.
        region: The region code used for the search (e.g., 'wt-wt', 'us-en').
        results: List of formatted web search results.
        error: Error message if the search failed (optional).
    """

    query: str
    region: str
    results: list[WebResult]
    error: str

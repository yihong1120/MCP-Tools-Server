from __future__ import annotations

from typing import TypedDict


class NewsResult(TypedDict, total=False):
    """Structured representation of a single news search result.

    Attributes:
        title: The headline of the news article.
        url: The direct URL to the news article.
        snippet: A brief excerpt from the article (max 300 characters).
        date: Publication or last modified date of the article.
        source: The news source or publisher name.
        rank: The position of this result in the search results (1-indexed).
        engine: The search engine identifier (always 'ddg_news').
    """

    title: str
    url: str | None
    snippet: str
    date: str | None
    source: str | None
    rank: int
    engine: str


class NewsSearchResponse(TypedDict, total=False):
    """Response structure for news search operations.

    Attributes:
        query: The original search query string.
        region: The region code used for the search (e.g., 'wt-wt', 'us-en').
        results: List of formatted news results (deprecated, use sources).
        sources: Unified source format (title/url/type).
        error: Error message if the search failed (optional).
    """

    query: str
    region: str
    results: list[NewsResult]
    sources: list[dict[str, str]]  # Unified format: {title, url, type}
    error: str

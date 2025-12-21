from __future__ import annotations

from typing import TypedDict

from schemas.output.common import SourceInfo


class WebResult(TypedDict, total=False):
    """Structured representation of a single web search result."""

    title: str
    url: str | None
    snippet: str
    rank: int
    engine: str


class WebSearchResponse(TypedDict, total=False):
    """Response structure for web search operations."""

    query: str
    results: list[WebResult]
    error: str


class LinkItem(TypedDict):
    """A link extracted from a page."""

    href: str
    text: str


class ParsedPage(TypedDict, total=False):
    """Lightweight parsed page representation (title/text/links)."""

    title: str | None
    text: str | None
    links: list[LinkItem]


class ReadablePage(TypedDict, total=False):
    """Readability-style page representation (main content)."""

    title: str | None
    canonical: str
    meta_title: str | None
    content: str | None
    links: list[LinkItem]


class FetchUrlResponse(TypedDict):
    """Result structure for ``fetch_url``."""

    url: str
    title: str | None
    text: str | None
    links: list[LinkItem]


class FetchUrlReadableResponse(TypedDict):
    """Result structure for ``fetch_url_readable``."""

    url: str
    title: str | None
    canonical: str
    meta_title: str | None
    content: str | None
    links: list[LinkItem]


class CrawledParsedPage(ParsedPage, total=False):
    """A crawled page in parsed mode."""

    url: str


class CrawledReadablePage(ReadablePage, total=False):
    """A crawled page in readable mode."""

    url: str


class CrawlSiteParsedResponse(TypedDict):
    """Result structure for ``crawl_site(readable=False)``."""

    seed: str
    count: int
    pages: list[CrawledParsedPage]


class CrawlSiteReadableResponse(TypedDict):
    """Result structure for ``crawl_site(readable=True)``."""

    seed: str
    count: int
    pages: list[CrawledReadablePage]


# Tool-layer names used by ``tools/web/api.py``.
WebSearchItem = WebResult


class WebSearchResult(TypedDict, total=False):
    """Tool-facing web search result (adds unified ``sources``)."""

    query: str
    results: list[WebSearchItem]
    sources: list[SourceInfo]
    error: str


__all__ = [
    'WebResult',
    'WebSearchResponse',
    'LinkItem',
    'ParsedPage',
    'ReadablePage',
    'FetchUrlResponse',
    'FetchUrlReadableResponse',
    'CrawledParsedPage',
    'CrawledReadablePage',
    'CrawlSiteParsedResponse',
    'CrawlSiteReadableResponse',
    'WebSearchItem',
    'WebSearchResult',
]

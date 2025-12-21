from __future__ import annotations

from typing import TypedDict


class WebSearchParams(TypedDict, total=False):
    """Parameters for web search requests.

    Attributes:
        query: Search query string.
        max_results: Maximum number of results to return.
    """

    query: str
    max_results: int


class FetchUrlParams(TypedDict, total=False):
    """Parameters for fetching a single URL.

    Attributes:
        url: The URL to fetch.
        max_length: Maximum content length to return.
    """

    url: str
    max_length: int


class FetchUrlReadableParams(TypedDict, total=False):
    """Parameters for fetching URL with readability extraction.

    Attributes:
        url: The URL to fetch.
        max_length: Maximum content length to return.
    """

    url: str
    max_length: int


class CrawlSiteParams(TypedDict, total=False):
    """Parameters for crawling a website.

    Attributes:
        url: The seed URL to start crawling from.
        max_pages: Maximum number of pages to crawl.
        same_domain_only: Whether to restrict crawling to the same domain.
        readable: Whether to use readability extraction for each page.
    """

    url: str
    max_pages: int
    same_domain_only: bool
    readable: bool


__all__ = [
    'WebSearchParams',
    'FetchUrlParams',
    'FetchUrlReadableParams',
    'CrawlSiteParams',
]

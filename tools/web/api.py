from __future__ import annotations

from typing import Literal, TypedDict, cast, overload

from core.web.fetcher import crawl_domain, fetch_html_parsed, fetch_html_readable
from core.web.search import web_search_core
from tools.common.search_api_helpers import (
    maybe_set_error,
    sources_from_title_url_items,
)


class LinkEntry(TypedDict):
    href: str
    text: str


class ParsedPage(TypedDict):
    title: str | None
    text: str | None
    links: list[LinkEntry]


class ReadablePage(TypedDict):
    title: str | None
    content: str | None
    canonical: str
    meta_title: str | None
    links: list[LinkEntry]


class CrawledParsedPage(ParsedPage):
    url: str


class CrawledReadablePage(ReadablePage):
    url: str


class WebSearchItem(TypedDict):
    title: str
    url: str | None
    snippet: str
    rank: int
    engine: Literal['ddg']


class WebSearchResult(TypedDict, total=False):
    query: str
    region: str
    results: list[WebSearchItem]
    sources: list[dict[str, str]]
    error: str


class FetchUrlResponse(TypedDict):
    url: str
    title: str | None
    text: str | None
    links: list[LinkEntry]


class FetchUrlReadableResponse(TypedDict):
    url: str
    title: str | None
    canonical: str
    meta_title: str | None
    content: str | None
    links: list[LinkEntry]


class CrawlSiteReadableResponse(TypedDict):
    seed: str
    count: int
    pages: list[CrawledReadablePage]


class CrawlSiteParsedResponse(TypedDict):
    seed: str
    count: int
    pages: list[CrawledParsedPage]


def web_search(query: str, region: str, max_results: int = 5) -> WebSearchResult:
    core_res = web_search_core(query=query, max_results=max_results, region=region)
    raw_results = core_res.get('results', [])
    results: list[WebSearchItem] = [cast(WebSearchItem, item) for item in raw_results]
    out: WebSearchResult = {
        'query': core_res.get('query', query),
        'region': core_res.get('region', region),
        'results': results,
        'sources': sources_from_title_url_items(
            cast(list[dict[str, object]], results),
            'web',
        ),
    }
    maybe_set_error(cast(dict[str, object], out), cast(dict[str, object], core_res))
    return out


def fetch_url(url: str, max_length: int = 10_000) -> FetchUrlResponse:
    parsed = cast(ParsedPage, fetch_html_parsed(url))
    text: str | None = parsed['text'][:max_length] if parsed['text'] else None
    return {
        'url': url,
        'title': parsed['title'],
        'text': text,
        'links': parsed['links'],
    }


def fetch_url_readable(url: str, max_length: int = 20_000) -> FetchUrlReadableResponse:
    rd = cast(ReadablePage, fetch_html_readable(url))
    content: str | None = rd['content'][:max_length] if rd['content'] else None
    return {
        'url': url,
        'title': rd['title'],
        'canonical': rd['canonical'],
        'meta_title': rd['meta_title'],
        'content': content,
        'links': rd['links'],
    }


@overload
def crawl_site(
    url: str,
    max_pages: int = 5,
    same_domain_only: bool = True,
    readable: Literal[True] = True,
) -> CrawlSiteReadableResponse: ...


@overload
def crawl_site(
    url: str,
    max_pages: int = 5,
    same_domain_only: bool = True,
    readable: Literal[False] = False,
) -> CrawlSiteParsedResponse: ...


def crawl_site(
    url: str,
    max_pages: int = 5,
    same_domain_only: bool = True,
    readable: bool = True,
) -> CrawlSiteReadableResponse | CrawlSiteParsedResponse:
    pages_raw = crawl_domain(
        url,
        max_pages=max_pages,
        same_domain_only=same_domain_only,
        readability=readable,
    )

    if readable:
        pages: list[CrawledReadablePage] = cast(list[CrawledReadablePage], pages_raw)
        return {'seed': url, 'count': len(pages), 'pages': pages}
    pages_p: list[CrawledParsedPage] = cast(list[CrawledParsedPage], pages_raw)
    return {'seed': url, 'count': len(pages_p), 'pages': pages_p}


__all__ = ['web_search', 'fetch_url', 'fetch_url_readable', 'crawl_site']

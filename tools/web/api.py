from __future__ import annotations

from typing import cast
from typing import Literal
from typing import overload

from core.common.config import Settings
from core.web.fetcher import crawl_domain
from core.web.fetcher import fetch_html_parsed
from core.web.fetcher import fetch_html_readable
from core.web.search import web_search_core
from schemas.output.common import TitleUrlItem
from schemas.output.web import CrawledParsedPage
from schemas.output.web import CrawledReadablePage
from schemas.output.web import CrawlSiteParsedResponse
from schemas.output.web import CrawlSiteReadableResponse
from schemas.output.web import FetchUrlReadableResponse
from schemas.output.web import FetchUrlResponse
from schemas.output.web import ParsedPage
from schemas.output.web import ReadablePage
from schemas.output.web import WebSearchItem
from schemas.output.web import WebSearchResult
from tools.common.search_api_helpers import maybe_set_error
from tools.common.search_api_helpers import sources_from_title_url_items

S = Settings()


def web_search(
    query: str,
    max_results: int,
) -> WebSearchResult:
    core_res = web_search_core(
        query=query,
        max_results=max_results,
    )
    raw_results = core_res.get('results', [])
    results: list[WebSearchItem] = [
        cast(WebSearchItem, item) for item in raw_results
    ]
    out: WebSearchResult = {
        'query': core_res.get('query', query),
        'results': results,
        'sources': sources_from_title_url_items(
            cast(list[TitleUrlItem], results),
            'web',
        ),
    }
    maybe_set_error(
        cast(dict[str, object], out),
        cast(dict[str, object], core_res),
    )
    return out


def fetch_url(
    url: str,
    max_length: int = S.web_fetch_max_length,
) -> FetchUrlResponse:
    parsed = cast(ParsedPage, fetch_html_parsed(url))
    text: str | None = parsed['text'][:max_length] if parsed['text'] else None
    return {
        'url': url,
        'title': parsed['title'],
        'text': text,
        'links': parsed['links'],
    }


def fetch_url_readable(
    url: str,
    max_length: int = S.web_fetch_readable_max_length,
) -> FetchUrlReadableResponse:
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
    max_pages: int = S.crawl_max_pages_default,
    same_domain_only: bool = True,
    readable: Literal[True] = True,
) -> CrawlSiteReadableResponse: ...


@overload
def crawl_site(
    url: str,
    max_pages: int = S.crawl_max_pages_default,
    same_domain_only: bool = True,
    readable: Literal[False] = False,
) -> CrawlSiteParsedResponse: ...


def crawl_site(
    url: str,
    max_pages: int = S.crawl_max_pages_default,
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
        pages: list[CrawledReadablePage] = cast(
            list[CrawledReadablePage], pages_raw,
        )
        return {'seed': url, 'count': len(pages), 'pages': pages}
    pages_p: list[CrawledParsedPage] = cast(list[CrawledParsedPage], pages_raw)
    return {'seed': url, 'count': len(pages_p), 'pages': pages_p}


__all__ = ['web_search', 'fetch_url', 'fetch_url_readable', 'crawl_site']

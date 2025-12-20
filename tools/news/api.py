from __future__ import annotations

from typing import Literal, TypedDict, cast

from core.news.search import news_search_core
from tools.common.search_api_helpers import (
    maybe_set_error,
    sources_from_title_url_items,
)


class NewsSearchItem(TypedDict):
    title: str
    url: str | None
    snippet: str
    date: str | None
    source: str | None
    rank: int
    engine: Literal['ddg_news']


class NewsSearchResult(TypedDict, total=False):
    query: str
    region: str
    results: list[NewsSearchItem]
    sources: list[dict[str, str]]
    error: str


def news_search(query: str, region: str, max_results: int = 5) -> NewsSearchResult:
    core_res = news_search_core(query=query, max_results=max_results, region=region)
    raw_results = core_res.get('results', [])
    results: list[NewsSearchItem] = [cast(NewsSearchItem, item) for item in raw_results]
    out: NewsSearchResult = {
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


__all__ = ['news_search']

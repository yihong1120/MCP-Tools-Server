from __future__ import annotations

from typing import cast

from core.news.search import news_search_core
from schemas.output.common import TitleUrlItem
from schemas.output.news import NewsSearchItem
from schemas.output.news import NewsSearchResult
from tools.common.search_api_helpers import maybe_set_error
from tools.common.search_api_helpers import sources_from_title_url_items


def news_search(
    query: str,
    max_results: int,
) -> NewsSearchResult:
    core_res = news_search_core(
        query=query,
        max_results=max_results,
    )
    raw_results = core_res.get('results', [])
    results: list[NewsSearchItem] = [
        cast(NewsSearchItem, item) for item in raw_results
    ]
    out: NewsSearchResult = {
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


__all__ = ['news_search']

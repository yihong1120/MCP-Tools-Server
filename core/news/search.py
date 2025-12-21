from __future__ import annotations

from ddgs import DDGS

from schemas.output.news import NewsResult
from schemas.output.news import NewsSearchResponse


def _format_news(
    raw: list[dict[str, str | None]],
    limit: int,
) -> list[NewsResult]:
    """Format raw DuckDuckGo news results into structured output.

    Args:
        raw: Raw news results from DuckDuckGo API. Each dict may contain
            'title', 'url', 'body', 'date', and 'source' keys.
        limit: Maximum number of results to format.

    Returns:
        A list of formatted news results with consistent structure.

    Note:
        - Strict mode: rows missing required fields are skipped.
        - Snippets are truncated to 300 characters maximum.
        - Results are ranked starting from 1.
    """
    out: list[NewsResult] = []
    rank = 1
    for r in raw:
        if rank > limit:
            break

        title = r.get('title')
        url = r.get('url')
        body = r.get('body')
        if not title or not url or not body:
            continue

        out.append(
            NewsResult(
                title=title,
                url=url,
                snippet=str(body)[:300],
                date=r.get('date'),
                source=r.get('source'),
                rank=rank,
                engine='ddg_news',
            ),
        )
        rank += 1
    return out


def news_search_core(
    query: str,
    max_results: int,
) -> NewsSearchResponse:
    """Perform a DuckDuckGo news search.

    This function performs a direct call to DuckDuckGo News and formats the
    results. Exceptions (e.g., network issues or API errors) are allowed to
    propagate to the caller, who should handle them as appropriate.

    Args:
        query: The search query string.
        max_results: Maximum number of results to return.
        DDG chooses locale/region.

    Returns:
        A dictionary containing:
            - query: The original search query
            - results: List of formatted news results

    Examples:
        >>> result = news_search_core('Python programming', max_results=10)
        >>> print(result['query'])
        'Python programming'
        >>> print(len(result['results']))
        10

        >>> result = news_search_core('AI news', max_results=5)

    Note:
        - Uses 'moderate' safe search setting by default.
        - Empty results are not considered errors.
    """
    with DDGS() as ddg:
        raw: list[dict[str, str | None]] = list(
            ddg.news(
                query=query,
                max_results=max_results,
                safesearch='moderate',
            ),
        )

    # Successfully retrieved results - format and return
    return NewsSearchResponse(
        query=query,
        results=_format_news(raw, max_results),
    )

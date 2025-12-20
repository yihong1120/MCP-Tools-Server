from __future__ import annotations

from ddgs import DDGS

from core.common.config import Settings
from schemas.web import WebResult, WebSearchResponse

# Module-level settings instance
S = Settings()


def _format_results(
    raw: list[dict[str, str | None]],
    limit: int,
) -> list[WebResult]:
    """Format raw DuckDuckGo web search results into structured output.

    Args:
        raw: Raw web search results from DuckDuckGo API. Each dict may
            contain various keys like 'title', 'name', 'href', 'url',
            'link', 'body', 'content', or 'snippet'.
        limit: Maximum number of results to format.

    Returns:
        A list of formatted web search results with consistent structure.

    Note:
        - Multiple field names are checked for compatibility with different
          DuckDuckGo API response formats.
        - Strict mode: rows missing required fields are skipped.
        - Snippets are truncated to 300 characters maximum.
        - Results are ranked starting from 1.
    """
    out: list[WebResult] = []
    rank = 1
    for r in raw:
        if rank > limit:
            break

        title = r.get('title') or r.get('name')
        url = r.get('href') or r.get('url') or r.get('link')
        body = r.get('body') or r.get('content') or r.get('snippet')
        if not title or not url or not body:
            continue

        out.append(
            WebResult(
                title=title,
                url=url,
                snippet=str(body)[:300],
                rank=rank,
                engine='ddg',
            ),
        )
        rank += 1
    return out


def web_search_core(
    query: str,
    region: str,
    max_results: int = S.web_max_results,
) -> WebSearchResponse:
    """Perform a DuckDuckGo web search.

    This function performs a direct call to DuckDuckGo and formats the
    results. Exceptions (e.g., network issues or API errors) are allowed to
    propagate to the caller, who should handle them as appropriate.

    Args:
        query: The search query string.
        max_results: Maximum number of results to return. Defaults to the
            configured web_max_results setting.
        region: Region code for localised results (e.g., 'us-en', 'uk-en').

    Returns:
        A dictionary containing:
            - query: The original search query
            - region: The region code used
            - results: List of formatted web search results

    Examples:
        >>> result = web_search_core('Python documentation')
        >>> print(result['query'])
        'Python documentation'
        >>> print(len(result['results']))
        10

        >>> result = web_search_core(
        ...     'AI tutorials',
        ...     max_results=5,
        ...     region='uk-en',
        ... )

    Note:
        - Uses 'moderate' safe search setting by default.
        - Empty results are not considered errors.
    """
    reg = str(region).strip()
    if not reg:
        raise ValueError('region is required (strict mode)')
    with DDGS() as ddg:
        raw: list[dict[str, str | None]] = list(
            ddg.text(
                query=query,
                max_results=max_results,
                region=reg,
                safesearch='moderate',
            ),
        )

    # Successfully retrieved results - format and return
    return WebSearchResponse(
        query=query,
        region=reg,
        results=_format_results(raw, max_results),
    )

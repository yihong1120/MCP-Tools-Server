from __future__ import annotations

import json
import urllib.request
from typing import Any
from typing import cast
from typing import Literal

from core.common.config import Settings

S = Settings()

HttpService = Literal['default', 'open_meteo', 'stooq']


def _service_timeout_s(service: HttpService) -> float:
    if service == 'open_meteo':
        return float(S.open_meteo_timeout_s)
    if service == 'stooq':
        return float(S.stooq_timeout_s)
    return float(S.http_timeout_s)


def http_text(
    url: str,
    *,
    service: HttpService = 'default',
    timeout: float | None = None,
) -> str | None:
    """Fetch text content from a URL.

    Args:
        url: The URL to fetch.
        service: Named service used to select a per-service timeout.
        timeout: Optional explicit request timeout in seconds. If provided,
            it overrides the per-service/default timeout.

    Returns:
        Decoded text content or None.

    Raises:
        ValueError: If response charset is missing (strict mode).

    Note:
        Uses configured User-Agent and strict charset validation.
    """
    timeout_s = (
        _service_timeout_s(service)
        if timeout is None
        else float(timeout)
    )
    req = urllib.request.Request(
        url, headers={'User-Agent': S.crawl_user_agent},
    )
    # nosec B310: urllib.request is used with controlled inputs and headers
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        data = resp.read()
        charset = resp.headers.get_content_charset()
        if not charset:
            raise ValueError('Missing response charset (strict mode)')
    return data.decode(charset)


def http_json(
    url: str,
    *,
    service: HttpService = 'default',
    timeout: float | None = None,
) -> dict[str, Any] | None:
    """Fetch and parse JSON content from a URL.

    Args:
        url: The URL to fetch.
        timeout: Request timeout in seconds.

    Returns:
        Parsed JSON as dictionary or None if text fetch failed.

    Note:
        Uses http_text() for fetching and standard json.loads() for parsing.
    """
    text = http_text(url, service=service, timeout=timeout)
    if not text:
        return None
    parsed = json.loads(text)
    return cast(dict[str, Any], parsed)

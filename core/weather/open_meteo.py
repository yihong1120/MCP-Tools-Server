from __future__ import annotations

import json
import urllib.parse
import urllib.request
from datetime import datetime
from typing import Any, cast
from zoneinfo import ZoneInfo

from core.common.config import Settings
from schemas.common import GeocodeResult

S = Settings()

GEOCODE_URL = (
    'https://geocoding-api.open-meteo.com/v1/search?'
    'name={q}&count=1&language=en&format=json'
)


def _http_text(url: str, timeout: int = S.http_timeout_s) -> str | None:
    req = urllib.request.Request(url, headers={'User-Agent': S.crawl_user_agent})
    # nosec B310: urllib.request is used with controlled inputs and headers
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = resp.read()
        charset = resp.headers.get_content_charset()
        if not charset:
            raise ValueError('Missing response charset (strict mode)')
    return data.decode(charset)


def _http_json(url: str, timeout: int = S.http_timeout_s) -> dict[str, Any] | None:
    text = _http_text(url, timeout=timeout)
    if not text:
        return None
    parsed = json.loads(text)
    return cast(dict[str, Any], parsed)


def geocode(place: str) -> GeocodeResult | None:
    q = urllib.parse.quote_plus(place or '')
    data = _http_json(GEOCODE_URL.format(q=q))
    results = data.get('results') if data else None
    if not results:
        return None
    r0 = results[0]
    lat = r0.get('latitude')
    lon = r0.get('longitude')
    name = r0.get('name')
    return {'lat': float(lat), 'lon': float(lon), 'name': str(name)}


def now_in_timezone(tz_name: str) -> datetime:
    return datetime.now(ZoneInfo(tz_name))

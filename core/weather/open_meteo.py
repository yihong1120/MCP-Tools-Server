from __future__ import annotations

import urllib.parse
from datetime import datetime
from zoneinfo import ZoneInfo

from core.common.config import Settings
from core.common.http import http_json
from schemas.output.common import GeocodeResult

S = Settings()

GEOCODE_URL = S.open_meteo_geocode_url_template


def geocode(place: str) -> GeocodeResult | None:
    q = urllib.parse.quote_plus(place or '')
    data = http_json(GEOCODE_URL.format(q=q), service='open_meteo')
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

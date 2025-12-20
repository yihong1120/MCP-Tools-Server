from __future__ import annotations

import urllib.parse
from datetime import datetime
from typing import cast
from zoneinfo import ZoneInfo

from core.weather.open_meteo import GEOCODE_URL, geocode, now_in_timezone
from schemas.time import LocalTimeByPlaceResult, LocalTimeResult

WEATHER_DAILY_TZ = (
    'https://api.open-meteo.com/v1/forecast?'
    'latitude={lat}&longitude={lon}&'
    'daily=temperature_2m_max&'
    'timezone=auto&forecast_days=1'
)


def local_time(tz: str) -> LocalTimeResult:
    now = datetime.now(ZoneInfo(tz))
    return {'timezone': tz, 'iso': now.isoformat(), 'unix': int(now.timestamp())}


def local_time_by_place(place: str) -> LocalTimeByPlaceResult:
    loc = geocode(place)
    if not loc:
        raise ValueError(f'Place not found: {place}')

    # Use Open-Meteo forecast endpoint to resolve timezone=auto.
    from core.weather.open_meteo import (  # local import to keep public surface small
        _http_json,
    )

    geocode_url = GEOCODE_URL.format(q=urllib.parse.quote_plus(place or ''))
    tz_url = WEATHER_DAILY_TZ.format(lat=loc['lat'], lon=loc['lon'])
    data = _http_json(tz_url)
    if not data:
        raise ValueError('Timezone resolution API returned no data')

    tz_value = cast(str, data.get('timezone'))
    if not tz_value:
        raise ValueError('Timezone resolution API missing timezone')

    now_local_dt = now_in_timezone(tz_value)
    return {
        'place': loc['name'],
        'coords': {'lat': loc['lat'], 'lon': loc['lon']},
        'timezone': tz_value,
        'now_local': {
            'iso': now_local_dt.isoformat(timespec='minutes'),
            'unix': int(now_local_dt.timestamp()),
        },
        'sources': [
            {'title': 'Open-Meteo Geocoding API', 'url': geocode_url, 'type': 'web'},
            {'title': 'Open-Meteo Forecast (daily)', 'url': tz_url, 'type': 'web'},
            {'title': 'Open-Meteo', 'url': 'https://open-meteo.com/', 'type': 'web'},
        ],
    }

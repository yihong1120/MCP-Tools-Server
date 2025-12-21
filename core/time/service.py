from __future__ import annotations

import urllib.parse
from datetime import datetime
from typing import cast
from zoneinfo import ZoneInfo

from core.common.config import Settings
from core.common.http import http_json
from core.weather.open_meteo import geocode
from core.weather.open_meteo import GEOCODE_URL
from core.weather.open_meteo import now_in_timezone
from schemas.output.time import LocalTimeByPlaceResult
from schemas.output.time import LocalTimeResult

S = Settings()


def local_time(tz: str) -> LocalTimeResult:
    now = datetime.now(ZoneInfo(tz))
    return {
        'timezone': tz,
        'iso': now.isoformat(),
        'unix': int(now.timestamp()),
    }


def local_time_by_place(place: str) -> LocalTimeByPlaceResult:
    loc = geocode(place)
    if not loc:
        raise ValueError(f'Place not found: {place}')

    geocode_url = GEOCODE_URL.format(q=urllib.parse.quote_plus(place or ''))
    tz_url = (
        f"{S.open_meteo_forecast_base_url}"
        f"latitude={loc['lat']}&longitude={loc['lon']}&"
        'daily=temperature_2m_max&'
        'timezone=auto&forecast_days=1'
    )
    data = http_json(tz_url, service='open_meteo')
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
            {
                'title': 'Open-Meteo Geocoding API',
                'url': geocode_url,
                'type': 'web',
            },
            {
                'title': 'Open-Meteo Forecast (daily)',
                'url': tz_url,
                'type': 'web',
            },
            {
                'title': 'Open-Meteo',
                'url': S.open_meteo_home_url,
                'type': 'web',
            },
        ],
    }

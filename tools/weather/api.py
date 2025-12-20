from __future__ import annotations

import urllib.parse
from datetime import datetime
from typing import Any, cast
from zoneinfo import ZoneInfo

from core.weather.open_meteo import GEOCODE_URL, _http_json, geocode, now_in_timezone
from schemas.weather import WeatherCurrent, WeatherDailyResult, WeatherNowResult

WEATHER_NOW_URL = (
    'https://api.open-meteo.com/v1/forecast?'
    'latitude={lat}&longitude={lon}&'
    'current=temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m&'
    'timezone=auto'
)

WEATHER_DAILY_URL = (
    'https://api.open-meteo.com/v1/forecast?'
    'latitude={lat}&longitude={lon}&'
    'daily=temperature_2m_max,temperature_2m_min,precipitation_sum&'
    'timezone=auto&forecast_days={days}'
)


def _parse_local_step_time(
    step_time: str | None,
    tz_name: str | None,
) -> datetime | None:
    if not step_time or not tz_name:
        return None
    dt = datetime.fromisoformat(step_time)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=ZoneInfo(tz_name))
    return dt


def weather_now(place: str) -> WeatherNowResult:
    loc = geocode(place)
    if not loc:
        raise ValueError(f'Place not found: {place}')

    geocode_url = GEOCODE_URL.format(q=urllib.parse.quote_plus(place or ''))
    weather_url = WEATHER_NOW_URL.format(lat=loc['lat'], lon=loc['lon'])

    data = _http_json(weather_url)
    if not data:
        raise ValueError('Weather API returned no data')

    tz_name = cast(str, data.get('timezone'))
    if not tz_name:
        raise ValueError('Weather API missing timezone')

    now_local_dt = now_in_timezone(tz_name)
    step_dt = _parse_local_step_time(
        cast(dict[str, Any], data.get('current', {}) or {}).get('time'),
        tz_name,
    )

    freshness: int | None = None
    if step_dt:
        freshness = int((now_local_dt - step_dt).total_seconds())

    current_any = data.get('current')

    return {
        'place': loc['name'],
        'coords': {'lat': loc['lat'], 'lon': loc['lon']},
        'timezone': tz_name,
        'now_local': {
            'iso': now_local_dt.isoformat(timespec='minutes'),
            'unix': int(now_local_dt.timestamp()),
        },
        'current': cast(WeatherCurrent | None, current_any),
        'step_time_iso': step_dt.isoformat(timespec='minutes') if step_dt else None,
        'freshness_seconds': freshness,
        'sources': [
            {'title': 'Open-Meteo Geocoding API', 'url': geocode_url, 'type': 'web'},
            {
                'title': 'Open-Meteo Forecast (current)',
                'url': weather_url,
                'type': 'web',
            },
            {'title': 'Open-Meteo', 'url': 'https://open-meteo.com/', 'type': 'web'},
        ],
    }


def weather_daily(place: str, days: int = 7) -> WeatherDailyResult:
    loc = geocode(place)
    if not loc:
        raise ValueError(f'Place not found: {place}')

    geocode_url = GEOCODE_URL.format(q=urllib.parse.quote_plus(place or ''))
    daily_url = WEATHER_DAILY_URL.format(lat=loc['lat'], lon=loc['lon'], days=days)

    data = _http_json(daily_url)
    if not data:
        raise ValueError('Weather API returned no data')

    daily_any = data.get('daily')

    return {
        'place': loc['name'],
        'coords': {'lat': loc['lat'], 'lon': loc['lon']},
        'daily': cast(Any, daily_any),
        'sources': [
            {'title': 'Open-Meteo Geocoding API', 'url': geocode_url, 'type': 'web'},
            {'title': 'Open-Meteo Forecast (daily)', 'url': daily_url, 'type': 'web'},
            {'title': 'Open-Meteo', 'url': 'https://open-meteo.com/', 'type': 'web'},
        ],
    }


__all__ = ['weather_now', 'weather_daily']

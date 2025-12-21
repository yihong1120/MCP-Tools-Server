from __future__ import annotations

import urllib.parse
from datetime import datetime
from typing import Any
from typing import cast
from zoneinfo import ZoneInfo

from core.common.config import Settings
from core.common.http import http_json
from core.weather.open_meteo import geocode
from core.weather.open_meteo import GEOCODE_URL
from core.weather.open_meteo import now_in_timezone
from schemas.output.weather import WeatherCurrent
from schemas.output.weather import WeatherDailyResult
from schemas.output.weather import WeatherNowResult

S = Settings()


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
    weather_url = (
        f"{S.open_meteo_forecast_base_url}"
        f"latitude={loc['lat']}&longitude={loc['lon']}&"
        'current=temperature_2m,relative_humidity_2m,apparent_temperature,'
        'weather_code,wind_speed_10m&'
        'timezone=auto'
    )

    data = http_json(weather_url, service='open_meteo')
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
        'step_time_iso': (
            step_dt.isoformat(timespec='minutes')
            if step_dt
            else None
        ),
        'freshness_seconds': freshness,
        'sources': [
            {
                'title': 'Open-Meteo Geocoding API',
                'url': geocode_url,
                'type': 'web',
            },
            {
                'title': 'Open-Meteo Forecast (current)',
                'url': weather_url,
                'type': 'web',
            },
            {
                'title': 'Open-Meteo',
                'url': S.open_meteo_home_url,
                'type': 'web',
            },
        ],
    }


def weather_daily(
    place: str,
    days: int = S.weather_daily_default_days,
) -> WeatherDailyResult:
    loc = geocode(place)
    if not loc:
        raise ValueError(f'Place not found: {place}')

    geocode_url = GEOCODE_URL.format(q=urllib.parse.quote_plus(place or ''))
    daily_url = (
        f"{S.open_meteo_forecast_base_url}"
        f"latitude={loc['lat']}&longitude={loc['lon']}&"
        'daily=temperature_2m_max,temperature_2m_min,precipitation_sum&'
        f"timezone=auto&forecast_days={days}"
    )

    data = http_json(daily_url, service='open_meteo')
    if not data:
        raise ValueError('Weather API returned no data')

    daily_any = data.get('daily')

    return {
        'place': loc['name'],
        'coords': {'lat': loc['lat'], 'lon': loc['lon']},
        'daily': cast(Any, daily_any),
        'sources': [
            {
                'title': 'Open-Meteo Geocoding API',
                'url': geocode_url,
                'type': 'web',
            },
            {
                'title': 'Open-Meteo Forecast (daily)',
                'url': daily_url,
                'type': 'web',
            },
            {
                'title': 'Open-Meteo',
                'url': S.open_meteo_home_url,
                'type': 'web',
            },
        ],
    }


__all__ = ['weather_now', 'weather_daily']

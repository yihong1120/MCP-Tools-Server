from __future__ import annotations

from typing import TypedDict

from schemas.output.common import Coordinates
from schemas.output.common import SourceInfo
from schemas.output.common import TimestampInfo


class WeatherCurrent(TypedDict, total=False):
    """Current weather conditions."""

    temperature_2m: float | int
    relative_humidity_2m: float | int
    apparent_temperature: float | int
    weather_code: int
    wind_speed_10m: float | int
    time: str


class WeatherNowResult(TypedDict, total=False):
    """Result structure for current weather queries."""

    place: str
    coords: Coordinates
    timezone: str | None
    now_local: TimestampInfo | None
    current: WeatherCurrent | None
    step_time_iso: str | None
    freshness_seconds: int | None
    sources: list[SourceInfo]


class DailyForecast(TypedDict, total=False):
    """Daily weather forecast data."""

    time: list[str]
    temperature_2m_max: list[float | int]
    temperature_2m_min: list[float | int]
    precipitation_sum: list[float | int]


class WeatherDailyResult(TypedDict):
    """Result structure for daily weather forecast queries."""

    place: str
    coords: Coordinates
    daily: DailyForecast | None
    sources: list[SourceInfo]


__all__ = [
    'WeatherCurrent',
    'WeatherNowResult',
    'DailyForecast',
    'WeatherDailyResult',
]

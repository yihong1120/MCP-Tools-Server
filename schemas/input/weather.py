from __future__ import annotations

from typing import TypedDict


class WeatherNowParams(TypedDict, total=False):
    """Parameters for retrieving current weather.

    Attributes:
        place: Place name for geocoding and weather lookup.
    """

    place: str


class WeatherDailyParams(TypedDict, total=False):
    """Parameters for retrieving daily weather forecast.

    Attributes:
        place: Place name for geocoding and weather lookup.
        days: Number of forecast days to retrieve.
    """

    place: str
    days: int


__all__ = ['WeatherNowParams', 'WeatherDailyParams']

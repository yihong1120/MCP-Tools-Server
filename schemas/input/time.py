from __future__ import annotations

from typing import TypedDict


class LocalTimeParams(TypedDict, total=False):
    """Parameters for retrieving local time by timezone.

    Attributes:
        timezone: IANA timezone identifier (e.g., 'America/New_York').
    """

    timezone: str


class LocalTimeByPlaceParams(TypedDict, total=False):
    """Parameters for retrieving local time by place name.

    Attributes:
        place: Place name for geocoding and timezone lookup.
    """

    place: str


__all__ = ['LocalTimeParams', 'LocalTimeByPlaceParams']

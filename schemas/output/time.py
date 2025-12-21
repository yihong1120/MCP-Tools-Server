from __future__ import annotations

from typing import TypedDict

from schemas.output.common import Coordinates
from schemas.output.common import SourceInfo
from schemas.output.common import TimestampInfo


class LocalTimeResult(TypedDict):
    """Result structure for local time queries."""

    timezone: str
    iso: str
    unix: int


class LocalTimeByPlaceResult(TypedDict):
    """Result structure for place-based local time queries."""

    place: str
    coords: Coordinates
    timezone: str
    now_local: TimestampInfo
    sources: list[SourceInfo]


__all__ = ['LocalTimeResult', 'LocalTimeByPlaceResult']

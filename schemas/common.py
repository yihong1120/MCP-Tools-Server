from __future__ import annotations

from typing import TypedDict


class Coordinates(TypedDict):
    """Geographic coordinates."""

    lat: float
    lon: float


class TimestampInfo(TypedDict):
    """Timestamp information in multiple formats."""

    iso: str
    unix: int


class SourceInfo(TypedDict):
    """Data source metadata (unified format)."""

    title: str
    url: str
    type: str


class GeocodeResult(TypedDict):
    """Geocoding result for a place name."""

    lat: float
    lon: float
    name: str

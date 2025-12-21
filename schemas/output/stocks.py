from __future__ import annotations

from typing import TypedDict

from schemas.output.common import SourceInfo


class StockQuoteRecord(TypedDict, total=False):
    """Single stock quote record."""

    symbol: str | None
    date: str | None
    time: str | None
    open: float
    high: float
    low: float
    close: float
    volume: int


class StockQuoteResult(TypedDict):
    """Result structure for single stock quote queries."""

    symbol: str
    quote: StockQuoteRecord | None
    sources: list[SourceInfo]


class StockQuotesResult(TypedDict):
    """Result structure for multiple stock quote queries."""

    quotes: list[StockQuoteResult]


__all__ = [
    'StockQuoteRecord',
    'StockQuoteResult',
    'StockQuotesResult',
]

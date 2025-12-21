from __future__ import annotations

from typing import TypedDict


class StockQuoteParams(TypedDict, total=False):
    """Parameters for retrieving a single stock quote.

    Attributes:
        symbol: Stock symbol (e.g., 'AAPL', 'GOOGL').
    """

    symbol: str


class StockQuotesParams(TypedDict, total=False):
    """Parameters for retrieving multiple stock quotes.

    Attributes:
        symbols: List of stock symbols.
    """

    symbols: list[str]


__all__ = ['StockQuoteParams', 'StockQuotesParams']

from __future__ import annotations

from core.common.config import Settings
from core.common.http import http_text
from schemas.output.stocks import StockQuoteRecord
from schemas.output.stocks import StockQuoteResult
from schemas.output.stocks import StockQuotesResult

S = Settings()


def _parse_stooq(csv_text: str) -> StockQuoteRecord | None:
    lines = [line.strip() for line in csv_text.splitlines() if line.strip()]
    if len(lines) < 2:
        return None
    headers = [h.strip().lower() for h in lines[0].split(',')]
    fields = [c.strip() for c in lines[1].split(',')]
    data = dict(zip(headers, fields))
    if data.get('close') in ('N/D', '', None):
        return None
    return {
        'symbol': data.get('symbol'),
        'date': data.get('date'),
        'time': data.get('time'),
        'open': float(data['open']),
        'high': float(data['high']),
        'low': float(data['low']),
        'close': float(data['close']),
        'volume': int(data['volume']),
    }


def stock_quote(symbol: str) -> StockQuoteResult:
    url = S.stooq_csv_url_template.format(sym=symbol.lower())
    text = http_text(url, service='stooq')
    parsed = _parse_stooq(text) if text else None
    return {
        'symbol': symbol.upper(),
        'quote': parsed,
        'sources': [
            {'title': 'Stooq CSV', 'url': url, 'type': 'web'},
            {'title': 'Stooq', 'url': S.stooq_home_url, 'type': 'web'},
        ],
    }


def stock_quotes(symbols: list[str]) -> StockQuotesResult:
    out: list[StockQuoteResult] = []
    for s in symbols:
        out.append(stock_quote(s))
    return {'quotes': out}


__all__ = ['stock_quote', 'stock_quotes']

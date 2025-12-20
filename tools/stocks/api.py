from __future__ import annotations

import urllib.request

from core.common.config import Settings
from schemas.stocks import StockQuoteRecord, StockQuoteResult, StockQuotesResult

S = Settings()

STOOQ_CSV = 'https://stooq.com/q/l/?s={sym}&f=sd2t2ohlcv&h&e=csv'


def _http_text(url: str, timeout: int = S.http_timeout_s) -> str | None:
    req = urllib.request.Request(url, headers={'User-Agent': S.crawl_user_agent})
    # nosec B310: urllib.request is used with controlled inputs and headers
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = resp.read()
        charset = resp.headers.get_content_charset()
        if not charset:
            raise ValueError('Missing response charset (strict mode)')
    return data.decode(charset)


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
    url = STOOQ_CSV.format(sym=symbol.lower())
    text = _http_text(url)
    parsed = _parse_stooq(text) if text else None
    return {
        'symbol': symbol.upper(),
        'quote': parsed,
        'sources': [
            {'title': 'Stooq CSV', 'url': url, 'type': 'web'},
            {'title': 'Stooq', 'url': 'https://stooq.com/', 'type': 'web'},
        ],
    }


def stock_quotes(symbols: list[str]) -> StockQuotesResult:
    out: list[StockQuoteResult] = []
    for s in symbols:
        out.append(stock_quote(s))
    return {'quotes': out}


__all__ = ['stock_quote', 'stock_quotes']

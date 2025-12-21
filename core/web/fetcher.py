from __future__ import annotations

import time
import urllib.request
from typing import cast
from urllib import robotparser
from urllib.parse import urljoin
from urllib.parse import urlparse

from bs4 import BeautifulSoup
from bs4 import Tag

from core.common.cache import LRU
from core.common.config import Settings

S = Settings()

# Simple LRU caches for fetched HTML and parsed results.
# - _html_cache: URL -> (final_url, html)
# - _parse_cache: (mode, URL) -> parsed dict
_html_cache: LRU = LRU(S.cache_max_entries)
_parse_cache: LRU = LRU(S.cache_max_entries)

# Per-host token-bucket rate limiter state:
# mapping host -> (tokens_available, last_refill_time)
_buckets: dict[str, tuple[float, float]] = {}


def _rate_allow(host: str) -> bool:
    """Attempt to consume one token for the given host.

    Implements a simple token-bucket: tokens refill at a constant rate
    up to a configured capacity. Returns True when a token was consumed.

    Args:
        host: Network host (netloc) being requested.

    Returns:
        True if the request is allowed immediately, False otherwise.
    """
    cap = float(S.rate_bucket_capacity)
    refill = float(S.rate_refill_per_sec)
    now = time.time()
    tokens, last = _buckets.get(host, (cap, now))
    # Refill tokens since last check, cap to capacity.
    tokens = min(cap, tokens + (now - last) * refill)
    if tokens >= 1.0:
        # Consume one token and record timestamp.
        _buckets[host] = (tokens - 1.0, now)
        return True
    # Not enough tokens — update timestamp but do not consume.
    _buckets[host] = (tokens, now)
    return False


# robots.txt parser cache (base -> RobotFileParser)
_robot_cache: dict[str, robotparser.RobotFileParser] = {}


def _robots_allowed(url: str) -> bool:
    """Check whether crawling the URL is permitted by robots.txt.

    If robots handling is disabled in settings the function always
    returns True. Parsers are cached per site to avoid repeated requests.

    Args:
        url: The URL to check.

    Returns:
        True if the configured user-agent is allowed to fetch the URL.
    """
    if not S.respect_robots:
        return True

    parsed = urlparse(url)
    base = f"{parsed.scheme}://{parsed.netloc}"

    rp = _robot_cache.get(base)
    if rp is None:
        rp = robotparser.RobotFileParser()
        rp.set_url(urljoin(base, '/robots.txt'))
        rp.read()
        _robot_cache[base] = rp

    return rp.can_fetch(S.crawl_user_agent, url)


def _http_get(
    url: str,
    timeout: int = S.http_timeout_s,
    max_length: int = S.http_max_html,
) -> tuple[str, str]:
    """Fetch a URL and return ``(final_url, html)``.

    The function respects robots.txt, applies per-host rate limiting and
    caches successful responses in an LRU. Returned HTML is truncated to
    ``max_length`` bytes and decoded using the response charset where
    available.

    Args:
        url: The URL to fetch.
        timeout: Socket timeout in seconds.
        max_length: Maximum number of HTML characters to keep.

    Returns:
        A tuple of ``(final_url, html)``.

    Note:
        Exceptions (e.g., HTTP/URL errors or timeouts) are allowed to
        propagate to the caller.
    """
    if not _robots_allowed(url):
        raise PermissionError('Fetching disallowed by robots.txt')

    parsed = urlparse(url)
    host = parsed.netloc

    # Simple backoff if rate limiter denies immediate allowance.
    if not _rate_allow(host):
        # Sleep a small amount proportional to refill rate to allow
        # tokens to refill.
        time.sleep(1.0 / max(0.01, S.rate_refill_per_sec))

    # Serve from cache when available.
    cached = _html_cache.get(url)
    if cached:
        # cached is stored as (final_url, html)
        return cast(tuple[str, str], cached)

    req = urllib.request.Request(
        url,
        headers={'User-Agent': S.crawl_user_agent},
    )
    # Controlled use of urllib: acceptable for simple fetcher
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = resp.read()
        charset = resp.headers.get_content_charset()
        if not charset:
            raise ValueError('Missing response charset (strict mode)')
        final_url = resp.geturl()
    html = data.decode(charset)[:max_length]
    # Cache the successful fetch.
    _html_cache.set(url, (final_url, html))
    return final_url, html


def html_to_text(html: str) -> dict[str, object | None]:
    """Convert HTML into a plain-text summary and a list of links.

    The conversion strips script/style content, normalises whitespace and
    returns a dictionary containing title, text and links.

    Args:
        html: Raw HTML string.

    Returns:
        A dict with keys:
            - 'title' (str|None): Page title when present.
            - 'text'  (str|None): Normalised page text.
            - 'links' (list[dict[str, str]]): Each link has 'href' and 'text'.
    """
    soup = BeautifulSoup(html, 'html.parser')

    # Remove non-content tags that would pollute the text.
    for tag in soup(['script', 'style', 'noscript']):
        tag.decompose()

    title: str | None
    title = (
        soup.title.string.strip()
        if soup.title and soup.title.string
        else None
    )

    links: list[dict[str, str]] = []
    for a in soup.find_all('a', href=True):
        txt = a.get_text(strip=True)
        a_tag = cast(Tag, a)
        href_val = a_tag['href']
        href = href_val.strip() if isinstance(href_val, str) else str(href_val)
        links.append({'href': href, 'text': txt})

    # Ensure sensible line breaks for block elements to improve
    # readability.
    for br in soup.find_all(
        [
            'br',
            'p',
            'div',
            'section',
            'article',
            'li',
            'h1',
            'h2',
            'h3',
            'h4',
            'h5',
        ],
    ):
        br_tag = cast(Tag, br)
        br_tag.append(soup.new_string('\n'))

    raw = soup.get_text(separator=' ', strip=True)
    text = ' '.join(raw.split()) if raw else None

    return {'title': title, 'text': text, 'links': links}


def fetch_html_parsed(url: str) -> dict[str, object | None]:
    """Fetch a page and return a parsed (lightweight) representation.

    The parsed form includes title, normalised text and absolute links.
    Results are cached to avoid repeated work.

    Args:
        url: URL to fetch and parse.

    Returns:
        A dict with keys:
            - 'title' (str|None)
            - 'text'  (str|None)
            - 'links' (list[dict[str, str]])
    """
    cached_obj = _parse_cache.get(('parsed', url))
    cached = cast(dict[str, object | None] | None, cached_obj)
    if cached is not None:
        return cached

    final_url, html = _http_get(url)
    parsed = html_to_text(html)

    out_links: list[dict[str, str]] = []
    for lk in cast(list[dict[str, str]], parsed.get('links') or []):
        abs_href = urljoin(final_url, lk['href'])
        out_links.append({'href': abs_href, 'text': lk['text']})

    result: dict[str, object | None] = {
        'title': parsed['title'],
        'text': parsed['text'],
        'links': out_links,
    }
    _parse_cache.set(('parsed', url), result)
    return result


# --- Readability-style main content extraction ---


def _meta_title(soup: BeautifulSoup) -> str | None:
    """Extract meta title from common metadata fields.

    Checks ``og:title`` and ``name=title`` meta tags.
    """
    og = cast(Tag | None, soup.find('meta', property='og:title'))
    if og and og.get('content'):
        content = og['content']
        return content.strip() if isinstance(content, str) else str(content)
    nm = cast(Tag | None, soup.find('meta', attrs={'name': 'title'}))
    if nm and nm.get('content'):
        content = nm['content']
        return content.strip() if isinstance(content, str) else str(content)
    return None


def _canonical_url(soup: BeautifulSoup, base_url: str) -> str:
    """Return the canonical URL when present, otherwise the base URL."""
    link = cast(Tag | None, soup.find('link', rel='canonical'))
    if link and link.get('href'):
        href_val = link['href']
        href = href_val.strip() if isinstance(href_val, str) else str(href_val)
        return urljoin(base_url, href)
    return base_url


def _readability_pick(soup: BeautifulSoup) -> str | None:
    """Heuristic pick of the page main content.

    This is a pragmatic, non-strict approximation of Readability:
    - prefer article/main sections;
    - ignore nodes with classes commonly used for navigation or sidebars;
    - require at least two sentence-like punctuations and a minimal length.

    Returns:
        The chosen main content text or None if no candidate found.
    """
    candidates: list[tuple[int, str]] = []
    for sel in ('article', 'main', 'section', 'div'):
        for node in soup.find_all(sel):
            node_tag = cast(Tag, node)
            cls = ' '.join(node_tag.get('class') or [])
            skip_classes = (
                'nav',
                'footer',
                'header',
                'sidebar',
                'menu',
                'breadcrumb',
            )
            if any(key in cls.lower() for key in skip_classes):
                continue
            text = ' '.join(
                node.get_text(separator=' ', strip=True).split(),
            )
            enough_punct = sum(ch in text for ch in '.。!！?？') >= 2
            if text and enough_punct and len(text) >= S.readability_min_len:
                candidates.append((len(text), text))

    if not candidates:
        return None
    candidates.sort(key=lambda x: x[0], reverse=True)
    return candidates[0][1]


def fetch_html_readable(url: str) -> dict[str, object | None]:
    """Fetch a page and attempt to extract a readability-style main content.

    The function returns title and main content (when extractable),
    canonical URL, meta title and absolute links. Results are cached.

    Args:
        url: URL to fetch.

    Returns:
        A dict with keys:
            - 'title'     (str|None)
            - 'content'   (str|None)
            - 'canonical' (str)
            - 'meta_title'(str|None)
            - 'links'     (list[dict[str, str]])
    """
    cached_obj = _parse_cache.get(('readable', url))
    cached = cast(dict[str, object | None] | None, cached_obj)
    if cached is not None:
        return cached

    final_url, html = _http_get(url)
    soup = BeautifulSoup(html, 'html.parser')

    for tag in soup(['script', 'style', 'noscript']):
        tag.decompose()

    title = (
        soup.title.string.strip()
        if soup.title and soup.title.string
        else None
    )
    meta_t = _meta_title(soup)
    canon = _canonical_url(soup, final_url)
    main = _readability_pick(soup)

    # Strict mode: do not fall back to plain-text extraction when
    # readability selection fails.

    # Normalise absolute links.
    links: list[dict[str, str]] = []
    for a in soup.find_all('a', href=True):
        txt = a.get_text(strip=True)
        a_tag = cast(Tag, a)
        href_val = a_tag['href']
        href_clean = href_val.strip() if isinstance(href_val, str) \
            else str(href_val)
        href = urljoin(final_url, href_clean)
        links.append({'href': href, 'text': txt})

    result: dict[str, object | None] = {
        'title': title,
        'content': main,
        'canonical': canon,
        'meta_title': meta_t,
        'links': links,
    }
    _parse_cache.set(('readable', url), result)
    return result


# --- Small breadth-first site crawler ---


def _same_domain(u1: str, u2: str) -> bool:
    """Return True when both URLs belong to the same network host."""
    return urlparse(u1).netloc == urlparse(u2).netloc


def crawl_domain(
    seed_url: str,
    max_pages: int = S.crawl_max_pages_default,
    same_domain_only: bool = True,
    readability: bool = True,
) -> list[dict[str, object | None]]:
    """Perform a small site crawl starting from a seed URL.

    The crawler performs a breadth-first traversal and yields up to
    ``max_pages`` page results. When ``readability`` is True a
    readability-style extraction is used, otherwise a lightweight
    parse is returned.

    Args:
        seed_url: Initial URL to start crawling from.
        max_pages: Maximum number of pages to collect.
        same_domain_only: When True only follow links that remain on the
            same host.
        readability: When True use ``fetch_html_readable`` for page extraction.

    Returns:
        A list of page dictionaries. Each page dict contains at least:
            - 'url'  : the source URL (str)
            - other keys as provided by the chosen fetch function
    """
    seen: set[str] = set()
    queue: list[str] = [seed_url]
    pages: list[dict[str, object | None]] = []

    while queue and len(pages) < max_pages:
        url = queue.pop(0)
        if url in seen:
            continue
        seen.add(url)

        if readability:
            rd = fetch_html_readable(url)
            pages.append({'url': url, **rd})
            links = cast(list[dict[str, str]], rd.get('links') or [])
        else:
            parsed = fetch_html_parsed(url)
            pages.append({'url': url, **parsed})
            links = cast(list[dict[str, str]], parsed.get('links') or [])

        # Expand next-layer links with simple filtering rules.
        for lk in links:
            nxt = cast(str, lk.get('href'))
            if not nxt:
                continue
            if nxt.startswith('mailto:') or nxt.startswith('javascript:'):
                continue
            if same_domain_only and not _same_domain(seed_url, nxt):
                continue
            # Enqueue when unseen and keep a modest frontier limit to
            # avoid explosion.
            if nxt not in seen and (len(queue) + len(pages)) < (max_pages * 2):
                queue.append(nxt)

    return pages

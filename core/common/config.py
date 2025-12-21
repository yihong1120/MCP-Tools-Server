from __future__ import annotations

import json
import os
from dataclasses import dataclass
from dataclasses import field

from core.common.env import load_env

load_env()


def _env_str(name: str, default: str) -> str:
    val = os.getenv(name)
    return default if val is None else str(val)


def _env_int(name: str, default: int) -> int:
    val = os.getenv(name)
    if val is None:
        return default
    return int(str(val).strip())


def _env_float(name: str, default: float) -> float:
    val = os.getenv(name)
    if val is None:
        return default
    return float(str(val).strip())


def _env_bool(name: str, default: bool) -> bool:
    val = os.getenv(name)
    if val is None:
        return default
    s = str(val).strip().lower()
    if s in {'1', 'true', 'yes', 'y', 'on'}:
        return True
    if s in {'0', 'false', 'no', 'n', 'off'}:
        return False
    raise ValueError(f"{name} must be a boolean string (got {val!r})")


def _env_json_dict(name: str, default: dict[str, object]) -> dict[str, object]:
    val = os.getenv(name)
    if val is None:
        return dict(default)
    s = str(val).strip()
    if not s:
        return dict(default)
    parsed = json.loads(s)
    if not isinstance(parsed, dict):
        raise ValueError(f"{name} must be a JSON object")

    out: dict[str, object] = {}
    for k, v in parsed.items():
        out[str(k)] = v
    return out


@dataclass(frozen=True)
class Settings:
    """Immutable configuration object for the MCP application.

    This dataclass contains default configuration values for web search,
    retrieval-augmented generation (RAG), LLM runtime options, and the
    web fetcher. The class is intentionally frozen so that configuration
    is effectively read-only at runtime; create a new instance to change
    settings.

    Attributes:
        ddg_region_default: Default region code used for DuckDuckGo web
            search.
        web_timeout_s: Timeout in seconds for web requests initiated by
            the web search component.
        web_max_results: Maximum number of results to request from the
            web search provider for a single query.

        web_tool_max_results_default: Default max_results used by the MCP
            web search tool.
        web_fetch_max_length: Default max_length for fetch_url tool.
        web_fetch_readable_max_length: Default max_length for
            fetch_url_readable tool.
        weather_daily_default_days: Default forecast days used by the
            weather_daily tool.

        chunk_size: Size of text chunks (in characters/tokens depending on
            upstream processing) used when building or querying indices.
        chunk_overlap: Overlap between consecutive chunks to preserve
            context across chunk boundaries.
        top_k: Number of top candidates to fetch per retrieval step. Increased
            to 10 to provide richer context.
        retrieve_multiplier: Multiplier applied to top_k when computing the
            number of retrieval candidates (e.g. top_k * retrieve_multiplier).

        supported_suffixes: File suffixes that will be considered when
            ingesting documents for indexing or retrieval.

        max_context_chars: Maximum number of characters of concatenated
            context to include in a single LLM prompt to avoid overlong
            inputs.

        ollama_base_url: Base URL for Ollama API (local or remote).
        ollama_embed_model: Model name used for embedding requests.
        ollama_llm_model: Model name used for LLM inference requests.
        ollama_request_timeout: Timeout (in seconds) for requests to Ollama.

        llm_options: A dictionary of runtime options passed to local LLM
            runtime components. Keys are option names and values may be
            arbitrary Python objects (numbers, booleans, strings, ...).
            ``object`` is used as the value type to avoid using ``Any``.

        respect_robots: Whether the fetcher should respect robots.txt.
        crawl_user_agent: User-agent string presented when crawling.
        http_timeout_s: Timeout (seconds) for generic HTTP fetches.
        open_meteo_timeout_s: Timeout (seconds) for Open-Meteo requests.
        stooq_timeout_s: Timeout (seconds) for Stooq requests.
        http_max_html: Maximum number of HTML bytes to accept before
            truncating or rejecting.
        cache_max_entries: Maximum number of entries held in the in-memory
            LRU cache.
        rate_bucket_capacity: Capacity for the token bucket used for rate
            limiting (number of tokens).
        rate_refill_per_sec: Rate at which tokens are replenished per second.
        crawl_max_pages_default: Default maximum number of pages to crawl
            for a single seed / domain.
        readability_min_len: Minimum length (characters) of main content
            considered adequate for readability extraction; shorter content
            will fall back to returning the full page text.
    """

    # Web search defaults
    ddg_region_default: str = field(
        default_factory=lambda: _env_str('MCP_DDG_REGION_DEFAULT', 'us-en'),
    )
    web_timeout_s: int = field(
        default_factory=lambda: _env_int('MCP_WEB_TIMEOUT_S', 30),
    )
    web_max_results: int = field(
        default_factory=lambda: _env_int('MCP_WEB_MAX_RESULTS', 10),
    )

    # Tool-level defaults (keep tool UX stable)
    web_tool_max_results_default: int = field(
        default_factory=lambda: _env_int('MCP_WEB_TOOL_MAX_RESULTS', 5),
    )
    web_fetch_max_length: int = field(
        default_factory=lambda: _env_int('MCP_WEB_FETCH_MAX_LENGTH', 10_000),
    )
    web_fetch_readable_max_length: int = field(
        default_factory=lambda: _env_int(
            'MCP_WEB_FETCH_READABLE_MAX_LENGTH',
            20_000,
        ),
    )
    weather_daily_default_days: int = field(
        default_factory=lambda: _env_int('MCP_WEATHER_DAILY_DEFAULT_DAYS', 7),
    )

    # RAG (retrieval-augmented generation) defaults
    chunk_size: int = field(
        default_factory=lambda: _env_int('MCP_CHUNK_SIZE', 600),
    )
    chunk_overlap: int = field(
        default_factory=lambda: _env_int('MCP_CHUNK_OVERLAP', 120),
    )
    top_k: int = field(default_factory=lambda: _env_int('MCP_TOP_K', 10))
    # Number of retrieval candidates = top_k * retrieve_multiplier
    retrieve_multiplier: int = field(
        default_factory=lambda: _env_int('MCP_RETRIEVE_MULTIPLIER', 10),
    )

    # Supported file suffixes for ingestion (tuple is immutable)
    supported_suffixes: tuple[str, ...] = (
        '.txt',
        '.md',
        '.json',
        '.csv',
        '.docx',
        '.pptx',
        '.xlsx',
        '.pdf',
    )

    # Prompt / context control: limit the total characters used in a single
    # prompt to prevent overly-long contexts that may cause LLM timeouts.
    max_context_chars: int = field(
        default_factory=lambda: _env_int('MCP_MAX_CONTEXT_CHARS', 12_000),
    )

    # Ollama (local LLM service) configuration
    ollama_base_url: str = field(
        default_factory=lambda: _env_str(
            'MCP_OLLAMA_BASE_URL',
            'http://localhost:11434',
        ),
    )
    # BGE-M3: improved Chinese terminology understanding
    ollama_embed_model: str = field(
        default_factory=lambda: _env_str('MCP_OLLAMA_EMBED_MODEL', 'bge-m3'),
    )
    ollama_llm_model: str = field(
        default_factory=lambda: _env_str(
            'MCP_OLLAMA_LLM_MODEL',
            'gpt-oss:20b',
        ),
    )
    ollama_request_timeout: float = field(
        default_factory=lambda: _env_float(
            'MCP_OLLAMA_REQUEST_TIMEOUT',
            180.0,
        ),
    )

    # LLM runtime options.
    # Use `object` for value type to avoid importing typing.Any; values
    # are typically numbers, booleans or strings.
    llm_options: dict[str, object] = field(
        default_factory=lambda: _env_json_dict(
            'MCP_LLM_OPTIONS_JSON',
            {
                'temperature': 0.2,
                'num_predict': 1024,
                'repeat_penalty': 1.05,
                'num_ctx': 8192,
            },
        ),
    )

    respect_robots: bool = field(
        default_factory=lambda: _env_bool('MCP_RESPECT_ROBOTS', True),
    )
    crawl_user_agent: str = field(
        default_factory=lambda: _env_str(
            'MCP_CRAWL_USER_AGENT',
            'mcp-app/1.0',
        ),
    )
    http_timeout_s: int = field(
        default_factory=lambda: _env_int('MCP_HTTP_TIMEOUT_S', 20),
    )
    open_meteo_timeout_s: int = field(
        default_factory=lambda: _env_int(
            'MCP_OPEN_METEO_TIMEOUT_S',
            _env_int('MCP_HTTP_TIMEOUT_S', 20),
        ),
    )
    stooq_timeout_s: int = field(
        default_factory=lambda: _env_int(
            'MCP_STOOQ_TIMEOUT_S',
            _env_int('MCP_HTTP_TIMEOUT_S', 20),
        ),
    )
    http_max_html: int = field(
        default_factory=lambda: _env_int('MCP_HTTP_MAX_HTML', 2_000_000),
    )
    cache_max_entries: int = field(
        default_factory=lambda: _env_int('MCP_CACHE_MAX_ENTRIES', 256),
    )
    rate_bucket_capacity: int = field(
        default_factory=lambda: _env_int('MCP_RATE_BUCKET_CAPACITY', 5),
    )
    rate_refill_per_sec: float = field(
        default_factory=lambda: _env_float('MCP_RATE_REFILL_PER_SEC', 1.0),
    )
    crawl_max_pages_default: int = field(
        default_factory=lambda: _env_int('MCP_CRAWL_MAX_PAGES_DEFAULT', 5),
    )
    # minimum main-content length for readability extraction
    readability_min_len: int = field(
        default_factory=lambda: _env_int('MCP_READABILITY_MIN_LEN', 400),
    )

    # External service endpoints
    open_meteo_forecast_base_url: str = field(
        default_factory=lambda: _env_str(
            'MCP_OPEN_METEO_FORECAST_BASE_URL',
            'https://api.open-meteo.com/v1/forecast?',
        ),
    )
    open_meteo_geocode_url_template: str = field(
        default_factory=lambda: _env_str(
            'MCP_OPEN_METEO_GEOCODE_URL_TEMPLATE',
            'https://geocoding-api.open-meteo.com/v1/search?'
            'name={q}&count=1&language=en&format=json',
        ),
    )
    open_meteo_home_url: str = field(
        default_factory=lambda: _env_str(
            'MCP_OPEN_METEO_HOME_URL',
            'https://open-meteo.com/',
        ),
    )
    stooq_csv_url_template: str = field(
        default_factory=lambda: _env_str(
            'MCP_STOOQ_CSV_URL_TEMPLATE',
            'https://stooq.com/q/l/?s={sym}&f=sd2t2ohlcv&h&e=csv',
        ),
    )
    stooq_home_url: str = field(
        default_factory=lambda: _env_str(
            'MCP_STOOQ_HOME_URL',
            'https://stooq.com/',
        ),
    )

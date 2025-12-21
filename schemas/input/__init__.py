"""Input schemas (tool parameters / request payloads).

This package defines structured input parameter schemas for all tools,
providing type safety and documentation for API requests.

Modules:
    common: Shared input parameters (pagination, filtering, user context).
    news: News search parameters.
    web: Web search, fetch, and crawl parameters.
    rag: RAG (document indexing and search) parameters.
    stocks: Stock quote parameters.
    time: Time/timezone lookup parameters.
    weather: Weather forecast parameters.

Usage:
    from schemas.input.rag import AddDocumentParams
    from schemas.input.web import WebSearchParams
"""
from __future__ import annotations

from __future__ import annotations

import logging
import os
import time

from core.rag.user_isolated_rag import AnswerResponse, get_user_isolated_rag
from schemas.rag import RAGAnswer, SearchResult
from tools.rag.helpers import normalize_file_list
from tools.rag.indexing import ensure_user_documents_indexed
from tools.rag.user_context import effective_chat_id, effective_user_id

logger = logging.getLogger(__name__)

# Module-level RAG instance with user isolation support
_rag = get_user_isolated_rag()


def _convert_answer_response(response: AnswerResponse) -> RAGAnswer:
    """Convert internal AnswerResponse to external RAGAnswer schema.

    Converts sources to unified format (title/url/type) compatible with
    database schema and swarm_3agent source extraction.
    """
    # Convert to unified format: title/url/type
    cleaned_sources: list[dict[str, str]] = []
    for r in response.get('results', []):
        # Use 'text' as title, 'source' as url, and 'document' as type
        text = str(r.get('text', ''))
        source_file = str(r.get('source', ''))
        # Truncate long text for title (max 200 chars)
        title = text[:200] + '...' if len(text) > 200 else text
        cleaned_sources.append(
            {
                'title': title,
                # Never leak internal paths; keep only a safe basename.
                'url': os.path.basename(source_file) if source_file else '',
                'type': 'document',
            },
        )

    return RAGAnswer(
        answer=response.get('answer', ''),
        sources=cleaned_sources,
        user_id=response.get('user_id', ''),
        error=str(response.get('error', '')),
    )


def doc_search(
    query: str,
    k: int = 10,
    file_names: list[str] | None = None,
    user_id: str | None = None,
    chat_id: str | None = None,
) -> SearchResult:
    """Search documents with user isolation and automatic context injection.

    Performs vector similarity search across the user's indexed documents.
    Supports both explicit file_names filtering and context-derived document
    scope. Automatically resolves display names to UUID filenames and
    ensures lazy indexing.

    Args:
        query: Search query text.
        k: Number of results to return (default: 10, range: 8-12).
        file_names: Optional list of file names (doc_ids). If not
            provided, automatically retrieved from request context.
        user_id: Optional user identifier (uses context if not provided).
        chat_id: Optional chat identifier (uses context if not provided).

    Returns:
        SearchResult with query, results list, user_id, and scope
        indicator.

    Security Guarantees:
        - Enforced user isolation: only searches user's own uploaded docs
        - Never accesses global docs/ directory
        - Requires valid user_id from any source (explicit, context,
          or message)
    """
    # Strict mode: require explicit user_id/chat_id/file_names (no fallbacks)
    user_id = effective_user_id(user_id)
    chat_id = effective_chat_id(chat_id)

    if not user_id:
        error_msg = '[Security] doc_search requires user_id (no fallbacks)'
        logger.error(error_msg)
        return SearchResult(
            query=query,
            results=[],
            user_id='',
            filtered_by_docs=False,
        )

    if not chat_id:
        error_msg = '[Security] doc_search requires chat_id (no fallbacks)'
        logger.error(error_msg)
        return SearchResult(
            query=query,
            results=[],
            user_id='',
            filtered_by_docs=False,
        )

    # Normalise file_names (trim whitespace, remove empty strings)
    file_names = normalize_file_list(file_names)
    if not file_names:
        error_msg = '[Security] doc_search requires non-empty file_names (no fallbacks)'
        logger.error(error_msg)
        return SearchResult(
            query=query,
            results=[],
            user_id=user_id,
            filtered_by_docs=False,
        )

    logger.info(
        f"[RAG Scope] STRICT_DOCS - Using provided file_names count={len(file_names)}",
    )

    # Auto-index: ensure selected files are indexed
    # (handles post-restart first queries)
    index_summary = ensure_user_documents_indexed(user_id, chat_id, file_names)
    logger.info(f"[doc_search] Index summary: {index_summary}")

    # Note: file_names are original filenames, no UUID conversion needed
    # The index_summary['resolved'] contains filename -> full_path mapping
    # but we still use original filenames for doc_ids in search
    logger.info(f"[doc_search] Using file_names: {file_names}")

    # User-isolated search
    logger.info(
        f"[doc_search] Calling search with user_id={user_id}, chat_id={chat_id}, "
        f"query={query}, top_k={k}, doc_ids={file_names}",
    )
    results = _rag.search_user_documents(
        user_id=user_id,
        chat_id=chat_id,
        query=query,
        top_k=k,
        doc_ids=file_names,
    )
    logger.info(f"[doc_search] Raw results count: {len(results)}")

    # Convert to unified format: title/url/type
    # This makes sources compatible with database schema and swarm_3agent
    cleaned_results: list[dict[str, str | float]] = []
    for r in results:
        text = str(r.get('text', ''))
        source_file = str(r.get('source', ''))
        # Truncate long text for title (max 200 chars)
        title = text[:200] + '...' if len(text) > 200 else text
        cleaned_results.append(
            {
                'title': title,
                # Never leak internal paths; keep only a safe basename.
                'url': os.path.basename(source_file) if source_file else '',
                'type': 'document',
                'score': float(r.get('score', 0.0)),
            },
        )

    logger.info(
        f"[doc_search] Cleaned {len(cleaned_results)} results "
        f"(unified format: title/url/type)",
    )

    return SearchResult(
        query=query,
        results=cleaned_results,
        user_id=user_id,
        filtered_by_docs=True,
    )


def rag_answer(
    question: str,
    k: int = 10,
    file_names: list[str] | None = None,
    user_id: str | None = None,
    chat_id: str | None = None,
) -> RAGAnswer:
    """Answer questions using user-isolated RAG with auto context injection.

    Retrieves relevant document chunks via vector search and generates an
    answer using the configured language model. Supports both explicit
    file_names filtering and context-derived document scope. Automatically
    handles display name resolution and lazy indexing.

    Args:
        question: Question text to answer.
        k: Number of retrieval results (default: 10, range: 8-12).
        file_names: Optional list of file names (doc_ids). If not
            provided, automatically retrieved from request context.
        user_id: Optional user identifier (uses context if not provided).
        chat_id: Optional chat identifier (uses context if not provided).

    Returns:
        RAGAnswer with answer text, source citations, user_id, and
        optional error.

    Security Guarantees:
        - Enforced user isolation: only searches user's own uploaded docs
        - Never accesses global docs/ directory
                - Auto-injection of file_names from context prevents LLM parsing
          errors
        - Requires valid user_id from any source (explicit, context,
          or message)
    """
    start_time = time.time()
    logger.info(f"[RAG-1] rag_answer called - question: {question[:100]}...")

    # Strict mode: require explicit user_id/chat_id/file_names (no fallbacks)
    user_id = effective_user_id(user_id)
    chat_id = effective_chat_id(chat_id)

    if not user_id:
        error_msg = '[Security] rag_answer requires user_id (no fallbacks)'
        logger.error(error_msg)
        return RAGAnswer(
            error=error_msg,
            answer=error_msg,
            sources=[],
            user_id='',
        )

    if not chat_id:
        error_msg = '[Security] rag_answer requires chat_id (no fallbacks)'
        logger.error(error_msg)
        return RAGAnswer(
            error=error_msg,
            answer=error_msg,
            sources=[],
            user_id='',
        )

    logger.info(f"[RAG-2] User ID: {user_id}, Chat ID: {chat_id}")

    # Normalise file_names (trim whitespace, remove empty strings)
    file_names = normalize_file_list(file_names)
    if not file_names:
        error_msg = '[Security] rag_answer requires non-empty file_names (no fallbacks)'
        logger.error(error_msg)
        return RAGAnswer(
            error=error_msg,
            answer=error_msg,
            sources=[],
            user_id=user_id,
        )

    logger.info(
        f"[RAG-3] STRICT_DOCS - Using provided file_names count={len(file_names)}",
    )

    # Auto-index: ensure selected files are indexed
    # (handles post-restart first queries)
    index_summary = ensure_user_documents_indexed(user_id, chat_id, file_names)
    logger.info(f"[RAG-3.4] Index summary: {index_summary}")

    # Note: file_names are original filenames, no UUID conversion needed
    logger.info(f"[RAG-3.5] Using file_names: {file_names}")

    # User-isolated answer generation
    logger.info(
        f"[RAG-4] Calling answer_question with user_id={user_id}, chat_id={chat_id}, "
        f"top_k={k}, doc_ids={file_names}",
    )
    result = _rag.answer_question(
        user_id=user_id,
        chat_id=chat_id,
        question=question,
        top_k=k,
        doc_ids=file_names,
    )

    elapsed = time.time() - start_time
    logger.info(f"[RAG-5] answer_question completed in {elapsed:.2f}s")
    logger.info(
        f"[RAG-5] Result: answer_length={len(result.get('answer', ''))}, "
        f"sources={len(result.get('sources', []))}",
    )

    return _convert_answer_response(result)

from __future__ import annotations

import logging
import tempfile
from pathlib import Path

from core.rag.user_isolated_rag import get_user_isolated_rag
from core.web.fetcher import crawl_domain, fetch_html_readable
from schemas.rag import AddCrawlResult, AddURLResult
from tools.rag.documents import _to_status_info
from tools.rag.user_context import effective_chat_id, effective_user_id

logger = logging.getLogger(__name__)


class _RAGProxy:
    def __getattr__(self, name: str):
        return getattr(get_user_isolated_rag(), name)


# Lazily-initialized RAG instance (prevents import-time DB initialization)
_rag = _RAGProxy()


def add_url(
    url: str,
    user_id: str | None = None,
    chat_id: str | None = None,
) -> AddURLResult:
    """Add a URL to the user's index by extracting and indexing its content.

    Fetches the webpage content using readability extraction, creates a
    temporary text file with the content, and adds it to the user's vector
    database index.

    Args:
        url: URL to fetch and index.
        user_id: Optional user identifier.
        chat_id: Optional chat identifier.

    Returns:
        AddURLResult with success status, doc_id, source URL, user_id,
        and status info.

    Security:
        Enforces user isolation; requires valid user_id from context.
    """
    effective_uid = effective_user_id(user_id)
    effective_cid = effective_chat_id(chat_id)

    if not effective_uid:
        return AddURLResult(error='user_id required', added=False)
    if not effective_cid:
        return AddURLResult(error='chat_id required', added=False)

    # Fetch webpage content using readability extraction
    rd = fetch_html_readable(url)
    content = str(rd.get('content') or '')
    title = str(rd.get('title') or rd.get('meta_title') or url)

    if not content:
        return AddURLResult(error='No content extracted', added=False)

    # Create temporary file with extracted content
    with tempfile.NamedTemporaryFile(
        mode='w',
        suffix='.txt',
        delete=False,
        encoding='utf-8',
    ) as f:
        f.write(f"# {title}\n\n")
        f.write(f"Source: {url}\n\n")
        f.write(content)
        temp_path = Path(f.name)

    # Add to user's index with metadata
    doc_id = _rag.add_user_document(
        user_id=effective_uid,
        chat_id=effective_cid,
        file_path=temp_path,
        metadata={
            'source_url': url,
            'title': title,
        },
    )

    # Clean up temporary file
    temp_path.unlink()

    return AddURLResult(
        added=True,
        doc_id=doc_id,
        source=url,
        user_id=effective_uid,
        status=_to_status_info(_rag.get_status(effective_uid, effective_cid)),
    )


def add_crawl(
    url: str,
    max_pages: int = 5,
    same_domain_only: bool = True,
    user_id: str | None = None,
    chat_id: str | None = None,
) -> AddCrawlResult:
    """Crawl a website and add discovered pages to the user's index.

    Recursively discovers and fetches pages from the specified URL,
    extracting readable content from each page and adding it to the
    user's vector database.

    Args:
        url: Starting URL for the crawl.
        max_pages: Maximum number of pages to crawl (default: 5).
        same_domain_only: If True, only crawl pages from the same domain
            (default: True).
        user_id: Optional user identifier.
        chat_id: Optional chat identifier.

    Returns:
        AddCrawlResult with count of added documents, doc_ids list,
        user_id, and status info.

    Security:
        Enforces user isolation; requires valid user_id from context.

    Note:
        Pages without extractable content are skipped automatically.
    """
    effective_uid = effective_user_id(user_id)
    effective_cid = effective_chat_id(chat_id)

    if not effective_uid:
        return AddCrawlResult(error='user_id required', added_count=0)
    if not effective_cid:
        return AddCrawlResult(error='chat_id required', added_count=0)

    # Crawl domain with readability extraction
    pages = crawl_domain(
        url,
        max_pages=max_pages,
        same_domain_only=same_domain_only,
        readability=True,
    )
    doc_ids: list[str] = []

    for p in pages:
        title = str(
            p.get('title') or p.get('meta_title') or p.get('url', ''),
        )
        content = str(p.get('content') or p.get('text') or '')

        if not content:
            continue

        # Create temporary file with page content
        with tempfile.NamedTemporaryFile(
            mode='w',
            suffix='.txt',
            delete=False,
            encoding='utf-8',
        ) as f:
            f.write(f"# {title}\n\n")
            f.write(f"Source: {p['url']}\n\n")
            f.write(content)
            temp_path = Path(f.name)

        # Add to user's index with metadata
        doc_id = _rag.add_user_document(
            user_id=effective_uid,
            chat_id=effective_cid,
            file_path=temp_path,
            metadata={
                'source_url': str(p.get('url', '')),
                'title': title,
            },
        )

        if doc_id:
            doc_ids.append(doc_id)

        # Clean up temporary file
        temp_path.unlink()

    return AddCrawlResult(
        added_count=len(doc_ids),
        doc_ids=doc_ids,
        user_id=effective_uid,
        status=_to_status_info(_rag.get_status(effective_uid, effective_cid)),
    )

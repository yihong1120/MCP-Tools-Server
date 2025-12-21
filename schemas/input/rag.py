from __future__ import annotations

from typing import TypedDict


class AddDocumentParams(TypedDict, total=False):
    """Parameters for adding a document to RAG index.

    Attributes:
        file_path: Path to the document file.
        user_id: User identifier for isolation.
        chat_id: Chat identifier for context.
    """

    file_path: str
    user_id: str | None
    chat_id: str | None


class AddDirectoryParams(TypedDict, total=False):
    """Parameters for adding multiple documents from a directory.

    Attributes:
        directory_path: Path to the directory containing documents.
        pattern: File pattern to match (e.g., '*.pdf', '*.txt').
        recursive: Whether to search subdirectories.
        user_id: User identifier for isolation.
        chat_id: Chat identifier for context.
    """

    directory_path: str
    pattern: str
    recursive: bool
    user_id: str | None
    chat_id: str | None


class SearchParams(TypedDict, total=False):
    """Parameters for searching documents in RAG index.

    Attributes:
        query: Search query string.
        top_k: Number of top results to return.
        filter_docs: Optional list of document IDs to filter results.
        user_id: User identifier for isolation.
        chat_id: Chat identifier for context.
    """

    query: str
    top_k: int
    filter_docs: list[str] | None
    user_id: str | None
    chat_id: str | None


class RAGAnswerParams(TypedDict, total=False):
    """Parameters for RAG question answering.

    Attributes:
        question: The question to answer.
        top_k: Number of document chunks to consider.
        filter_docs: Optional list of document IDs to filter sources.
        user_id: User identifier for isolation.
        chat_id: Chat identifier for context.
    """

    question: str
    top_k: int
    filter_docs: list[str] | None
    user_id: str | None
    chat_id: str | None


class RemoveDocumentParams(TypedDict, total=False):
    """Parameters for removing a document from RAG index.

    Attributes:
        doc_id: Document identifier to remove.
        user_id: User identifier for isolation.
        chat_id: Chat identifier for context.
    """

    doc_id: str
    user_id: str | None
    chat_id: str | None


class RebuildIndexParams(TypedDict, total=False):
    """Parameters for rebuilding the RAG index.

    Attributes:
        user_id: User identifier for isolation.
        chat_id: Chat identifier for context.
    """

    user_id: str | None
    chat_id: str | None


class AddURLParams(TypedDict, total=False):
    """Parameters for adding a URL to RAG index.

    Attributes:
        url: The URL to fetch and index.
        user_id: User identifier for isolation.
        chat_id: Chat identifier for context.
    """

    url: str
    user_id: str | None
    chat_id: str | None


class AddCrawlParams(TypedDict, total=False):
    """Parameters for crawling and indexing a website.

    Attributes:
        seed_url: The starting URL for the crawl.
        max_pages: Maximum number of pages to crawl and index.
        same_domain_only: Whether to restrict crawling to the same domain.
        user_id: User identifier for isolation.
        chat_id: Chat identifier for context.
    """

    seed_url: str
    max_pages: int
    same_domain_only: bool
    user_id: str | None
    chat_id: str | None


__all__ = [
    'AddDocumentParams',
    'AddDirectoryParams',
    'SearchParams',
    'RAGAnswerParams',
    'RemoveDocumentParams',
    'RebuildIndexParams',
    'AddURLParams',
    'AddCrawlParams',
]

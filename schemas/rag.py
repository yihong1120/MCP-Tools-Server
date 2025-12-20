from __future__ import annotations

from typing import TypedDict


class IndexSummary(TypedDict, total=False):
    """Summary of document indexing operation results.

    Attributes:
        user_id: User identifier.
        added: Number of documents added.
        skipped: Number of documents skipped.
        missing: List of missing file paths.
        resolved: Mapping of filenames to full paths.
    """

    user_id: str
    added: int
    skipped: int
    missing: list[str]
    resolved: dict[str, str]


class DocumentInfo(TypedDict, total=False):
    """Document metadata structure.

    Attributes:
        doc_id: Unique document identifier (filename).
        file_path: Full file path.
        original_name: Original filename.
        uuid_name: Deprecated, kept for compatibility.
        created_at: Timestamp when the document was added.
    """

    doc_id: str
    file_path: str
    original_name: str
    uuid_name: str
    created_at: str


class SearchResult(TypedDict, total=False):
    """Document search result structure.

    Attributes:
        query: The original search query.
        results: List of matching text chunks with scores.
        user_id: User identifier for the search scope.
        filtered_by_docs: Whether results were filtered by document IDs.
    """

    query: str
    results: list[dict[str, str | float]]
    user_id: str
    filtered_by_docs: bool


class RAGAnswer(TypedDict, total=False):
    """RAG answer structure with sources.

    Attributes:
        answer: Generated answer text.
        sources: List of source chunks used (unified format: title/url/type).
        user_id: User identifier for the search scope.
        error: Error message if the operation failed.
    """

    answer: str
    # Format: {"title": str, "url": str, "type": str}
    sources: list[dict[str, str]]
    user_id: str
    error: str


class StatusInfo(TypedDict, total=False):
    """RAG system status information.

    Attributes:
        user_id: User identifier (optional).
        document_count: Number of indexed documents.
        has_index: Whether the index exists.
        error: Error message if status check failed.
    """

    user_id: str | None
    document_count: int
    has_index: bool
    error: str


class AddDocumentResult(TypedDict, total=False):
    """Result of adding a single document.

    Attributes:
        success: Whether the operation succeeded.
        doc_id: Assigned document identifier.
        user_id: User identifier.
        status: Current RAG status.
        error: Error message if the operation failed.
    """

    success: bool
    doc_id: str
    user_id: str
    status: StatusInfo
    error: str


class AddDirectoryResult(TypedDict, total=False):
    """Result of adding documents from a directory.

    Attributes:
        added_count: Number of documents added.
        doc_ids: List of assigned document identifiers.
        user_id: User identifier.
        status: Current RAG status.
        error: Error message if the operation failed.
    """

    added_count: int
    doc_ids: list[str]
    user_id: str
    status: StatusInfo
    error: str


class DocumentListResult(TypedDict, total=False):
    """Result of listing user documents.

    Attributes:
        documents: List of document metadata entries.
        user_id: User identifier.
        error: Error message if the operation failed.
    """

    documents: list[DocumentInfo]
    user_id: str
    error: str


class RemoveDocumentResult(TypedDict, total=False):
    """Result of removing a document.

    Attributes:
        removed: Whether the document was removed.
        user_id: User identifier.
        status: Current RAG status.
        error: Error message if the operation failed.
    """

    removed: bool
    user_id: str
    status: StatusInfo
    error: str


class RebuildIndexResult(TypedDict, total=False):
    """Result of rebuilding the index.

    Attributes:
        rebuilt: Whether the index was rebuilt.
        user_id: User identifier.
        status: Current RAG status.
        readded: Number of documents re-added.
        missing: List of missing file paths.
        error: Error message if the operation failed.
    """

    rebuilt: bool
    user_id: str
    status: StatusInfo
    readded: int
    missing: list[str]
    error: str


class ReindexResult(TypedDict, total=False):
    """Result of reindexing selected documents.

    Attributes:
        success: Whether the operation succeeded.
        user_id: User identifier.
        readded: Number of documents re-added.
        missing: List of missing file paths.
        status: Current RAG status.
        error: Error message if the operation failed.
    """

    success: bool
    user_id: str
    readded: int
    missing: list[str]
    status: StatusInfo
    error: str


class AddURLResult(TypedDict, total=False):
    """Result of adding a URL to the index.

    Attributes:
        added: Whether the URL was added.
        doc_id: Assigned document identifier.
        source: The source URL.
        user_id: User identifier.
        status: Current RAG status.
        error: Error message if the operation failed.
    """

    added: bool
    doc_id: str
    source: str
    user_id: str
    status: StatusInfo
    error: str


class AddCrawlResult(TypedDict, total=False):
    """Result of crawling and indexing a website.

    Attributes:
        added_count: Number of pages added.
        doc_ids: List of assigned document identifiers.
        user_id: User identifier.
        status: Current RAG status.
        error: Error message if the operation failed.
    """

    added_count: int
    doc_ids: list[str]
    user_id: str
    status: StatusInfo
    error: str


class RegistryExport(TypedDict, total=False):
    """Exported registry data.

    Attributes:
        registry: List of document metadata entries.
        user_id: User identifier.
        error: Error message if the operation failed.
    """

    registry: list[DocumentInfo]
    user_id: str
    error: str


class RegistryImport(TypedDict, total=False):
    """Result of importing registry data.

    Attributes:
        imported: Number of entries imported.
        user_id: User identifier.
        error: Error message if the operation failed.
    """

    imported: int
    user_id: str
    error: str

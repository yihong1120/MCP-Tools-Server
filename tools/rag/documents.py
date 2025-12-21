from __future__ import annotations

import logging
from pathlib import Path
from typing import cast

from core.rag.user_isolated_rag import DocumentRecord
from core.rag.user_isolated_rag import get_user_isolated_rag
from core.rag.user_isolated_rag import UserStatus
from schemas.output.rag import AddDirectoryResult
from schemas.output.rag import AddDocumentResult
from schemas.output.rag import DocumentInfo
from schemas.output.rag import DocumentListResult
from schemas.output.rag import RebuildIndexResult
from schemas.output.rag import ReindexResult
from schemas.output.rag import RemoveDocumentResult
from schemas.output.rag import StatusInfo
from tools.rag.indexing import ensure_user_documents_indexed

logger = logging.getLogger(__name__)

# Module-level RAG instance with user isolation support
_rag = get_user_isolated_rag()

# --- Internal helpers -----------------------------------------------------


def _status_info(user_id: str, chat_id: str) -> StatusInfo:
    raw = cast(UserStatus, _rag.get_status(user_id, chat_id))
    return StatusInfo(
        user_id=raw['user_id'],
        document_count=raw['document_count'],
        has_index=raw['has_index'],
    )


def _convert_documents(records: list[DocumentRecord]) -> list[DocumentInfo]:
    """Map internal DocumentRecord list to external DocumentInfo list.

    Internal record fields: doc_id, file_path, original_name, added_at
    External expects: doc_id, file_path, original_name, created_at
    """
    converted: list[DocumentInfo] = []
    for r in records:
        converted.append(
            DocumentInfo(
                doc_id=r.get('doc_id', ''),
                file_path=r.get('file_path', ''),
                original_name=r.get('original_name', ''),
                created_at=r.get('added_at', ''),
            ),
        )
    return converted


def add_document(
    file_path: str,
    user_id: str,
    chat_id: str,
) -> AddDocumentResult:
    """Add a single document to the user's vector database index.

    Accepts file path in multiple formats:
    absolute path or filename.

    Args:
        file_path: File path or filename.
        user_id: Required user identifier.
        chat_id: Required chat identifier.

    Returns:
        AddDocumentResult with success status, doc_id, user_id,
        and normalized status info.

    Raises:
        Exceptions from underlying storage or indexing will propagate
        if failures occur during document addition.
    """
    if not user_id:
        error_msg = '[Security] add_document called without valid user_id'
        logger.error(error_msg)
        return AddDocumentResult(error=error_msg, success=False)

    if not chat_id:
        error_msg = '[Security] add_document called without valid chat_id'
        logger.error(error_msg)
        return AddDocumentResult(error=error_msg, success=False)

    # Strict mode: file_path must exist as provided
    candidate_path = Path(str(file_path))
    if not candidate_path.exists():
        err = f"File not found (strict): {file_path}"
        logger.error(f"[AddDocument] {err}")
        return AddDocumentResult(
            error=err,
            success=False,
            user_id=user_id,
        )

    doc_id = _rag.add_user_document(
        user_id,
        chat_id,
        candidate_path,
    )
    return AddDocumentResult(
        success=True,
        doc_id=doc_id,
        user_id=user_id,
        status=_status_info(user_id, chat_id),
    )


def add_directory(
    path: str,
    user_id: str,
    chat_id: str,
    recursive: bool = True,
) -> AddDirectoryResult:
    """Add all documents from a directory to the user's index.

    Args:
        path: Directory path to index.
        recursive: If True, recursively index subdirectories.
        user_id: Required user identifier.
        chat_id: Required chat identifier.

    Returns:
        AddDirectoryResult with count of added documents and their IDs.
    """
    if not user_id:
        return AddDirectoryResult(error='user_id required', added_count=0)
    if not chat_id:
        return AddDirectoryResult(error='chat_id required', added_count=0)

    base_path = Path(path)
    if not base_path.exists():
        return AddDirectoryResult(error='Directory not found', added_count=0)

    doc_ids: list[str] = []
    pattern = '**/*' if recursive else '*'

    for file_path in base_path.glob(pattern):
        if file_path.is_file():
            doc_id = _rag.add_user_document(
                user_id,
                chat_id,
                file_path,
            )
            doc_ids.append(doc_id)

    return AddDirectoryResult(
        added_count=len(doc_ids),
        doc_ids=doc_ids,
        user_id=user_id,
        status=_status_info(user_id, chat_id),
    )


def list_documents(
    user_id: str,
    chat_id: str,
) -> DocumentListResult:
    """List all documents in the user's index.

    Args:
        user_id: Required user identifier.
        chat_id: Required chat identifier.

    Returns:
        DocumentListResult with list of document metadata.
    """
    if not user_id:
        return DocumentListResult(error='user_id required', documents=[])
    if not chat_id:
        return DocumentListResult(error='chat_id required', documents=[])

    docs = _rag.list_user_documents(user_id, chat_id)
    return DocumentListResult(
        documents=_convert_documents(docs),
        user_id=user_id,
    )


def remove_document(
    doc_id: str,
    user_id: str,
    chat_id: str,
) -> RemoveDocumentResult:
    """Remove a document from the user's index.

    Args:
        doc_id: Document identifier to remove.
        user_id: Required user identifier.
        chat_id: Required chat identifier.

    Returns:
        RemoveDocumentResult indicating success and updated status.
    """
    if not user_id:
        return RemoveDocumentResult(error='user_id required', removed=False)
    if not chat_id:
        return RemoveDocumentResult(error='chat_id required', removed=False)

    success = _rag.remove_user_document(user_id, chat_id, doc_id)
    return RemoveDocumentResult(
        removed=success,
        user_id=user_id,
        status=_status_info(user_id, chat_id),
    )


def rebuild_index(
    user_id: str,
    chat_id: str,
) -> RebuildIndexResult:
    """Rebuild the user's document index from scratch.

    Clears existing index. For user-isolated RAG this removes all
    indexed documents without re-adding them.
    Use rebuild_user_index_preserving_docs to preserve documents.

    Args:
        user_id: Required user identifier.
        chat_id: Required chat identifier.

    Returns:
        RebuildIndexResult with status information.
    """
    if not user_id:
        return RebuildIndexResult(error='user_id required', rebuilt=False)

    if not chat_id:
        return RebuildIndexResult(error='chat_id required', rebuilt=False)

    # For user-isolated RAG, rebuild means clear and re-add
    _rag.clear_user_index(user_id, chat_id)
    return RebuildIndexResult(
        rebuilt=True,
        user_id=user_id,
        status=_status_info(user_id, chat_id),
    )


def rebuild_user_index_preserving_docs(
    user_id: str,
    chat_id: str,
) -> RebuildIndexResult:
    """Clear the user's index and re-add all previously registered documents.

    Useful after improving ingestion (e.g., DOCX table extraction) so content
    is re-parsed with latest logic. Preserves previously indexed documents by
    capturing their paths before clearing.

    Args:
        user_id: Required user identifier.
        chat_id: Required chat identifier.

    Returns:
        RebuildIndexResult with rebuild status, count re-added, missing
        files list, and status info.

    Note:
        Files missing on disk are skipped and listed in the 'missing' field.
    """
    if not user_id:
        return {'error': 'user_id required', 'rebuilt': False}
    if not chat_id:
        return {'error': 'chat_id required', 'rebuilt': False}

    prior_docs = _rag.list_user_documents(user_id, chat_id)
    # Build list of file paths to re-add (strict: no fallback search)
    file_paths: list[Path] = []
    missing: list[str] = []
    for d in prior_docs:
        p = Path(d.get('file_path', ''))
        if p.exists():
            file_paths.append(p)
        else:
            missing.append(str(d.get('doc_id', '')))

    _rag.clear_user_index(user_id, chat_id)
    added = 0
    for p in file_paths:
        _rag.add_user_document(user_id, chat_id, p)
        added += 1

    return RebuildIndexResult(
        rebuilt=True,
        user_id=user_id,
        readded=added,
        missing=missing,
        status=_status_info(user_id, chat_id),
    )


def reindex_selected_documents(
    file_names: list[str],
    user_id: str,
    chat_id: str,
) -> ReindexResult:
    """Re-ingest selected documents while preserving all other indexed ones.

    Captures previously indexed documents, resolves provided file_names to
    paths,
    then clears the index and re-adds the union. Useful for selective
    re-parsing after extraction improvements.

    Args:
        file_names: List of file names to re-index.
        user_id: Required user identifier.
        chat_id: Required chat identifier.

    Returns:
        ReindexResult with success flag, re-added count,
        missing files, and status info.

    Note:
        Files that no longer exist will be skipped and listed in 'missing'.
    """
    if not file_names:
        return {'error': 'file_names required', 'success': False}

    if not user_id:
        return {'error': 'user_id required', 'success': False}
    if not chat_id:
        return {'error': 'chat_id required', 'success': False}

    prior_docs = _rag.list_user_documents(user_id, chat_id)
    prior_paths: dict[str, Path] = {}
    missing: list[str] = []
    for d in prior_docs:
        doc_id = d.get('doc_id')
        if not doc_id:
            continue
        p = Path(d.get('file_path', ''))
        if p.exists():
            prior_paths[doc_id] = p
        else:
            missing.append(str(doc_id))

    # Strict: resolve provided file_names via filename-only resolver
    index_summary = ensure_user_documents_indexed(
        user_id,
        chat_id,
        file_names,
    )
    mapping = index_summary.get('resolved', {}) if index_summary else {}
    selected_paths: dict[str, Path] = {}
    for name in file_names:
        full_path = mapping.get(name)
        if not full_path:
            missing.append(str(name))
            continue
        selected_paths[name] = Path(full_path)

    # Union of prior and selected
    all_paths: dict[str, Path] = dict(prior_paths)
    all_paths.update(selected_paths)

    _rag.clear_user_index(user_id, chat_id)
    added = 0
    for doc_id, path_obj in all_paths.items():
        _rag.add_user_document(user_id, chat_id, path_obj)
        added += 1

    return ReindexResult(
        success=True,
        user_id=user_id,
        readded=added,
        missing=missing,
        status=_status_info(user_id, chat_id),
    )


def rag_status(
    user_id: str,
    chat_id: str,
) -> StatusInfo:
    """Retrieve RAG system status for a specific user.

    Includes document count and whether an index exists.

    Args:
        user_id: Required user identifier.
        chat_id: Required chat identifier.

    Returns:
        StatusInfo with user_id, document_count, has_index, and optional error.

    Security:
        Enforces user isolation; only returns status for the requesting user.
    """
    if not user_id:
        error_msg = (
            '[Security] rag_status called without valid user_id. '
            'Please ensure user_id is passed or context is set.'
        )
        logger.error(error_msg)
        return StatusInfo(
            error=error_msg,
            user_id=user_id,
            document_count=0,
            has_index=False,
        )

    return _status_info(user_id, chat_id)

from __future__ import annotations

import logging
from pathlib import Path

from core.rag.user_isolated_rag import get_user_isolated_rag
from schemas.output.rag import IndexSummary
from tools.rag.file_resolver import resolve_file_names_to_paths
from tools.rag.helpers import normalize_file_list

logger = logging.getLogger(__name__)


class _RAGProxy:
    def __getattr__(self, name: str):
        return getattr(get_user_isolated_rag(), name)


# Lazily-initialized RAG instance (prevents import-time DB initialization)
_rag = _RAGProxy()


def ensure_user_documents_indexed(
    user_id: str,
    chat_id: str,
    file_names: list[str] | None,
) -> IndexSummary:
    """Ensure selected user documents are indexed in the vector database.

    Prevents "No index found for user" warnings after system restarts by
    lazily creating per-user indices and inserting documents on-demand.
    Resolves filenames to full paths via filename-only lookup under the
    chat uploads directory.

    Args:
        user_id: Required user identifier.
        chat_id: Required chat identifier.
        file_names: List of file names (original filenames).

    Returns:
        IndexSummary dict with:
            - user_id: The user identifier
            - added: Count of newly indexed documents
            - skipped: Count of already-indexed documents
            - missing: List of files that couldn't be located
            - resolved: Mapping of filenames to full paths

    Note:
        Strict mode: files must be resolvable via explicit mapping.
    """
    summary: IndexSummary = {
        'user_id': user_id,
        'added': 0,
        'skipped': 0,
        'missing': [],
        'resolved': {},
    }

    # Normalise and validate input
    normalised_file_names = normalize_file_list(file_names)
    logger.info(
        f"[Auto-Index] Input file_names: {file_names} -> "
        f"normalized: {normalised_file_names}",
    )
    if not user_id or not chat_id or not normalised_file_names:
        logger.warning(
            f"[Auto-Index] Skipping - user_id={user_id}, chat_id={chat_id}, "
            f"normalised_file_names={normalised_file_names}",
        )
        return summary

    # Get set of already-indexed document IDs
    existing_docs = {
        doc.get('doc_id') for doc in _rag.list_user_documents(user_id, chat_id)
    }
    logger.info(
        f'[Auto-Index] Existing indexed docs for user {user_id}, '
        f'chat {chat_id}: '
        f"{existing_docs}",
    )

    # Resolve filenames to full paths (filename-only)
    name_to_path = resolve_file_names_to_paths(
        normalised_file_names,
        user_id,
        chat_id,
    )
    summary['resolved'] = name_to_path
    logger.info(f"[Auto-Index] Name resolution mapping: {name_to_path}")

    # Process each file
    for filename in normalised_file_names:
        logger.info(f"[Auto-Index] Processing: {filename}")

        # Get full path from mapping (no fallbacks)
        full_path_str = name_to_path.get(filename)
        file_path = Path(full_path_str) if full_path_str else None

        logger.info(f"[Auto-Index] File lookup result: {file_path}")
        if not file_path or not file_path.exists():
            summary['missing'].append(filename)
            logger.warning(f"[Auto-Index] File not found: {filename}")
            continue

        # Skip if already indexed (use filename as doc_id)
        if filename in existing_docs:
            summary['skipped'] += 1
            logger.info(
                f"[Auto-Index] Already indexed, skipping: {filename}",
            )
            continue

        # Add new document to index
        logger.info(f"[Auto-Index] Adding document to index: {file_path}")
        _rag.add_user_document(user_id, chat_id, file_path)
        summary['added'] += 1
        existing_docs.add(filename)

    # Log indexing results
    if summary['added'] or summary['missing']:
        logger.info(
            f"[Auto-Index] user={user_id} chat={chat_id} "
            f"added={summary['added']} skipped={summary['skipped']} "
            f"missing={len(summary['missing'])} resolved={len(name_to_path)}",
        )
        if summary['missing']:
            logger.warning(
                f"[Auto-Index] Missing files: {summary['missing']}",
            )

    return summary

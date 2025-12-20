from __future__ import annotations

from core.rag.user_isolated_rag import get_user_isolated_rag
from schemas.rag import RegistryExport, RegistryImport
from tools.rag.documents import _convert_documents

# Module-level RAG instance with user isolation support
_rag = get_user_isolated_rag()


def export_registry_for_user(user_id: str, chat_id: str) -> RegistryExport:
    """Export the document registry for a given user_id and chat_id.

    This keeps mcp_app self-contained and avoids relying on any
    out-of-process context injection.
    """
    if not user_id:
        return RegistryExport(error='user_id required', registry=[])
    if not chat_id:
        return RegistryExport(error='chat_id required', registry=[])

    docs = _rag.list_user_documents(user_id, chat_id)
    return RegistryExport(registry=_convert_documents(docs), user_id=user_id)


def import_registry_for_user(
    user_id: str,
    registry: list[dict[str, str]],
) -> RegistryImport:
    """Import a registry for a given user_id (currently not implemented)."""
    if not user_id:
        return RegistryImport(error='user_id required', imported=0)

    # NOTE: Requires reimplementation for user-isolated RAG architecture
    return RegistryImport(
        error='Not implemented for user-isolated RAG',
        imported=0,
        user_id=user_id,
    )

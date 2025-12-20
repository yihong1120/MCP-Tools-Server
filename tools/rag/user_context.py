from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


def _is_blank(value: str | None) -> bool:
    return value is None or not str(value).strip()


def effective_user_id(
    explicit_user_id: str | None,
) -> str | None:
    """Return user_id only when explicitly provided.

    This repo runs in strict mode: user_id must be passed explicitly.
    """
    if _is_blank(explicit_user_id):
        logger.error('[UserID-Missing] user_id is required (no fallbacks)')
        return None
    return str(explicit_user_id).strip()


def effective_chat_id(
    explicit_chat_id: str | None = None,
) -> str | None:
    """Return chat_id only when explicitly provided.

    This repo runs in strict mode: chat_id must be passed explicitly.
    """
    if _is_blank(explicit_chat_id):
        logger.error('[ChatID-Missing] chat_id is required (no fallbacks)')
        return None
    return str(explicit_chat_id).strip()

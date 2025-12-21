from __future__ import annotations

import logging
from pathlib import Path

from settings import DOCUMENTS_DIR

logger = logging.getLogger(__name__)


def resolve_file_names_to_paths(
    file_names: list[str],
    user_id: str,
    chat_id: str,
) -> dict[str, str]:
    """Resolve filenames to full paths using filename-only lookup.

    This resolver is intentionally strict: it only checks the expected
    chat upload directory and only returns entries that exist on disk.

    Args:
        file_names: List of filenames to resolve.
        user_id: Unused (kept for API compatibility).
        chat_id: Required chat identifier (used to scope the directory).

    Returns:
        Mapping dictionary from filename -> full file path.
    """
    _ = user_id

    if not file_names or not chat_id:
        if not chat_id:
            logger.warning(
                '[FileResolver] chat_id is required for filename-only '
                'resolution',
            )
        return {}

    chat_dir = Path(DOCUMENTS_DIR) / f"chat_{chat_id}"
    mapping: dict[str, str] = {}

    for filename in file_names:
        candidate = chat_dir / Path(filename).name
        if candidate.exists():
            mapping[Path(filename).name] = str(candidate)

    logger.info(
        f'[FileResolver] Resolved {len(mapping)}/{len(file_names)} files '
        f'(filename-only)',
    )
    return mapping

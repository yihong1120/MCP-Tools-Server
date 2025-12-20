from __future__ import annotations

from pathlib import Path


def normalize_file_list(file_names: list[str] | None) -> list[str] | None:
    """Normalise file identifier list by trimming whitespace and removing
    empty entries.

    Preserves None input to maintain semantic difference between
    "no restriction" (None) and "empty restriction" (empty list).

    Args:
        file_names: List of file names (or name-like identifiers) or None.

    Returns:
        Normalised list with trimmed, non-empty strings, or None if input
        was None.

    Example:
        >>> normalize_file_list([" file1.docx ", "", "  ", "file2.pdf"])
        ['file1.docx', 'file2.pdf']
        >>> normalize_file_list(None)
        None
    """
    if file_names is None:
        return None

    normalised: list[str] = []
    for name in file_names:
        if name is None:
            continue
        trimmed = str(name).strip()
        if not trimmed:
            continue

        # Clients may pass file identifiers that contain path segments
        # (e.g. "{user_id}/{chat_id}/{filename}"). For indexing and DB
        # lookup we always operate on the original filename.
        base_name = Path(trimmed).name
        if base_name:
            normalised.append(base_name)
    return normalised


def basename(filepath: str) -> str:
    """Extract filename component from a file path.

    Args:
        filepath: Full or partial file path.

    Returns:
        Filename without directory components.

    Example:
        >>> basename("/path/to/file.docx")
        'file.docx'
        >>> basename("file.docx")
        'file.docx'
    """
    return Path(filepath).name

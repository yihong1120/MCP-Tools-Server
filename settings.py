"""settings.py

Self-contained configuration for the MCP tools server.

Design constraints:
- Must not import from the main repo (auth/services/shared/config/etc).
- Configuration is read from environment variables only.

Prefer setting MCP_* variables to avoid clashes when embedding.
"""

from __future__ import annotations

import os
from pathlib import Path

from core.common.env import load_env

load_env()


def _env(name: str, default: str) -> str:
    return os.getenv(name, default)


def _default_upload_dir() -> str:
    # Default to ./uploads relative to process cwd.
    return str(Path.cwd() / 'uploads')


DATABASE_URL: str = _env(
    'MCP_DATABASE_URL',
    _env(
        'DATABASE_URL',
        'sqlite+aiosqlite:///./app.db',
    ),
)
DOCUMENTS_DIR: str = _env(
    'MCP_DOCUMENTS_DIR',
    _env(
        'DOCUMENTS_DIR',
        _default_upload_dir(),
    ),
)
UPLOAD_DIR: str = _env(
    'MCP_UPLOAD_DIR',
    _env(
        'UPLOAD_DIR',
        _default_upload_dir(),
    ),
)


def get_sync_database_url() -> str:
    """Return a SQLAlchemy sync URL derived from DATABASE_URL.

    The main app commonly uses async URLs (asyncmy/aiosqlite). Some helper
    code in this repo intentionally uses a sync engine to avoid event-loop
    conflicts in tool execution.
    """

    async_url = DATABASE_URL
    return async_url.replace('mysql+asyncmy', 'mysql+pymysql').replace(
        'sqlite+aiosqlite',
        'sqlite',
    )

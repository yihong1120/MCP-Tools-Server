from __future__ import annotations

from pathlib import Path

from dotenv import load_dotenv


def load_env() -> None:
    """Load environment variables from a local `.env` if present.

    This is intentionally invoked by entrypoints (e.g. `server.py`,
    `settings.py`)
    to avoid side effects at import time in library-style modules.
    """
    load_dotenv(dotenv_path=Path.cwd() / '.env', override=False)

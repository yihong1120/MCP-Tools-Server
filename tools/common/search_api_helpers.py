from __future__ import annotations

from typing import cast

from schemas.output.common import SourceInfo
from schemas.output.common import TitleUrlItem


def sources_from_title_url_items(
    items: list[TitleUrlItem],
    source_type: str,
) -> list[SourceInfo]:
    return [
        {
            'title': cast(str, item.get('title') or ''),
            'url': cast(str, item.get('url') or ''),
            'type': source_type,
        }
        for item in items
    ]


def maybe_set_error(
    out: dict[str, object],
    core_res: dict[str, object],
) -> None:
    err = cast(str | None, core_res.get('error'))
    if err:
        out['error'] = err

from __future__ import annotations

from typing import TypedDict, cast


class TitleUrlItem(TypedDict, total=False):
    title: str
    url: str | None


def sources_from_title_url_items(
    items: list[dict[str, object]],
    source_type: str,
) -> list[dict[str, str]]:
    return [
        {
            'title': cast(str, item.get('title') or ''),
            'url': cast(str, item.get('url') or ''),
            'type': source_type,
        }
        for item in items
    ]


def maybe_set_error(out: dict[str, object], core_res: dict[str, object]) -> None:
    err = cast(str | None, core_res.get('error'))
    if err:
        out['error'] = err

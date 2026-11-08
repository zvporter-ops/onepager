"""Render a document, refusing to leave behind anything that cannot be stood behind."""
from __future__ import annotations

from pathlib import Path

from . import pages


class RefusedToBuild(RuntimeError):
    """The document was rejected; nothing usable is left on disk."""


def render_onepage(story, path, page=pages.PAGE, marg=pages.MARG,
                   max_pages: int = 1, delete_on_refusal: bool = True):
    """Write *story* to *path* and return ``(pages, bytes)``.

    Raises :class:`RefusedToBuild` when the file is not a valid PDF or when it runs
    past *max_pages*. A rejected draft is deleted, so a bad page cannot be sent by
    accident.
    """
    path = Path(path)
    measured = pages.write(story, path, page, marg)
    raw = path.read_bytes() if path.is_file() else b""

    if not raw.startswith(b"%PDF-"):
        if delete_on_refusal:
            path.unlink(missing_ok=True)
        raise RefusedToBuild(f"{path.name} did not produce a valid PDF header")

    if measured != max_pages:
        over, used, avail, _ = pages.overflow(story, page, marg)
        if delete_on_refusal:
            path.unlink(missing_ok=True)
        raise RefusedToBuild(
            f"{path.name} rendered {measured} pages (used {used:.0f}pt vs {avail:.0f}pt "
            f"frame, over {over:+.0f}pt) — trim the copy")
    return measured, len(raw)

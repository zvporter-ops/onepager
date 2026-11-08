"""Measure a document instead of guessing at it.

Three traps live in this file's history, each of which produced a confident green
over a wrong state:

  * ``canvas.getPageNumber()`` is not a page counter. Measured: it returns 2 for a
    one-page document and 2 for a three-page one.
  * ``/Count`` is not a page count. A font-descriptor ``Widths`` array also carries
    ``/Count``, and a ``/Count 35`` once read as thirty-five pages.
  * wrapping flowables at a hand-typed width is not a fit test. The story has to be
    laid out into the frame the renderer will actually use.

So: pages are counted by ``/Type/Page`` objects in the emitted bytes, and fit is
measured through reportlab's own ``Frame`` at the template's real margins. Both are
calibrated against documents whose page count is known by construction before any
refusal is allowed to rest on them.
"""
from __future__ import annotations

import re
import shutil
import tempfile
from pathlib import Path

from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import Frame, PageBreak, Paragraph, SimpleDocTemplate

PAGE = (8.5 * inch, 11 * inch)
MARG = dict(leftMargin=0.72 * inch, rightMargin=0.72 * inch,
            topMargin=0.58 * inch, bottomMargin=0.55 * inch)

#: /Type/Page objects only. The negative lookahead excludes the /Type /Pages tree
#: node, and /Count is never consulted.
_PAGE_OBJECT = re.compile(rb"/Type\s*/Page(?![A-Za-z])")


def count_pages(pdf: bytes | str) -> int:
    """Structural page count from the emitted bytes."""
    if isinstance(pdf, str):
        pdf = pdf.encode("latin-1", "ignore")
    return len(_PAGE_OBJECT.findall(pdf))


def write(story, path, page=PAGE, marg=MARG) -> int:
    """Build *story* to *path* and return the true page count of what landed there."""
    doc = SimpleDocTemplate(filename=str(path), pagesize=page, **marg)
    doc.multiBuild(list(story), maxPasses=1)
    return count_pages(Path(path).read_bytes())


def overflow(story, page=PAGE, marg=MARG) -> tuple[float, float, float, float]:
    """How far *story* exceeds one frame, in points, through the renderer's own layout.

    Returns ``(over, used, avail, frame_width)``. Positive ``over`` means it does not
    fit one page; that is the number a trim has to close.
    """
    width = page[0] - marg["leftMargin"] - marg["rightMargin"]
    height = page[1] - marg["topMargin"] - marg["bottomMargin"]
    frame = Frame(marg["leftMargin"], marg["bottomMargin"], width, height)
    # Frame exposes its drawable area as private attributes; fall back to the same
    # arithmetic reportlab does internally if a version stops exposing them.
    avail = getattr(frame, "_aH", None)
    frame_width = getattr(frame, "_aW", None)
    if avail is None:
        avail = height - getattr(frame, "_topPadding", 6) - getattr(frame, "_bottomPadding", 6)
    if frame_width is None:
        frame_width = width - getattr(frame, "_leftPadding", 6) - getattr(frame, "_rightPadding", 6)
    used = 0.0
    for flowable in story:
        if not hasattr(flowable, "wrap"):
            continue
        _, flowable_height = flowable.wrap(frame_width, avail)
        used += (flowable_height
                 + getattr(flowable, "getSpaceBefore", lambda: 0)()
                 + getattr(flowable, "getSpaceAfter", lambda: 0)())
    return used - avail, used, avail, frame_width


def calibrate(page_counts=(1, 2, 3, 9), page=PAGE, marg=MARG) -> bool:
    """Prove the counter against documents built to a known page count.

    A refusal that rests on ``count_pages`` is only worth something if the counter
    has been shown to be exact on forced ``PageBreak`` fixtures.
    """
    style = ParagraphStyle("calibration", fontName="Helvetica", fontSize=9, leading=11)
    workdir = Path(tempfile.mkdtemp(prefix="onepager-calibrate-"))
    target = workdir / "c.pdf"
    good = True
    try:
        for expected in page_counts:
            story = []
            for index in range(expected):
                story.append(Paragraph(f"page {index}. " + "words " * 60, style))
                story.append(PageBreak())
            measured = write(story, target, page, marg)
            if measured != expected:
                good = False
                print(f"  calibration BROKEN at {expected}: counter said {measured}")
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
    return good

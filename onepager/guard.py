"""Gates that stop a document being built when it cannot be stood behind.

Three failure modes this module exists to prevent, all of them found the hard way:

1. **Vacuous green.** An empty extraction contains no banned words, so a forbidden-
   claim sweep over nothing reports a clean bill. ``sweep`` therefore refuses to
   judge text shorter than a floor, instead of passing it.
2. **Invisible text.** ``Table._cellvalues`` is a *flat* list, not a matrix; two
   separate implementations walked it as rows and never examined the cells where the
   load-bearing numbers lived. ``authored_text`` is the single collector, and it
   descends.
3. **A figure carried from memory.** Numbers are re-found in the source bytes at
   build time; ``require`` fails the build when one no longer re-finds.
"""
from __future__ import annotations

import re


class BannedClaim(RuntimeError):
    """Text contains a claim that must never leave the vault."""

    def __init__(self, pattern: str, reason: str):
        self.pattern = pattern
        self.reason = reason
        super().__init__(f"forbidden claim present — {reason} (pattern {pattern!r})")


class VacuousCheckError(RuntimeError):
    """There was too little text to judge, so the check cannot pass."""


class MissingFigure(RuntimeError):
    """A load-bearing figure or phrase vanished from the copy."""

    def __init__(self, missing):
        self.missing = list(missing)
        super().__init__("missing load-bearing items: " + ", ".join(map(str, self.missing)))


def authored_text(flowables) -> str:
    """Every piece of text the document will render, table cells included.

    ``Table._cellvalues`` is flat: a collector that assumes a matrix silently skips
    every cell. Cells are therefore flattened explicitly, whatever their nesting.
    """
    parts: list[str] = []
    for flowable in flowables:
        text = getattr(flowable, "text", None)
        if text is not None:
            parts.append(text)
        cells = getattr(flowable, "_cellvalues", None) or []
        for cell in cells:
            for item in (cell if isinstance(cell, (list, tuple)) else [cell]):
                cell_text = getattr(item, "text", None)
                if cell_text is not None:
                    parts.append(cell_text)
    return " ".join(parts)


def strip_tags(text: str) -> str:
    return re.sub(r"<[^>]+>", "", text)


def sweep(text: str, forbidden, min_chars: int = 400) -> None:
    """Raise :class:`BannedClaim` if *text* carries a banned claim.

    *forbidden* is an iterable of ``(pattern, reason)`` pairs. The ``min_chars``
    floor makes "nothing to check" impossible to mistake for "nothing wrong".
    """
    plain = strip_tags(text)
    if len(plain.strip()) < min_chars:
        raise VacuousCheckError(
            f"only {len(plain.strip())} characters of text to check; a sweep over an "
            f"empty extraction would pass every forbidden-word test for free")
    for pattern, reason in forbidden:
        if re.search(pattern, plain, re.I):
            raise BannedClaim(pattern, reason)


def require(text: str, needles, min_chars: int = 400) -> None:
    """Raise :class:`MissingFigure` if any load-bearing item is absent from *text*."""
    plain = strip_tags(text)
    if len(plain.strip()) < min_chars:
        raise VacuousCheckError(
            f"only {len(plain.strip())} characters of text to check; presence cannot be "
            f"asserted over an empty document")
    lowered = plain.lower()
    missing = [needle for needle in needles if str(needle).lower() not in lowered]
    if missing:
        raise MissingFigure(missing)


def agreement(source_text: str, segments, stride: int | None = None,
              probe_len: int = 70, min_probe_chars: int = 24,
              min_tried: int = 10, min_ratio: float = 0.90) -> float:
    """Fraction of sampled record segments whose words appear in the source.

    This is the cross-source check that means something. Comparing unit *counts*
    (turns against segments) does not: a turn and a segment are different units, so
    any tolerance between them is a made-up constant. Textual agreement is not.

    A record describing a different session scores near zero; a real one scores near
    one. Raises :class:`VacuousCheckError` when too few segments are comparable.
    """
    normalised = re.sub(r"\s+", " ", source_text)
    texts = [re.sub(r"\s+", " ", (s.get("text") or "") if isinstance(s, dict) else str(s))
             for s in segments]
    if stride is None:
        stride = max(1, len(texts) // 40)
    hits = tried = 0
    for text in texts[::stride]:
        probe = text[:probe_len].strip()
        if len(probe) < min_probe_chars:
            continue
        tried += 1
        if probe in normalised:
            hits += 1
    if tried < min_tried:
        raise VacuousCheckError(
            f"too few comparable segments to verify the record ({tried}); "
            f"at least {min_tried} are needed")
    ratio = hits / tried
    if ratio < min_ratio:
        raise AgreementFailure(ratio, hits, tried, min_ratio)
    return round(ratio, 3)


class AgreementFailure(RuntimeError):
    """The record does not match the source it claims to describe."""

    def __init__(self, ratio, hits, tried, threshold):
        self.ratio, self.hits, self.tried = ratio, hits, tried
        super().__init__(
            f"the record matches the source on only {ratio:.0%} of sampled segments "
            f"({hits}/{tried}); threshold is {threshold:.0%}")

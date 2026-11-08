# Traps

Each entry is a failure that produced a confident green over a wrong state. They are
kept because the code that prevents them looks like over-engineering until you have
been bitten by one.

## Page counting

| Attempt | Result |
|---|---|
| `canvas.getPageNumber()` | Returns `2` for a one-page document and `2` for a three-page one. Not a counter. |
| `/Count` in the bytes | A font-descriptor `Widths` array also carries `/Count`; a `/Count 35` read as thirty-five pages. |
| `/Type/Page` objects | Exact at 1, 2, 3 and 9 pages against forced-break fixtures. This is what `count_pages` uses. |

The lookahead `(?![A-Za-z])` matters: without it, `/Type /Pages` (the tree node) and
`/Type /PageMode` are counted as pages.

## Fit

Wrapping flowables at a hand-typed width under-measures, because the renderer wraps
inside a frame with its own padding. `overflow()` builds the same `Frame` the template
will use and measures through it, returning `(over, used, avail, frame_width)`. With
0.72in margins the margin-derived width is 7.06in; the drawable width inside the frame
is 6.89in, because the frame subtracts 6pt padding either side. A fit test written
against 7.06in is measuring a frame that does not exist.

A real overflow fixture is *many ordinary paragraphs whose sum exceeds the frame*, not
one oversized paragraph. One flowable taller than the frame raises `LayoutError` and
tests the exception path instead of the page-count gate.

## Text truth

- **PDF bytes cannot be trusted for text.** Regex over `(...) Tj`, then FlateDecode
  streams, then zlib: all returned empty. An empty string contains no banned words, so
  the sweep passed on a document it never saw.
- **`Table._cellvalues` is flat.** Two implementations walked it as rows and skipped
  every cell — including the table where the fee and the exclusions lived. One
  collector, descending explicitly, is the fix.
- **A check over nothing is not a check.** Every gate refuses text below a character
  floor rather than passing it. `sweep("")` raises `VacuousCheckError`; it does not
  return clean.

## Unit counts

Comparing turns against segments with a tolerance is unsound by premise: they are
different units, and on one real capture they sat 44% apart (434 turn headers against
302 segments). Any tolerance is a made-up constant that a legitimately longer or
shorter session trips. Textual agreement — do the record's own sentences appear in the
source — is the comparison that means something.

## Refusing

A rejected draft is deleted from disk, not left next to the good one. A document that
was refused but still exists is a document that can be sent by mistake.

Refusal messages carry the cause and the number: `rendered 2 pages (used 640pt vs
580pt frame, over +60pt) — trim the copy`. A bare exit code is not a diagnosis.

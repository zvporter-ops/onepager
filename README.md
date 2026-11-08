# onepager

Build PDF documents that **refuse to exist** unless they fit one page and contain
nothing you have banned.

The value here is not PDF generation — reportlab does that. It is the four gates
that stop a document being built when it cannot be stood behind, each of which
exists because the naive version produced a confident green over a wrong state.

## The four traps

**1. `canvas.getPageNumber()` is not a page counter.** Measured: it returns `2` for a
one-page document and `2` for a three-page one. A one-page guarantee resting on it
is a guarantee in name only.

**2. `/Count` is not a page count.** A font-descriptor `Widths` array also carries
`/Count`; a `/Count 35` was once read as thirty-five pages.

**3. Wrapping flowables at a hand-typed width is not a fit test.** The story has to
be laid out through the layout engine that will actually render it, at the actual
template margins.

**4. An empty extraction passes every forbidden-word test for free.** If text
extraction returns nothing, a banned-claim sweep over it reports a clean bill it has
not earned. Every gate here refuses to judge text below a floor, rather than passing
it.

`onepager.pages.count_pages` counts `/Type/Page` objects in the emitted bytes, with a
negative lookahead that excludes the `/Type /Pages` tree node and never consults
`/Count`. `calibrate()` proves the counter against documents built to a known page
count (forced `PageBreak` fixtures at 1, 2, 3 and 9 pages) before any refusal is
allowed to rest on it.

## Install

```bash
python -m pip install -e .
```

Requires `reportlab`.

## Use

```bash
# prove the page counter before trusting it
onepager calibrate

# structural page count of any PDF
onepager pages --pdf out/brief.pdf

# build a guarded one-pager from a JSON spec
onepager build --spec examples/brief.json --out out/brief.pdf
```

`build` refuses — printing `REFUSING TO BUILD · <reason>` and exiting `1` — when:

- the copy contains a banned claim;
- a required figure or phrase is missing;
- the text is too short to judge;
- the rendered file is not a valid PDF;
- the document runs past `--max-pages` (default 1), in which case the rejected draft
  is **deleted** so a bad page cannot be sent by accident.

## Spec format

```json
{
  "title": "...", "subtitle": "...", "footer": "...",
  "sections": [
    {"heading": "...",
     "lead": ["larger opening paragraph"],
     "paragraphs": ["..."],
     "bullets": ["..."],
     "table": {"header": ["Item", "Value"], "rows": [["a", "b"]]}}
  ],
  "banned":   [{"pattern": "guaranteed\\s+delivery", "reason": "no source supports it"}],
  "required": ["six weeks", "rate limits"]
}
```

## The collector

`sweep` and `require` operate on `authored_text(story)`, which walks the flowables
the document will render — **including table cells**. `Table._cellvalues` is a flat
list, not a matrix; two separate implementations walked it as rows and never examined
the cells where the load-bearing numbers lived, while the sweep reported clean. There
is exactly one collector so that cannot happen twice.

Because PDF text extraction is unreliable (regex over `(...) Tj`, then FlateDecode
streams, then zlib — all came back empty), text truth is asserted on the flowables
before encoding, never on the bytes.

## Cross-source agreement

`guard.agreement(source_text, segments)` samples record segments and measures how many
of their opening words appear in the source. A record describing a different session
scores near zero; a real one scores near one. This replaces the tempting
unit-count comparison (turns against segments), which is unsound: a turn and a segment
are different units, so any tolerance between them is a made-up constant.

## Tests

```bash
python -m unittest discover -s tests -v   # 45 tests
```

Coverage: page-counter calibration at 1/2/3/9 pages, the `/Count` and `/Type /Pages`
traps, fit measurement through the real frame, refusal and draft deletion, the
table-cell collector, the vacuous-green guard, the re-find gate, agreement scoring,
and the CLI's exit codes.

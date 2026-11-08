"""Turn a JSON spec into a reportlab story, with the typography kept in one place."""
from __future__ import annotations

from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, Spacer, Table, TableStyle

#: Tuned for a dense single page: 8.3pt body, tight leading, one accent colour.
DEFAULT_STYLES = {
    "title": dict(fontName="Helvetica-Bold", fontSize=15.5, leading=18),
    "subtitle": dict(fontName="Helvetica-Oblique", fontSize=8.3, leading=10.4,
                     textColor=colors.HexColor("#444444")),
    "heading": dict(fontName="Helvetica-Bold", fontSize=8.6, leading=10,
                    spaceBefore=4, spaceAfter=1.5,
                    textColor=colors.HexColor("#1F3A5F")),
    "lead": dict(fontName="Helvetica", fontSize=8.8, leading=11.2, spaceAfter=3),
    "body": dict(fontName="Helvetica", fontSize=8.3, leading=10.5, spaceAfter=3),
    "small": dict(fontName="Helvetica", fontSize=7.2, leading=9,
                  textColor=colors.HexColor("#444444")),
    "cell": dict(fontName="Helvetica", fontSize=7.7, leading=9.8),
}


def styles(overrides: dict | None = None) -> dict:
    """Build the style table, letting a caller override individual sizes."""
    table = {}
    for name, spec in DEFAULT_STYLES.items():
        table[name] = ParagraphStyle(name, **spec)
    for name, spec in (overrides or {}).items():
        base = dict(DEFAULT_STYLES.get(name, DEFAULT_STYLES["body"]))
        base.update(spec)
        table[name] = ParagraphStyle(name, **base)
    return table


def build_story(spec: dict, st: dict | None = None):
    """Render a spec into a list of flowables.

    Spec shape::

        {"title": str, "subtitle": str, "footer": str,
         "sections": [{"heading": str,
                       "paragraphs": [str], "bullets": [str],
                       "lead": [str],
                       "table": {"header": [str], "rows": [[str]]}}]}
    """
    st = st or styles()
    story = []
    if spec.get("title"):
        story.append(Paragraph(spec["title"], st["title"]))
    if spec.get("subtitle"):
        story.append(Paragraph(spec["subtitle"], st["subtitle"]))
    story.append(Spacer(1, 7))

    for section in spec.get("sections", []):
        if section.get("heading"):
            story.append(Paragraph(section["heading"], st["heading"]))
        for text in section.get("lead", []):
            story.append(Paragraph(text, st["lead"]))
        for text in section.get("paragraphs", []):
            story.append(Paragraph(text, st["body"]))
        for text in section.get("bullets", []):
            story.append(Paragraph(text, st["body"], bulletText="\u2022"))
        table = section.get("table")
        if table:
            story.append(_table(table, st))

    if spec.get("footer"):
        story.append(Spacer(1, 6))
        story.append(Paragraph(spec["footer"], st["small"]))
    return story


def _table(table: dict, st: dict) -> Table:
    header = table.get("header") or []
    rows = table.get("rows") or []
    data = []
    if header:
        data.append([Paragraph(f"<b>{cell}</b>", st["cell"]) for cell in header])
    for row in rows:
        data.append([Paragraph(str(cell), st["cell"]) for cell in row])
    if not data:
        raise ValueError("table declared with no header and no rows")

    columns = max(len(row) for row in data)
    if columns == 2:
        widths = [1.20 * inch, 5.86 * inch]
    else:
        widths = [7.06 * inch / columns] * columns
    flowable = Table(data, colWidths=widths[:columns])
    flowable.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 2.4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.4),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
    ]))
    return flowable

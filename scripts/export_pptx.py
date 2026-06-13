#!/usr/bin/env python3
"""
export_pptx.py — render report-content.json into a slide deck.

Structure: one title slide, one executive summary slide, one slide per
findings section (chunked if there are many items), one comparator slide
(if present), one data table slide per table, one recommendations slide,
one limitations slide.

Usage:
    python3 export_pptx.py <input_json> <output_pptx>

Example:
    python3 export_pptx.py data/report-content.json output/pptx/report.pptx
"""

import json
import sys
from datetime import datetime
from pathlib import Path

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN

ACCENT = RGBColor(0x34, 0x54, 0xD1)
INK = RGBColor(0x1A, 0x1A, 0x2E)
MUTED = RGBColor(0x5A, 0x5A, 0x72)
SEVERITY_COLORS = {
    "high": RGBColor(0xC0, 0x39, 0x2B),
    "medium": RGBColor(0xD6, 0x89, 0x10),
    "low": RGBColor(0x29, 0x80, 0xB9),
    "info": RGBColor(0x7F, 0x8C, 0x8D),
}

MAX_ITEMS_PER_SLIDE = 3  # chunk long findings sections across multiple slides


def add_title_slide(prs, meta):
    slide = prs.slides.add_slide(prs.slide_layouts[0])
    slide.shapes.title.text = meta.get("title", "Marketing Report")
    subtitle = slide.placeholders[1]
    subtitle.text = (
        f"{meta.get('workflow_type', '')}  ·  {meta.get('subject', '')}  ·  "
        f"{meta.get('date', '')}"
    )
    return slide


def add_text_slide(prs, title, body_text):
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = title
    body = slide.placeholders[1].text_frame
    body.word_wrap = True
    body.text = body_text or "—"

    # python-pptx does not auto-shrink text to fit the placeholder, so long
    # passages (e.g. executive summary, known limitations) can overflow the
    # slide. Scale font size down for longer text as a simple fix.
    length = len(body_text or "")
    if length > 600:
        size = Pt(14)
    elif length > 350:
        size = Pt(16)
    elif length > 150:
        size = Pt(18)
    else:
        size = Pt(20)

    for p in body.paragraphs:
        for run in p.runs:
            run.font.size = size
        if not p.runs:
            p.font.size = size

    return slide


def add_findings_slide(prs, heading, items_chunk):
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = heading
    tf = slide.placeholders[1].text_frame
    tf.word_wrap = True
    tf.clear()

    for i, item in enumerate(items_chunk):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        sev = item.get("severity", "info")
        run = p.add_run()
        run.text = f"[{sev.upper()}] "
        run.font.bold = True
        run.font.color.rgb = SEVERITY_COLORS.get(sev, MUTED)

        run2 = p.add_run()
        title = item.get("title", "")
        text = item.get("text", "")
        suffix = " (low confidence)" if item.get("confidence") == "low" else ""
        run2.text = f"{title}: {text}{suffix}"
        run2.font.size = Pt(16)

        p.space_after = Pt(10)

    return slide


def add_table_slide(prs, table_data):
    slide = prs.slides.add_slide(prs.slide_layouts[5])  # title only
    slide.shapes.title.text = table_data.get("title", "Data")

    columns = table_data.get("columns", [])
    rows = table_data.get("rows", [])
    if not columns:
        return slide

    n_rows = len(rows) + 1
    n_cols = len(columns)

    left = Inches(0.5)
    top = Inches(1.5)
    width = Inches(9)
    height = Inches(0.4 * n_rows)

    shape = slide.shapes.add_table(n_rows, n_cols, left, top, width, height)
    table = shape.table

    for c, col in enumerate(columns):
        cell = table.cell(0, c)
        cell.text = str(col)
        for p in cell.text_frame.paragraphs:
            for r in p.runs:
                r.font.bold = True
                r.font.size = Pt(12)

    for r_idx, row in enumerate(rows, start=1):
        for c_idx, val in enumerate(row):
            if c_idx < n_cols:
                cell = table.cell(r_idx, c_idx)
                cell.text = str(val)
                for p in cell.text_frame.paragraphs:
                    for run in p.runs:
                        run.font.size = Pt(11)

    return slide


def add_recommendations_slide(prs, recommendations):
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = "Recommendations"
    tf = slide.placeholders[1].text_frame
    tf.word_wrap = True
    tf.clear()

    if not recommendations:
        tf.text = "No recommendations were generated for this run."
        return slide

    for i, rec in enumerate(recommendations):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        priority = rec.get("priority", "")
        run = p.add_run()
        run.text = f"({priority}) "
        run.font.bold = True
        run.font.color.rgb = SEVERITY_COLORS.get(priority, ACCENT)

        run2 = p.add_run()
        run2.text = rec.get("text", "")
        run2.font.size = Pt(15)
        p.space_after = Pt(8)

    return slide


def chunk(lst, size):
    for i in range(0, len(lst), size):
        yield lst[i:i + size]


def build(data: dict, output_path: Path):
    prs = Presentation()

    meta = data.get("meta", {})
    meta.setdefault("title", "Marketing Report")
    meta.setdefault("workflow_type", "Analysis")
    meta.setdefault("subject", "Unknown subject")
    meta.setdefault("date", datetime.now().strftime("%Y-%m-%d"))

    add_title_slide(prs, meta)

    add_text_slide(
        prs, "Executive Summary",
        data.get("executive_summary", "No executive summary available."),
    )

    for section in data.get("findings_sections", []):
        items = section.get("items", [])
        heading = section.get("heading", "Findings")
        if not items:
            continue
        for part_idx, items_chunk in enumerate(chunk(items, MAX_ITEMS_PER_SLIDE)):
            slide_heading = heading if part_idx == 0 else f"{heading} (cont.)"
            add_findings_slide(prs, slide_heading, items_chunk)

    comparators = data.get("comparator_summary", [])
    if comparators:
        text = "\n\n".join(f"{c.get('name','')}: {c.get('text','')}" for c in comparators)
        add_text_slide(prs, "Comparator Summary", text)

    for table_data in data.get("data_tables", []):
        add_table_slide(prs, table_data)

    add_recommendations_slide(prs, data.get("recommendations", []))

    add_text_slide(
        prs, "Known Limitations",
        data.get("known_limitations", "No known limitations recorded."),
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(output_path))


def main():
    if len(sys.argv) != 3:
        print("Usage: python3 export_pptx.py <input_json> <output_pptx>")
        sys.exit(1)

    input_path = Path(sys.argv[1])
    output_path = Path(sys.argv[2])

    if not input_path.exists():
        print(f"ERROR: input file not found: {input_path}")
        sys.exit(1)

    with open(input_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    build(data, output_path)
    print(f"OK: wrote {output_path}")


if __name__ == "__main__":
    main()

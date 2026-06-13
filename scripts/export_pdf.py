#!/usr/bin/env python3
"""
export_pdf.py — render report-content.json into a PDF report.

Primary path: render to HTML (reusing export_html.py's template) then
convert to PDF with WeasyPrint.

Fallback path: if WeasyPrint is not installed/working (common on a fresh
laptop with no internet at the venue), fall back to a simple PDF built
directly with reportlab so the pipeline still produces a PDF file.

Usage:
    python3 export_pdf.py <input_json> <output_pdf>

Example:
    python3 export_pdf.py data/report-content.json output/pdf/report.pdf
"""

import json
import sys
import tempfile
from pathlib import Path

# Reuse the HTML renderer so PDF and HTML always show identical content
sys.path.insert(0, str(Path(__file__).parent))
from export_html import render_html  # noqa: E402


def try_weasyprint(html: str, output_path: Path) -> bool:
    try:
        from weasyprint import HTML
    except ImportError:
        return False

    HTML(string=html).write_pdf(str(output_path))
    return True


def fallback_reportlab(data: dict, output_path: Path) -> bool:
    """Minimal PDF if WeasyPrint isn't available. Plain text layout,
    no styling, but it is a valid, non-empty PDF the pipeline can ship."""
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import mm
        from reportlab.platypus import (
            SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        )
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib import colors
    except ImportError:
        return False

    styles = getSampleStyleSheet()
    doc = SimpleDocTemplate(str(output_path), pagesize=A4,
                             topMargin=20 * mm, bottomMargin=20 * mm)
    story = []

    meta = data.get("meta", {})
    story.append(Paragraph(meta.get("title", "Marketing Report"), styles["Title"]))
    story.append(Paragraph(
        f"{meta.get('workflow_type','')} &middot; {meta.get('subject','')} &middot; {meta.get('date','')}",
        styles["Normal"]))
    story.append(Spacer(1, 12))

    story.append(Paragraph("Executive Summary", styles["Heading2"]))
    story.append(Paragraph(data.get("executive_summary", ""), styles["Normal"]))
    story.append(Spacer(1, 12))

    for section in data.get("findings_sections", []):
        story.append(Paragraph(section.get("heading", ""), styles["Heading2"]))
        for item in section.get("items", []):
            tag = f"[{item.get('severity','').upper()}]"
            story.append(Paragraph(f"{tag} {item.get('title','')}", styles["Heading4"]))
            story.append(Paragraph(item.get("text", ""), styles["Normal"]))
            story.append(Spacer(1, 6))
        story.append(Spacer(1, 8))

    for c in data.get("comparator_summary", []):
        story.append(Paragraph(c.get("name", ""), styles["Heading4"]))
        story.append(Paragraph(c.get("text", ""), styles["Normal"]))

    for t in data.get("data_tables", []):
        story.append(Paragraph(t.get("title", ""), styles["Heading3"]))
        table_data = [t.get("columns", [])] + t.get("rows", [])
        if table_data and table_data[0]:
            tbl = Table(table_data)
            tbl.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f6f7fb")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e4ee")),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
            ]))
            story.append(tbl)
        story.append(Spacer(1, 8))

    if data.get("recommendations"):
        story.append(Paragraph("Recommendations", styles["Heading2"]))
        for r in data["recommendations"]:
            story.append(Paragraph(
                f"({r.get('priority','')}) {r.get('text','')}", styles["Normal"]))
            story.append(Spacer(1, 4))

    story.append(Spacer(1, 12))
    story.append(Paragraph("Known Limitations", styles["Heading2"]))
    story.append(Paragraph(data.get("known_limitations", ""), styles["Normal"]))

    doc.build(story)
    return True


def main():
    if len(sys.argv) != 3:
        print("Usage: python3 export_pdf.py <input_json> <output_pdf>")
        sys.exit(1)

    input_path = Path(sys.argv[1])
    output_path = Path(sys.argv[2])

    if not input_path.exists():
        print(f"ERROR: input file not found: {input_path}")
        sys.exit(1)

    with open(input_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    output_path.parent.mkdir(parents=True, exist_ok=True)

    html = render_html(data)

    if try_weasyprint(html, output_path):
        print(f"OK (weasyprint): wrote {output_path}")
        return

    print("WeasyPrint unavailable — falling back to reportlab.")
    if fallback_reportlab(data, output_path):
        print(f"OK (reportlab fallback): wrote {output_path}")
        return

    print("ERROR: neither weasyprint nor reportlab is available. "
          "Install one with: pip install weasyprint  (or)  pip install reportlab")
    sys.exit(1)


if __name__ == "__main__":
    main()

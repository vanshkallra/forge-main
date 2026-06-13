#!/usr/bin/env python3
"""
export_html.py — render report-content.json into a client-ready HTML report.

Usage:
    python3 export_html.py <input_json> <output_html>

Example:
    python3 export_html.py data/report-content.json output/html/report.html
"""

import json
import sys
from datetime import datetime
from pathlib import Path

from jinja2 import Template


TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{{ meta.title }}</title>
<style>
{% raw %}
  :root {
    --ink: #1a1a2e;
    --muted: #5a5a72;
    --accent: #3454d1;
    --high: #c0392b;
    --medium: #d68910;
    --low: #2980b9;
    --info: #7f8c8d;
    --bg-soft: #f6f7fb;
    --border: #e2e4ee;
  }
  * { box-sizing: border-box; }
  body {
    font-family: -apple-system, "Segoe UI", Helvetica, Arial, sans-serif;
    color: var(--ink);
    line-height: 1.55;
    max-width: 860px;
    margin: 0 auto;
    padding: 48px 32px 80px;
    background: #fff;
  }
  header { border-bottom: 3px solid var(--accent); padding-bottom: 16px; margin-bottom: 32px; }
  header h1 { margin: 0 0 6px; font-size: 28px; }
  header .meta-line { color: var(--muted); font-size: 14px; }
  h2 { font-size: 20px; margin-top: 40px; border-left: 4px solid var(--accent); padding-left: 12px; }
  h3 { font-size: 16px; margin-bottom: 4px; }
  .exec-summary { background: var(--bg-soft); border: 1px solid var(--border); border-radius: 8px; padding: 20px 24px; }
  .item { border: 1px solid var(--border); border-radius: 8px; padding: 14px 18px; margin: 12px 0; }
  .item .tags { font-size: 12px; margin-bottom: 6px; }
  .badge { display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 600; color: #fff; text-transform: uppercase; margin-right: 6px; }
  .badge.high { background: var(--high); }
  .badge.medium { background: var(--medium); }
  .badge.low { background: var(--low); }
  .badge.info { background: var(--info); }
  .badge.confidence-low { background: #fff; color: var(--muted); border: 1px solid var(--border); }
  table { width: 100%; border-collapse: collapse; margin: 16px 0; font-size: 14px; }
  th, td { border: 1px solid var(--border); padding: 8px 10px; text-align: left; }
  th { background: var(--bg-soft); }
  .rec { border-left: 4px solid var(--accent); padding-left: 14px; margin: 14px 0; }
  .rec .priority { font-size: 12px; color: var(--muted); }
  .limitations { background: var(--bg-soft); border: 1px solid var(--border); border-radius: 8px; padding: 16px 20px; font-size: 14px; color: var(--muted); }
  footer { margin-top: 60px; font-size: 12px; color: var(--muted); border-top: 1px solid var(--border); padding-top: 12px; }
{% endraw %}
</style>
</head>
<body>

<header>
  <h1>{{ meta.title }}</h1>
  <div class="meta-line">{{ meta.workflow_type }} &middot; {{ meta.subject }} &middot; {{ meta.date }}</div>
</header>

<section>
  <h2>Executive Summary</h2>
  <div class="exec-summary">{{ executive_summary }}</div>
</section>

{% for section in findings_sections %}
<section>
  <h2>{{ section.heading }}</h2>
  {% for item in section['items'] %}
  <div class="item">
    <div class="tags">
      <span class="badge {{ item.severity }}">{{ item.severity }}</span>
      {% if item.confidence == "low" %}<span class="badge confidence-low">low confidence</span>{% endif %}
    </div>
    <h3>{{ item.title }}</h3>
    <p>{{ item.text }}</p>
  </div>
  {% endfor %}
</section>
{% endfor %}

{% if comparator_summary %}
<section>
  <h2>Comparator Summary</h2>
  {% for c in comparator_summary %}
  <div class="item">
    <h3>{{ c.name }}</h3>
    <p>{{ c.text }}</p>
  </div>
  {% endfor %}
</section>
{% endif %}

{% if data_tables %}
<section>
  <h2>Data</h2>
  {% for t in data_tables %}
  <h3>{{ t.title }}</h3>
  <table>
    <tr>{% for col in t.columns %}<th>{{ col }}</th>{% endfor %}</tr>
    {% for row in t.rows %}
    <tr>{% for cell in row %}<td>{{ cell }}</td>{% endfor %}</tr>
    {% endfor %}
  </table>
  {% endfor %}
</section>
{% endif %}

{% if recommendations %}
<section>
  <h2>Recommendations</h2>
  {% for r in recommendations %}
  <div class="rec">
    <div class="priority">{{ r.priority }} priority &middot; addresses: {{ r.addresses | join(", ") }}</div>
    <p>{{ r.text }}</p>
  </div>
  {% endfor %}
</section>
{% endif %}

<section>
  <h2>Known Limitations</h2>
  <div class="limitations">{{ known_limitations }}</div>
</section>

<footer>
  Generated {{ generated_at }} &middot; Forge Sprint marketing automation
</footer>

</body>
</html>
"""


def main():
    if len(sys.argv) != 3:
        print("Usage: python3 export_html.py <input_json> <output_html>")
        sys.exit(1)

    input_path = Path(sys.argv[1])
    output_path = Path(sys.argv[2])

def apply_defaults(data: dict) -> dict:
    """Fill in defensive defaults so a missing optional key never crashes
    the render. Mutates and returns the same dict."""
    data.setdefault("findings_sections", [])
    data.setdefault("comparator_summary", [])
    data.setdefault("data_tables", [])
    data.setdefault("recommendations", [])
    data.setdefault("known_limitations", "No known limitations recorded.")
    data.setdefault("executive_summary", "No executive summary available.")
    data.setdefault("meta", {})
    data["meta"].setdefault("title", "Marketing Report")
    data["meta"].setdefault("subject", "Unknown subject")
    data["meta"].setdefault("workflow_type", "Analysis")
    data["meta"].setdefault("date", datetime.now().strftime("%Y-%m-%d"))
    data.setdefault("generated_at", datetime.now().strftime("%Y-%m-%d %H:%M"))
    return data


def render_html(data: dict) -> str:
    """Render report-content data (a dict already loaded from JSON) to an
    HTML string. Used directly by export_html.py and imported by
    export_pdf.py so both formats stay in sync."""
    data = apply_defaults(data)
    template = Template(TEMPLATE)
    # Pass as a single 'data'-rooted context — avoid ** unpacking, since
    # top-level keys like "meta" can collide with reserved names in the
    # Jinja render namespace.
    return template.render(
        d=data,
        **{k: v for k, v in data.items() if k != "meta"},
        meta=data["meta"],
    )


def main():
    if len(sys.argv) != 3:
        print("Usage: python3 export_html.py <input_json> <output_html>")
        sys.exit(1)

    input_path = Path(sys.argv[1])
    output_path = Path(sys.argv[2])

    if not input_path.exists():
        print(f"ERROR: input file not found: {input_path}")
        sys.exit(1)

    with open(input_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    html = render_html(data)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"OK: wrote {output_path} ({len(html)} bytes)")


if __name__ == "__main__":
    main()

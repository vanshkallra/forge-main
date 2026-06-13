#!/usr/bin/env python3
"""
run_export.py — run all three exporters (PDF, HTML, PPTX) from one
report-content.json, with a final check that all three files exist and
are non-empty.

Usage:
    python3 run_export.py <input_json> <output_dir>

Example:
    python3 run_export.py data/report-content.json output

This writes:
    <output_dir>/html/report.html
    <output_dir>/pdf/report.pdf
    <output_dir>/pptx/report.pptx
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent


def run(script, input_json, output_file):
    result = subprocess.run(
        [sys.executable, str(HERE / script), str(input_json), str(output_file)],
        capture_output=True, text=True,
    )
    print(result.stdout.strip())
    if result.returncode != 0:
        print(f"FAILED: {script}")
        print(result.stderr.strip())
        return False
    if not output_file.exists() or output_file.stat().st_size == 0:
        print(f"FAILED: {output_file} missing or empty after {script}")
        return False
    return True


def main():
    if len(sys.argv) != 3:
        print("Usage: python3 run_export.py <input_json> <output_dir>")
        sys.exit(1)

    input_json = Path(sys.argv[1])
    output_dir = Path(sys.argv[2])

    if not input_json.exists():
        print(f"ERROR: input file not found: {input_json}")
        sys.exit(1)

    targets = {
        "export_html.py": output_dir / "html" / "report.html",
        "export_pdf.py": output_dir / "pdf" / "report.pdf",
        "export_pptx.py": output_dir / "pptx" / "report.pptx",
    }

    results = {}
    for script, out_file in targets.items():
        out_file.parent.mkdir(parents=True, exist_ok=True)
        results[script] = run(script, input_json, out_file)

    print()
    print("Summary:")
    all_ok = True
    for script, out_file in targets.items():
        status = "OK" if results[script] else "FAILED"
        if not results[script]:
            all_ok = False
        print(f"  {status:6} {out_file}")

    if not all_ok:
        sys.exit(1)


if __name__ == "__main__":
    main()

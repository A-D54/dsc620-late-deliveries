"""Extract docs/architecture.png and docs/schema.png from the LaTeX report.

The report (docs/report/) draws these as native TikZ figures, Figure 1
(architecture) and Figure 4 (star schema). Earlier these two PNGs were a
separate, hand-drawn matplotlib diagram (scripts/generate_diagrams.py), which
drifted out of sync with the report as the schema changed (the quality
schema, the real dim_seller row count). Cropping the report's own figures
instead means there is exactly one picture of the architecture and one of the
star schema, not two that can disagree.

Run this after rebuilding the report (scripts/build_report.py), whenever a
figure's layout changes enough to move it on the page.

Run with: python scripts/extract_report_figures.py
"""

from pathlib import Path

import pymupdf as fitz

ROOT = Path(__file__).resolve().parents[1]
REPORT_PDF = ROOT / "docs" / "report.pdf"
DPI = 300

# (0-indexed page, clip rect in PDF points, output file). Rects were picked by
# hand against the current report; re-measure them (see the two search_for
# calls below, kept as a comment) if the report's layout shifts.
FIGURES = [
    (1, fitz.Rect(40, 362, 558, 578), "architecture.png"),
    (5, fitz.Rect(40, 50, 558, 267), "schema.png"),
]


def main() -> None:
    doc = fitz.open(str(REPORT_PDF))
    for page_index, clip, name in FIGURES:
        page = doc[page_index]
        pix = page.get_pixmap(dpi=DPI, clip=clip)
        out_path = ROOT / "docs" / name
        pix.save(str(out_path))
        print(f"wrote {out_path} ({pix.width}x{pix.height}) from report page {page_index + 1}")
    doc.close()


if __name__ == "__main__":
    main()

# To re-find the crop rects after the report's layout changes, in a REPL:
#   import pymupdf as fitz
#   doc = fitz.open("docs/report.pdf")
#   doc[1].search_for("3 Architecture")   # heading just above Figure 1
#   doc[1].search_for("Figure 1.")        # caption just below Figure 1
#   doc[5].search_for("Figure 4.")        # caption just below Figure 4

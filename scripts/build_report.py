"""Build the report and its appendix as PDFs.

1. Regenerates every number, table and chart series from the warehouse
   (scripts/report_data.py), if data/warehouse.duckdb exists. Without it the
   committed fragments in docs/report/generated/ are used as they are.
2. Compiles docs/report/report.tex and docs/report/appendix.tex with latexmk.
3. Fails if the report is longer than the 12 pages the assignment allows.
4. Copies the results to docs/report.pdf and docs/report_appendix.pdf.

Needs a LaTeX distribution with latexmk (MiKTeX or TeX Live).

Run with: python scripts/build_report.py
"""

import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = ROOT / "docs" / "report"
MAX_REPORT_PAGES = 12


def pages_in(log: Path) -> int:
    found = re.findall(
        r"Output written on \S+ \((\d+) pages?", log.read_text(errors="ignore")
    )
    if not found:
        raise RuntimeError(f"could not read the page count from {log}")
    return int(found[-1])


def main() -> int:
    if (ROOT / "data" / "warehouse.duckdb").exists():
        subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "report_data.py")],
            cwd=ROOT,
            check=True,
        )
    else:
        print(
            "no warehouse found: using the committed fragments in docs/report/generated/"
        )

    for doc in ("report", "appendix"):
        subprocess.run(
            [
                "latexmk",
                "-pdf",
                "-interaction=nonstopmode",
                "-halt-on-error",
                f"{doc}.tex",
            ],
            cwd=REPORT_DIR,
            check=True,
        )

    report_pages = pages_in(REPORT_DIR / "report.log")
    appendix_pages = pages_in(REPORT_DIR / "appendix.log")
    print(f"report: {report_pages} pages, appendix: {appendix_pages} pages")
    if report_pages > MAX_REPORT_PAGES:
        print(
            f"the report has {report_pages} pages, the assignment allows {MAX_REPORT_PAGES}"
        )
        return 1

    shutil.copyfile(REPORT_DIR / "report.pdf", ROOT / "docs" / "report.pdf")
    shutil.copyfile(REPORT_DIR / "appendix.pdf", ROOT / "docs" / "report_appendix.pdf")
    print("wrote docs/report.pdf and docs/report_appendix.pdf")
    return 0


if __name__ == "__main__":
    sys.exit(main())

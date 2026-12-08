"""Build the presentation slides as docs/slides.pdf.

1. Regenerates every number and chart series the slides use from the warehouse
   (scripts/report_data.py, shared with the report), if data/warehouse.duckdb exists.
   Without it the committed fragments in docs/report/generated/ are used as they are.
2. Compiles docs/slides/slides.tex with latexmk (Beamer, 16:9).
3. Fails if the main talk is not 14 slides, so a stray frame cannot silently
   push the talk over its 15 minutes. Backup slides follow after slide 14.
4. Copies the result to docs/slides.pdf.

Needs a LaTeX distribution with latexmk and beamer (MiKTeX or TeX Live).

Run with: python scripts/build_slides.py
"""

import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SLIDES_DIR = ROOT / "docs" / "slides"
MAIN_SLIDES = 14


def pages_in(log: Path) -> int:
    # Match the page count alone, not "Output written on <path> (...": the path is
    # the PDF's full absolute path, which breaks a \S+ match on any machine whose
    # project folder has a space in it (this one does). See build_report.py.
    found = re.findall(r"\((\d+) pages?,", log.read_text(errors="ignore"))
    if not found:
        raise RuntimeError(f"could not read the page count from {log}")
    return int(found[-1])


def main_slides_in(log: Path) -> int:
    # appendixnumberbeamer stops counting at \appendix and records the main total in the aux file.
    aux = log.with_suffix(".aux").read_text(errors="ignore")
    found = re.findall(r"\\gdef \\inserttotalframenumber \{(\d+)\}", aux)
    if not found:
        raise RuntimeError("could not read the main slide count from the aux file")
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

    subprocess.run(
        [
            "latexmk",
            "-pdf",
            "-interaction=nonstopmode",
            "-halt-on-error",
            "slides.tex",
        ],
        cwd=SLIDES_DIR,
        check=True,
    )

    log = SLIDES_DIR / "slides.log"
    total = pages_in(log)
    main_count = main_slides_in(log)
    print(f"slides: {main_count} main + {total - main_count} backup ({total} pages)")
    if main_count != MAIN_SLIDES:
        print(
            f"the talk has {main_count} main slides, the plan is {MAIN_SLIDES}; "
            "adjust MAIN_SLIDES in this script only if the timing was re-checked"
        )
        return 1

    shutil.copyfile(SLIDES_DIR / "slides.pdf", ROOT / "docs" / "slides.pdf")
    print("wrote docs/slides.pdf")
    return 0


if __name__ == "__main__":
    sys.exit(main())

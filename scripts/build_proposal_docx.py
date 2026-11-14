"""Build docs/proposal.docx: a cover page + a genuine ONE-PAGE proposal body,
plus (once screenshots exist) an appendix of real terminal screenshots proving
each source was pulled by code - not reformatted data tables, which prove
nothing about how the data was obtained.

One-off authoring script, not part of the pipeline itself. Makes no network
calls and reads no data directly - proof is entirely via screenshots you take
yourself of the extractors actually running.

Run with: python scripts/build_proposal_docx.py
"""
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
LOGO_PATH = ROOT / "docs" / "assets" / "lau_logo.png"
SCREENSHOT_DIR = ROOT / "docs" / "proposal_proof" / "screenshots"
OUT_PATH = ROOT / "docs" / "proposal.docx"
LAU_GREEN = RGBColor(0x00, 0x5A, 0x3C)

TEAM = [("Adam Dandan", "202207867"), ("Christ Trad", "202506185")]
INSTRUCTOR = "Ahmad Audi"
TITLE = "Late Deliveries in a Brazilian E-Commerce Marketplace"
QUESTION = (
    "Which product categories, sellers and regions cause the most late "
    "deliveries, and do public holidays make it worse?"
)

# Fill these in once you've taken the screenshots (file name -> caption).
# Any entry whose file doesn't exist yet is silently skipped.
SCREENSHOTS = [
    ("olist.png", "Olist: python -m src.extract.olist_db"),
    ("holidays.png", "Nager.Date: python -m src.extract.holidays_api"),
    ("fx.png", "Frankfurter: python -m src.extract.fx_api"),
]


def set_default_font(doc: Document) -> None:
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(10)
    style.paragraph_format.space_after = Pt(3)


def add_centered(doc: Document, text: str, size: int, bold: bool = False, italic: bool = False, color=None):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(text)
    run.bold = bold
    run.italic = italic
    run.font.size = Pt(size)
    if color:
        run.font.color.rgb = color
    return p


def build_cover_page(doc: Document) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    run.add_picture(str(LOGO_PATH), width=Inches(4.2))

    for _ in range(2):
        doc.add_paragraph()

    add_centered(doc, "Project Proposal", 16, bold=True)
    doc.add_paragraph()
    add_centered(doc, TITLE, 20, bold=True, color=LAU_GREEN)
    add_centered(doc, QUESTION, 12, italic=True)

    for _ in range(2):
        doc.add_paragraph()

    add_centered(doc, "Course: DSC 620 – Data Engineering Course Project", 12, bold=True)
    doc.add_paragraph()
    add_centered(doc, f"Instructor: {INSTRUCTOR}", 12, bold=True)
    doc.add_paragraph()
    add_centered(doc, "Group Members:", 12, bold=True)
    for name, sid in TEAM:
        add_centered(doc, f"{name}  (ID: {sid})", 12)

    doc.add_page_break()


def add_heading(doc: Document, text: str, size: int = 12):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    run = p.add_run(text)
    run.bold = True
    run.font.size = Pt(size)
    run.font.color.rgb = LAU_GREEN
    return p


def tight_table(doc: Document, headers: list[str], rows: list[tuple], col_widths: list[float]):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Light Grid Accent 1"
    table.autofit = False
    hdr = table.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = h
        for run in hdr[i].paragraphs[0].runs:
            run.font.size = Pt(8)
            run.bold = True
    for row in rows:
        cells = table.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = val
            for run in cells[i].paragraphs[0].runs:
                run.font.size = Pt(8)
                run.bold = False
    for row in table.rows:
        for i, w in enumerate(col_widths):
            row.cells[i].width = Inches(w)
    return table


def labeled_paragraph(doc: Document, label: str, text: str):
    p = doc.add_paragraph()
    p.add_run(f"{label}: ").bold = True
    p.add_run(text)
    return p


def build_proposal_body(doc: Document) -> None:
    add_heading(doc, TITLE, size=14)

    labeled_paragraph(
        doc, "Team",
        ", ".join(f"{n} (ID: {i})" for n, i in TEAM) + " — pair project",
    )
    labeled_paragraph(doc, "Topic", "T8 — An online store's late deliveries (from the catalogue)")

    labeled_paragraph(doc, "Question", QUESTION)
    labeled_paragraph(
        doc, "Who would ask it",
        "An operations or logistics lead at the marketplace, who wants to know "
        "exactly where lateness is concentrated (which product categories, "
        "which sellers, which customer regions) and whether public holidays "
        "make it worse, so they can target fixes - coaching specific sellers, "
        "or planning extra delivery capacity around holiday periods."
    )
    labeled_paragraph(
        doc, "Answer form",
        "The late-delivery rate (the percentage of delivered orders that "
        "arrive after their promised date), broken down by product category, "
        "by customer region, and by seller; compared between holiday periods "
        "and ordinary periods; and tracked over time by each seller's "
        "reliability tier at the moment the order was placed."
    )

    add_heading(doc, "Sources (3 sources, 2 types, including APIs)")
    tight_table(
        doc,
        ["Source", "How we access it", "Key needed?", "Changes over time", "Terms"],
        [
            (
                "Olist Brazilian E-Commerce\n(relational database, 9 tables)\n"
                "kaggle.com/datasets/olistbr/brazilian-ecommerce",
                "We download the 9 CSV files from Kaggle (while logged into a "
                "free account) and load them into a DuckDB database that we "
                "treat as the store's own internal operational database. Our "
                "code then queries that database with SQL, pulling orders "
                "ordered by their purchase date.",
                "Yes - a free Kaggle account to download; a personal API "
                "token is only needed to automate the download via code "
                "instead of a manual click",
                "Static historical snapshot (2016-2018); we simulate a daily "
                "feed by advancing a date cutoff each time the pipeline runs",
                "Kaggle dataset license (CC BY-NC-SA 4.0), free for "
                "educational use",
            ),
            (
                "Nager.Date public holidays\n(API)\n"
                "date.nager.at/Api",
                "We send a request asking for Brazil's public holidays in a "
                "given year; the API answers with that year's holiday dates "
                "and names.",
                "No",
                "A new year's holiday calendar is published once a year",
                "Free, public API",
            ),
            (
                "Frankfurter exchange rates\n(API)\n"
                "frankfurter.dev",
                "We send a request for a start and end date, asking to "
                "convert Brazilian reais to US dollars; the API answers with "
                "the daily rate for every business day in that range.",
                "No",
                "A new exchange rate is published every business day",
                "Free, open-source, ECB-sourced data",
            ),
        ],
        col_widths=[1.5, 2.6, 1.0, 1.4, 1.0],
    )

    add_heading(doc, "Proof (≥ 50 real records pulled by code, per source)")
    doc.add_paragraph(
        "See the attached screenshots (Appendix A): each one shows the exact "
        "command we ran and its live terminal output - Olist (99,441 orders "
        "loaded, the 50 oldest shown), Nager.Date (141 holidays, 2015-2024), "
        "Frankfurter (84 daily rates). Every raw response is also saved "
        "untouched under data/raw/, together with a log entry recording "
        "which source, when, and how many records."
    )

    add_heading(doc, "Approach")
    doc.add_paragraph(
        "Our pipeline moves the data through three stages. First, we pull "
        "each source exactly as it comes and store it untouched, alongside a "
        "log of what was pulled and when. Second, we clean and organize the "
        "raw data: we standardize formats, remove duplicate records, and "
        "join the different tables together - for example, attaching the "
        "correct seller, product, and delivery dates to each ordered item. "
        "Third, we load the cleaned data into a final, purpose-built "
        "database: one central table holds every ordered item, connected to "
        "smaller tables describing the product, the seller, the customer, "
        "and the date of the order (including whether that date fell on a "
        "Brazilian public holiday). All amounts are also converted from "
        "Brazilian reais to US dollars using the daily exchange rate."
    )
    last_p = doc.add_paragraph(
        "Because the Olist data is a historical snapshot, we simulate a real "
        "pipeline by processing it in daily batches: each run only pulls "
        "orders up to a given date, and running it again never creates "
        "duplicate data. We also track each seller's on-time performance "
        "over time, to see whether an unreliable seller was already "
        "trending that way when the order was placed. To meet the "
        "project's requirements we use two required extensions - managing "
        "and testing our transformations with dbt, and scheduling the "
        "pipeline to run daily - plus a bonus extension keeping this "
        "seller-reliability history. We also run automated data-quality "
        "checks every run, setting aside any failing row with a clear "
        "reason instead of deleting it. Finally, we present our findings "
        "through an interactive dashboard, and the pipeline runs from one "
        "command."
    )
    # Attach the break to this paragraph's own run (not a new empty
    # paragraph) - when content ends very close to the page bottom, a
    # separate doc.add_page_break() paragraph can itself overflow to a new
    # page, leaving a stray blank page before the real break takes effect.
    last_p.add_run().add_break(WD_BREAK.PAGE)


def build_appendix(doc: Document) -> bool:
    """Returns True if any screenshots were found and added."""
    available = [(name, caption) for name, caption in SCREENSHOTS if (SCREENSHOT_DIR / name).exists()]
    if not available:
        return False

    add_heading(doc, "Appendix A: Proof of Source Extraction (terminal screenshots)", size=14)
    for name, caption in available:
        p = doc.add_paragraph()
        p.add_run(caption).italic = True
        doc.add_picture(str(SCREENSHOT_DIR / name), width=Inches(6.5))
    return True


def main() -> None:
    doc = Document()
    for section in doc.sections:
        section.left_margin = Inches(0.9)
        section.right_margin = Inches(0.9)
        section.top_margin = Inches(0.45)
        section.bottom_margin = Inches(0.45)

    set_default_font(doc)
    build_cover_page(doc)
    build_proposal_body(doc)
    had_appendix = build_appendix(doc)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUT_PATH))
    print(f"Wrote {OUT_PATH}")
    if not had_appendix:
        print(
            f"No screenshots found in {SCREENSHOT_DIR} yet - appendix skipped. "
            "Save olist.png / holidays.png / fx.png there and re-run."
        )


if __name__ == "__main__":
    main()

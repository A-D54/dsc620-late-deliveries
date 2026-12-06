"""Build docs/report.docx: the final project report.

Draft, meant to be opened in Word and edited by both of us before
submission, especially the Extraction and Running & reliability sections
and the Contributions & AI disclosure section (see the note at the end of
that section in the generated document).

One-off authoring script, not part of the pipeline itself. Makes no network
calls; all figures are taken from docs/decisions.md, docs/worklog.md and
the warehouse as it stood when this was last run.

Run with: python scripts/build_report_docx.py
"""
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
LOGO_PATH = ROOT / "docs" / "assets" / "lau_logo.png"
ARCH_PNG = ROOT / "docs" / "architecture.png"
SCHEMA_PNG = ROOT / "docs" / "schema.png"
SCREENSHOTS_DIR = ROOT / "docs" / "screenshots"
OUT_PATH = ROOT / "docs" / "report.docx"

LAU_GREEN = RGBColor(0x00, 0x5A, 0x3C)
NOTE_RED = RGBColor(0xA0, 0x20, 0x20)

TEAM = [("Adam Dandan", "202207867"), ("Christ Trad", "202506185")]
INSTRUCTOR = "Ahmad Audi"
TITLE = "Late Deliveries in a Brazilian E-Commerce Marketplace"
QUESTION = (
    "Which product categories, sellers and regions cause the most late "
    "deliveries, and do public holidays make it worse?"
)


def set_default_font(doc: Document) -> None:
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)
    style.paragraph_format.space_after = Pt(6)


def add_centered(doc, text, size, bold=False, italic=False, color=None):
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

    add_centered(doc, "Final Project Report", 16, bold=True)
    doc.add_paragraph()
    add_centered(doc, TITLE, 20, bold=True, color=LAU_GREEN)
    add_centered(doc, QUESTION, 12, italic=True)

    for _ in range(2):
        doc.add_paragraph()

    add_centered(doc, "Course: DSC 620 - Data Engineering Course Project", 12, bold=True)
    doc.add_paragraph()
    add_centered(doc, f"Instructor: {INSTRUCTOR}", 12, bold=True)
    doc.add_paragraph()
    add_centered(doc, "Group Members:", 12, bold=True)
    for name, sid in TEAM:
        add_centered(doc, f"{name}  (ID: {sid})", 12)
    doc.add_paragraph()
    add_centered(doc, "Repository: github.com/A-D54/dsc620-late-deliveries", 10)

    doc.add_page_break()


def h1(doc, number, title):
    p = doc.add_heading(f"{number}. {title}", level=1)
    for run in p.runs:
        run.font.color.rgb = LAU_GREEN
    return p


def h2(doc, title):
    return doc.add_heading(title, level=2)


def caption(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(text)
    run.italic = True
    run.font.size = Pt(9)
    return p


def figure(doc, path: Path, text: str, width=6.3):
    if not path.exists():
        note(doc, f"[Image not found: {path.name}. Re-run the generator script before submitting.]")
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(path), width=Inches(width))
    caption(doc, text)


def note(doc, text):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.italic = True
    run.font.color.rgb = NOTE_RED
    return p


def bullet(doc, text, bold_lead=None):
    p = doc.add_paragraph(style="List Bullet")
    if bold_lead:
        p.add_run(bold_lead + ": ").bold = True
        p.add_run(text)
    else:
        p.add_run(text)
    return p


def simple_table(doc, headers, rows, widths=None):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Light Grid Accent 1"
    hdr = table.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = h
        for run in hdr[i].paragraphs[0].runs:
            run.bold = True
            run.font.size = Pt(9)
    for row in rows:
        cells = table.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = str(val)
            for run in cells[i].paragraphs[0].runs:
                run.font.size = Pt(9)
    if widths:
        table.autofit = False
        for row in table.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Inches(w)
    doc.add_paragraph()
    return table


# ---------------------------------------------------------------------------
# Section 1: Question and users
# ---------------------------------------------------------------------------
def section_question(doc):
    h1(doc, 1, "Question and Users")
    doc.add_paragraph(
        "This project answers one question about Olist, a Brazilian online "
        f'marketplace that connects small sellers to shoppers: "{QUESTION}" '
        "The question matters because late delivery is the single most "
        "common reason a customer gives a marketplace a bad review, and it "
        "is also the one failure that a marketplace can actually do "
        "something about: it can coach or drop underperforming sellers, "
        "plan extra carrier capacity around known holiday periods, and set "
        "customer expectations differently for categories or regions that "
        "run late more often."
    )
    doc.add_paragraph(
        "The intended user is an operations or logistics lead at the "
        "marketplace. That person does not need a dump of every order; "
        "they need a small number of concentrated, ranked answers: which "
        "product categories run late most often, which sellers and seller "
        "regions are the biggest contributors, and whether the well-known "
        "slowdown around public holidays is actually visible in the data or "
        "just a reasonable-sounding guess. The dashboard (section 8) is "
        "built around exactly that shape of question: rate by category, "
        "rate by region, rate split by holiday."
    )
    doc.add_paragraph(
        "The answer is expressed throughout as a late-delivery rate: the "
        "share of delivered order items whose actual delivery date fell "
        "after the date the customer was promised at checkout. An order "
        "that was never delivered (canceled, lost, still in transit at the "
        "end of the data) has no late/on-time answer and is excluded from "
        "every rate shown, rather than silently counted as either late or "
        "on time (decision D9)."
    )


# ---------------------------------------------------------------------------
# Section 2: Sources
# ---------------------------------------------------------------------------
def section_sources(doc):
    h1(doc, 2, "Sources")
    doc.add_paragraph(
        "The pipeline draws on three sources of two different types, as "
        "required: one relational database and two independent APIs."
    )
    simple_table(
        doc,
        ["Source", "Type", "Access", "Scale pulled", "License / terms"],
        [
            (
                "Olist Brazilian e-commerce",
                "Relational database (9 related tables)",
                "CSVs downloaded from Kaggle, loaded into DuckDB as the "
                "store's own simulated operational database, then read "
                "with SQL incrementally by order date",
                "99,441 orders, 112,650 order items, 32,951 products, "
                "3,095 sellers, 96,096 unique customers",
                "CC BY-NC-SA 4.0 (attribution, non-commercial, share-alike); "
                "a student project is covered",
            ),
            (
                "Nager.Date public holidays",
                "API (no key)",
                "One request per year, Brazil's public holidays for that "
                "year",
                "10 years pulled (2015-2024), 140 distinct holiday dates "
                "after collapsing same-day regional holidays",
                "Free public API",
            ),
            (
                "Frankfurter exchange rates",
                "API (no key)",
                "One request for a date range, BRL to USD",
                "2,431 calendar days covered (2016-09-01 to 2018-11-12, "
                "the full order history), 647 of those are real quoted "
                "rates and the rest are carried forward over weekends "
                "and bank holidays",
                "Free, ECB-sourced, open data",
            ),
        ],
        widths=[1.1, 1.0, 1.9, 1.7, 1.3],
    )
    doc.add_paragraph(
        "Olist's date range runs from 2016-09-04 to 2018-10-17 (order "
        "purchase timestamps), so the two APIs were pulled to cover that "
        "same window rather than an arbitrary one. The first pull of the "
        "FX API, taken for the project proposal, only covered a 2023 "
        "window used to prove the source was reachable; the real pipeline "
        "pulls the actual 2016-2018 window the fact table needs (decision "
        "D22)."
    )
    doc.add_paragraph(
        "Each source feeds a different part of the star schema: Olist is "
        "the backbone of the fact table and three of its four dimensions; "
        "Nager.Date feeds dim_date.is_brazil_holiday, which answers the "
        "holiday half of the question directly; Frankfurter feeds the "
        "price_usd and freight_usd measures, an as-of join on the purchase "
        "date rather than a single flat rate, since the real BRL/USD rate "
        "moved by more than 20 percent over the two years of orders."
    )


# ---------------------------------------------------------------------------
# Section 3: Architecture
# ---------------------------------------------------------------------------
def section_architecture(doc):
    h1(doc, 3, "Architecture")
    doc.add_paragraph(
        "The pipeline follows the medallion architecture: a raw (Bronze) "
        "layer that is never edited, a staging and silver layer (Silver) "
        "that conforms the data, and a gold layer that classifies it into "
        "a star schema. All of it lives in one DuckDB file, "
        "data/warehouse.duckdb, split into schemas rather than separate "
        "databases, so a single file travels with the project and nothing "
        "beyond the git repository needs to be kept in sync between the "
        "two of us (decision D7)."
    )
    figure(doc, ARCH_PNG, "Figure 1. Sources through to the dashboard, by schema.")
    doc.add_paragraph(
        "raw_operational simulates the store's own operational database: "
        "the Olist CSVs and both APIs loaded in as-is, never touched again. "
        "A second schema, raw, holds only the two tables that actually grow "
        "over time, orders and order_items, populated by a dedicated "
        "incremental extraction step rather than a straight copy (section "
        "5). staging is a thin, 1:1 rename-and-dedup layer over every "
        "source table. silver is where values are actually standardized, "
        "placeholders are nulled out, and descriptive attributes like a "
        "seller's region are joined in. A separate quality schema holds "
        "rows that data-quality rules have quarantined out of the trusted "
        "pipeline, each with a reason (section 6). gold holds the final "
        "star schema, split into dimensions and facts, and is what the "
        "dashboard and this report both read from. A pipeline schema holds "
        "the extraction watermark and a log of every run."
    )
    doc.add_paragraph(
        "The governing rule across silver and gold is: silver conforms, "
        "gold classifies. If every consumer would agree on a value "
        "regardless of purpose (a corrected spelling, a deduplicated row, a "
        "carried-forward exchange rate), it belongs in silver. If it "
        "depends on a business rule or a threshold (late or not, which "
        "tier a seller is in), it belongs in gold."
    )


# ---------------------------------------------------------------------------
# Section 4: Data model
# ---------------------------------------------------------------------------
def section_data_model(doc):
    h1(doc, 4, "Data Model")
    doc.add_paragraph(
        "The star schema has one fact table, fact_order_item, at the grain "
        "of one row per order item (the pair order_id, order_item_id). "
        "This grain, not one row per order, was chosen because an order can "
        "contain items from more than one seller and more than one "
        "product, and lateness needs to be attributable to the seller and "
        "product on each item, not smeared across the whole order "
        "(decision D3). Payments are per order and would fan out at item "
        "grain, so they are deliberately not joined into this table."
    )
    figure(doc, SCHEMA_PNG, "Figure 2. The star schema: fact_order_item and its four dimensions.")
    doc.add_paragraph(
        "Every dimension carries an explicit unknown-member row (natural "
        "key '-1', or 19000101 for dim_date) rather than leaving a "
        "foreign key NULL when a match is missing, so that a not-null or "
        "relationships test failing is always a real bug, never background "
        "noise (decision D6/3.6 in the project's own build reference). The "
        "fact's three date keys, product key, customer key and seller key "
        "all resolve to a real dimension row, confirmed directly against "
        "the warehouse, never to NULL."
    )
    h2(doc, "dim_date")
    doc.add_paragraph(
        "801 rows, one per calendar date spanning the order history, plus "
        "the unknown member. Carries is_weekend and is_brazil_holiday (31 "
        "of the 801 dates are flagged, sourced from Nager.Date), and the "
        "usual year/quarter/month breakdown."
    )
    h2(doc, "dim_product")
    doc.add_paragraph(
        "32,952 rows (32,951 real products plus the unknown member). The "
        "category name is translated to English via a lookup table, with "
        "a three-step fallback (English name, then the original Portuguese "
        "name, then a named 'unknown category') for the 13 untranslated "
        "and 610 uncategorized products profiling turned up, rather than "
        "leaving those products out of every category chart (decision D16)."
    )
    h2(doc, "dim_customer")
    doc.add_paragraph(
        "96,097 rows (96,096 unique customers plus the unknown member), "
        "keyed on customer_unique_id rather than Olist's own customer_id, "
        "which is really a per-order pseudo-key: profiling found 96,096 "
        "distinct real customers across 99,441 order-level rows, of which "
        "2,997 ordered more than once and 122 have genuinely conflicting "
        "state or city across their own orders. Those 122 are resolved "
        "with a fixed, documented tie-break rather than silently picking an "
        "arbitrary row (decision D15)."
    )
    h2(doc, "dim_seller (the History extension)")
    doc.add_paragraph(
        "3,096 rows (3,095 sellers plus the unknown member), and the one "
        "Type-2 slowly changing dimension in the project (the bonus "
        "extension). Olist's own seller attributes never change in the "
        "dump, so a Type-2 dimension on a raw attribute would never "
        "produce a second version and the extension would be hollow. "
        "Instead, dim_seller tracks a derived attribute: on_time_tier "
        "(Good, Average, Poor, or Unrated for a seller with no delivered "
        "orders yet), banded from that seller's rolling on-time rate as "
        "orders accumulate. A dbt snapshot (dbt/snapshots/"
        "dim_seller_history.sql) is the actual Type-2 mechanism, using "
        "dbt's own check strategy rather than hand-rolled versioning SQL; "
        "fact_order_item joins to whichever version of a seller was in "
        "effect on that order's purchase date, not just the seller's "
        "current tier (decision D5, D21). As things stand, 2,392 sellers "
        "are Good, 401 Average, 177 Poor, and 125 Unrated."
    )
    doc.add_paragraph(
        "A customer's and a seller's region (one of Brazil's five official "
        "macro-regions) comes from a hand-authored seed, "
        "br_state_region_map.csv, joined onto each dimension's raw state "
        "code. State and city alone are too granular to directly answer "
        "the question's 'regions' half, and Olist has no region column of "
        "its own, so this is exactly the kind of static reference data a "
        "dbt seed is for (decision D11)."
    )


# ---------------------------------------------------------------------------
# Section 5: Extraction
# ---------------------------------------------------------------------------
def section_extraction(doc):
    h1(doc, 5, "Extraction")
    note(
        doc,
        "Draft note: this section covers the incremental extraction Christ "
        "built. Please review and adjust the voice/detail to match how you "
        "would explain your own work.",
    )
    doc.add_paragraph(
        "Olist's dataset is a static historical dump, not a live feed, so a "
        "daily scheduled pipeline run against it as-is would ingest nothing "
        "new after the first run. To make the required incremental "
        "extraction and the Scheduling extension both genuine rather than "
        "hollow, the pipeline simulates a daily feed: each run advances a "
        "cutoff date and only makes the orders up to that date visible to "
        "the rest of the pipeline, as if they had just arrived (decision "
        "D6)."
    )
    doc.add_paragraph(
        "raw_operational stays untouched, the full dump, exactly as "
        "downloaded. A separate extraction step, "
        "src/extract/olist_incremental.py, pulls from it with SQL into a "
        "new raw schema, and only for the two tables that actually grow "
        "over time: raw.orders and raw.order_items. Each run takes orders "
        "with a purchase timestamp between the saved watermark minus a "
        "7-day overlap window and the end of the current cutoff date; the "
        "cutoff itself moves forward 30 days each run by default, capped "
        "at the last real order date. The watermark is the latest purchase "
        "timestamp loaded so far. The load itself is an upsert on order_id "
        "inside one transaction: the rows already present for the pulled "
        "orders are deleted and reinserted together with their items, so "
        "re-pulling the overlap window on a later run replaces identical "
        "rows rather than duplicating them (decision D20)."
    )
    doc.add_paragraph(
        "All extraction state, the watermark, the current cutoff, and a "
        "row-count reconciliation check (rows extracted must equal rows "
        "loaded, since raw never rejects anything by the project's own "
        "medallion principle) lives inside the same DuckDB file, in a "
        "pipeline schema, so it travels with the data, including into the "
        "scheduled GitHub Actions run (section 7). Every extraction also "
        "writes one manifest entry (source, query, timestamp, record "
        "count) to data/raw/manifest.json, and the two APIs are pulled "
        "once and loaded the same way the Olist CSVs are, via a "
        "load_into_duckdb() step added to each extractor, since both cover "
        "a fixed historical range rather than growing over time (decision "
        "D18)."
    )


# ---------------------------------------------------------------------------
# Section 6: Transformation and data quality
# ---------------------------------------------------------------------------
def section_transformation(doc):
    h1(doc, 6, "Transformation and Data Quality")
    doc.add_paragraph(
        "All transformation and testing is a dbt project (the project's "
        "other required extension), laid out in four layers: staging "
        "(1:1 per source table, rename and dedup only), silver (conform: "
        "standardize values, null out placeholders, flag invalid rows, "
        "join in descriptive attributes), and gold split into dimensions "
        "and facts (decision D12). source() is used for every raw table "
        "and ref() for everything downstream, so nothing hardcodes a table "
        "name."
    )
    doc.add_paragraph(
        "Every run executes dbt seed, dbt run, dbt snapshot (the History "
        "extension), a second dbt run so the models that depend on the "
        "snapshot's output pick it up, and finally dbt test. As of the "
        "last full run, the project has 122 automated checks: 121 pass and "
        "one real warning fires on every run (8 orders whose status says "
        "delivered but carry no delivery date, discussed below), with zero "
        "errors."
    )
    h2(doc, "Three severities, used for real")
    bullet(
        doc,
        "duplicate keys, broken referential integrity, accepted-value "
        "violations. 0 failures today across every table.",
        "stop (the default)",
    )
    bullet(
        doc,
        "8 orders whose status says delivered but have no delivery date. "
        "silver_orders already treats these as not delivered either way, "
        "so nothing downstream is at risk, but it is worth a human's "
        "attention, so a dedicated test (warn_delivered_status_without_"
        "date.sql) logs it and lets the run continue rather than failing "
        "the build over something harmless.",
        "warn",
    )
    bullet(
        doc,
        "quality.quarantine_orders and quality.quarantine_order_items are "
        "real tables, each row with a reason column, not just a test. "
        "fact_order_item excludes anything listed in either table "
        "entirely, and a dedicated test confirms none leak through. Today "
        "that is 6 real orders (a delivery date recorded on an order whose "
        "status says it was never delivered, a genuine conflict rather "
        "than a gap) and 0 order items (no negative price or freight_value "
        "has shown up, though the rule is defined and tested either way). "
        "Quarantining these drops fact_order_item from 112,650 to 112,643 "
        "rows, a real, measured effect, not a cosmetic flag.",
        "quarantine",
    )
    doc.add_paragraph(
        "A fourth category of date problem, two checks the project "
        "defined up front (an order delivered before it was purchased, or "
        "an estimated delivery date before the purchase date), currently "
        "matches zero rows; the checks and the quarantine rule they feed "
        "stay in place regardless, so a future re-extraction that does hit "
        "one is caught rather than silently passed through (decision D19, "
        "D23)."
    )
    doc.add_paragraph(
        "Two further profiling findings shaped the silver layer directly: "
        "the customer_unique_id collapse (decision D15, section 4) and the "
        "product category translation fallback (decision D16, section 4). "
        "In both cases the choice was to name the gap rather than quietly "
        "drop the affected rows, consistent with the project's broader "
        "data-quality stance: a known limitation, called out, is far "
        "better than an invisible one."
    )


# ---------------------------------------------------------------------------
# Section 7: Running and reliability
# ---------------------------------------------------------------------------
def section_running(doc):
    h1(doc, 7, "Running and Reliability")
    note(
        doc,
        "Draft note: this section covers the scheduling/run_pipeline work "
        "Christ built. Please review and adjust the voice/detail to match "
        "how you would explain your own work.",
    )
    doc.add_paragraph(
        "The whole pipeline runs from one command, python run_pipeline.py: "
        "make sure the operational database and both APIs are loaded, "
        "extract the next window of orders, reconcile rows extracted "
        "against rows loaded, run dbt (seed, run, snapshot, run, test), "
        "count anything quarantined, and write one row to pipeline.run_log "
        "either way, including when the run fails. A failed run still "
        "produces a logged, inspectable row rather than silently vanishing."
    )
    doc.add_paragraph(
        "A GitHub Actions workflow (.github/workflows/pipeline.yml) runs "
        "this daily at 05:17 UTC, with permissions restricted to "
        "contents: read and a concurrency guard so two runs never overlap. "
        "Since each run needs the previous run's watermark to know where "
        "to pick up, the workflow restores data/warehouse.duckdb from a "
        "cache keyed on the run id before running, and saves it again "
        "after. This was not just configured and left untested: the "
        "workflow was triggered by hand from the Actions tab once the "
        "repository secret it needs (KAGGLE_API_TOKEN) was added, and the "
        "resulting run_log row was confirmed directly: status success, "
        "cutoff advanced to 2016-10-03, 28 rows extracted, 28 loaded, 0 "
        "quarantined, a genuine cold start with no cached warehouse yet, "
        "not a local-only claim."
    )
    doc.add_paragraph(
        "Idempotency, a hard project rule, is proven directly rather than "
        "argued for: scripts/prove_idempotency.py runs the pipeline twice "
        "in a row (once to catch the data up fully, once more at the same "
        "cutoff) and compares a row count and a content hash for every "
        "table across both runs. The most recent run of this proof shows "
        "every table in the project, raw, staging, silver, gold, and the "
        "two quarantine tables, identical across both runs (see "
        "docs/proof/idempotency_run.txt)."
    )


# ---------------------------------------------------------------------------
# Section 8: Results
# ---------------------------------------------------------------------------
def section_results(doc):
    h1(doc, 8, "Results")
    doc.add_paragraph(
        "Across the full dataset, 110,189 order items actually reached a "
        "customer, and 6.59 percent of them arrived after the promised "
        "date. The dashboard breaks that single number down three ways, "
        "matching the three parts of the original question."
    )
    h2(doc, "By month")
    figure(doc, SCREENSHOTS_DIR / "dashboard_1.png", "Figure 3. Late rate by purchase month.")
    doc.add_paragraph(
        "Lateness is not flat over time: it climbs sharply in late 2017 "
        "and again in early 2018, reaching an 18 percent late rate in "
        "2018-03, the worst month in the data, before falling back down. "
        "Months with fewer than 100 delivered items (the first and last "
        "slivers of the order history) are deliberately left off this "
        "chart, since a handful of items would otherwise plot as a "
        "misleading 0 or 100 percent, and are shown in the table beneath "
        "it instead (decision D19)."
    )
    h2(doc, "By product category")
    figure(doc, SCREENSHOTS_DIR / "dashboard_2.png", "Figure 4. Late rate by product category.")
    doc.add_paragraph(
        "Among categories with at least 30 delivered items, "
        "furniture_mattress_and_upholstery (13.5 percent), home_comfort_2 "
        "(13.3 percent) and audio (11.6 percent) run latest; "
        "diapers_and_hygiene and party_supplies had zero late deliveries "
        "in the data, and construction_tools_safety and flowers were under "
        "3 percent. The chart can be sorted either by rate or by volume, "
        "since the categories that run latest are not always the ones "
        "that matter most by sheer order count."
    )
    h2(doc, "By region, and the holiday question")
    figure(doc, SCREENSHOTS_DIR / "dashboard_3.png", "Figure 5. Late rate by region, holiday vs. non-holiday.")
    doc.add_paragraph(
        "This is the chart that answers the second half of the question "
        "directly, and the honest answer is: not really, at least not in "
        "the direction expected. Grouped by seller region, holiday "
        "purchase dates show a late rate at or slightly below the "
        "non-holiday rate in every region with enough volume to judge "
        "(Southeast 6.3 versus 6.9 percent, South tied at 4.9 percent, "
        "Northeast 7.1 versus 7.9 percent, Central-West 2.1 versus 4.8 "
        "percent). The chart can be toggled to group by customer region "
        "instead of seller region, which tells a similar story. This does "
        "not rule out a holiday effect entirely: the reasonable "
        "interpretation is that sellers and carriers already plan around "
        "well-known public holidays, so the slowdown that intuition "
        "expects may already be absorbed into normal operations rather "
        "than showing up as an extra penalty on top."
    )
    h2(doc, "The seller tier picture")
    doc.add_paragraph(
        "Of the 3,095 real sellers, 2,392 currently carry a Good on-time "
        "tier, 401 Average, 177 Poor, and 125 have not yet delivered enough "
        "orders to be rated. Because dim_seller tracks this as a Type-2 "
        "dimension (section 4), the data supports a further question the "
        "static dump alone could not answer on its own: whether a seller's "
        "orders tend to run later once that seller has already drifted "
        "into a Poor tier, not just whether a Poor seller exists today. "
        "That comparison is a natural next addition to the dashboard "
        "(section 9)."
    )


# ---------------------------------------------------------------------------
# Section 9: Limitations and next steps
# ---------------------------------------------------------------------------
def section_limitations(doc):
    h1(doc, 9, "Limitations and Next Steps")
    bullet(
        doc,
        "Olist's dataset is a closed 2016-2018 snapshot. The daily cutoff "
        "that simulates a live feed is a deliberate simplification (D6, "
        "D20): an order bought before the cutoff but delivered after it "
        "already shows its real delivery date in the data, which a truly "
        "live feed would not know yet.",
        "Simulated, not live, data",
    )
    bullet(
        doc,
        "122 repeat customers have genuinely conflicting state or city "
        "across their own orders; the project resolves this with a fixed, "
        "documented tie-break (lowest customer_id) rather than a "
        "recency-based rule, since recency would require a dimension "
        "model to depend on fact-grain data (D15). A production system "
        "with a real customer-profile table would not need this "
        "trade-off.",
        "An address tie-break, not a guess at the truth",
    )
    bullet(
        doc,
        "A handful of real data gaps are named rather than hidden: 623 "
        "products with no usable English category (D16), 125 sellers with "
        "no tier yet, 8 orders with a warn-level date inconsistency. None "
        "of these are defects in the pipeline; they are the dataset being "
        "imperfect, honestly surfaced instead of smoothed over.",
        "Known, named data gaps",
    )
    bullet(
        doc,
        "Quarantine currently catches 6 orders and 0 order items, because "
        "the Olist dump is, on the whole, clean data. The mechanism and "
        "its tests are real and exercised (D23), but a noisier production "
        "feed would be a better test of the quarantine path's resilience "
        "than this dataset can offer.",
        "Quarantine is lightly exercised by this dataset",
    )
    bullet(
        doc,
        "A dbt snapshot's check strategy timestamps a brand new version "
        "with wall-clock time, not a date meaningful to 2016-2018 orders. "
        "The project backdates each seller's first known tier to "
        "1900-01-01 so real historical orders still fall inside it (D21), "
        "a one-line, clearly documented fix rather than a flaw to hide.",
        "A backdating fix in the History extension",
    )
    bullet(
        doc,
        "Natural extensions: a seller-tier-over-time chart (late rate "
        "split by the tier a seller was in at the time of the order, not "
        "just today); a date-range filter on the dashboard; alerting off "
        "pipeline.run_log when a scheduled run fails; and widening the "
        "Frankfurter pull if the project's date range ever grows.",
        "Next steps",
    )


# ---------------------------------------------------------------------------
# Section 10: Contributions and AI disclosure
# ---------------------------------------------------------------------------
def section_contributions(doc):
    h1(doc, 10, "Contributions and AI Disclosure")
    h2(doc, "Contributions")
    doc.add_paragraph(
        "The two of us split the remaining engineering work into two "
        "tracks after the shared Milestone 0 extraction work, converging "
        "once to wire the fact table's remaining keys together."
    )
    bullet(
        doc,
        "the core order pipeline end to end: staging and silver for "
        "orders and order items, the base date dimension, a minimal fact "
        "table, the incremental watermark/overlap/cutoff extraction "
        "design, the run_log table, the GitHub Actions scheduling, and the "
        "project's pytest suite.",
        "Christ",
    )
    bullet(
        doc,
        "the remaining dimensions (product, customer, seller), both "
        "public APIs end to end, the History/SCD2 extension on dim_seller, "
        "the data-quality quarantine mechanism, the two diagrams, the "
        "dashboard's three charts, and the final integration of all "
        "foreign keys into the fact table.",
        "Adam",
    )
    doc.add_paragraph(
        "Both of us can speak to any part of the project for the "
        "Questions portion of the presentation, not only the track we each "
        "built."
    )
    h2(doc, "AI disclosure")
    note(
        doc,
        "[Placeholder, write this together before submitting: state "
        "plainly and specifically whether and how an AI coding assistant "
        "was used anywhere in this project (e.g. CLAUDE.md's own "
        "engineering-reference style, code scaffolding, debugging help, "
        "drafting this report), since the rubric asks for this disclosure "
        "directly, and it should come from the two of you rather than be "
        "written for you. Keep it accurate and specific rather than a "
        "generic line either way.]",
    )


def main() -> None:
    doc = Document()
    for section in doc.sections:
        section.left_margin = Inches(0.9)
        section.right_margin = Inches(0.9)
        section.top_margin = Inches(0.6)
        section.bottom_margin = Inches(0.6)

    set_default_font(doc)
    build_cover_page(doc)

    section_question(doc)
    section_sources(doc)
    section_architecture(doc)
    section_data_model(doc)
    section_extraction(doc)
    section_transformation(doc)
    section_running(doc)
    section_results(doc)
    section_limitations(doc)
    section_contributions(doc)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUT_PATH))
    print(f"Wrote {OUT_PATH}")


if __name__ == "__main__":
    main()

"""Build docs/report.docx: the final project report.

The text lives here so the report can be rebuilt after the pipeline or the
warehouse numbers change. The generated .docx can also be edited directly
in Word, but a rebuild overwrites those edits.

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

    add_centered(
        doc, "Course: DSC 620 - Data Engineering Course Project", 12, bold=True
    )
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
        note(
            doc,
            f"[Image not found: {path.name}. Re-run the generator script before submitting.]",
        )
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
        "The question matters because late delivery is a failure that a "
        "marketplace can act on: it can coach or drop underperforming "
        "sellers, plan extra carrier capacity around known holiday periods, "
        "and set customer expectations differently for categories or "
        "regions that run late more often."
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
                "One request per year, Brazil's public holidays for that year",
                "10 years pulled (2015-2024), 140 distinct holiday dates "
                "after collapsing same-day regional holidays",
                "Free public API",
            ),
            (
                "Frankfurter exchange rates",
                "API (no key)",
                "One request for a date range, BRL to USD",
                "647 quoted daily rates: 563 cover 2016-09-01 to 2018-11-12 "
                "(the order history) and 84 are left over from the "
                "proposal's 2023 test pull. Silver expands them to 2,431 "
                "calendar days by carrying the last rate forward over "
                "weekends, bank holidays and the gap before 2023",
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
        "date rather than a single flat rate, since the BRL/USD rate moved "
        "by more than 25 percent between its low and its high over the "
        "two years of orders. Only the rates inside the order history are "
        "ever used by the fact table (decision D22)."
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
    figure(
        doc,
        SCHEMA_PNG,
        "Figure 2. The star schema: fact_order_item and its four dimensions.",
    )
    doc.add_paragraph(
        "Every dimension carries an explicit unknown-member row (natural "
        "key '-1', or 19000101 for dim_date) rather than leaving a "
        "foreign key NULL when a match is missing, so that a not-null or "
        "relationships test failing is always a real bug, never background "
        "noise (pattern 3.6 in the project's build reference, CLAUDE.md). The "
        "fact's three date keys, product key, customer key and seller key "
        "all resolve to a real dimension row, confirmed directly against "
        "the warehouse, never to NULL."
    )
    h2(doc, "dim_date")
    doc.add_paragraph(
        "801 rows: one per calendar date from 2016-09-04 to 2018-11-12 "
        "(800 dates) plus the unknown member. Carries is_weekend and "
        "is_brazil_holiday (31 of the 800 dates are flagged, sourced from "
        "Nager.Date), and the usual year/quarter/month breakdown."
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
    doc.add_paragraph(
        "Olist's dataset is a static historical dump, so a daily scheduled "
        "run against it would load nothing new after the first day. To make "
        "the incremental extraction and the Scheduling extension meaningful, "
        "the pipeline simulates a daily feed: each run moves a cutoff date "
        "forward and only lets the orders up to that date into the rest of "
        "the pipeline, as if they had just arrived (decision D6)."
    )
    doc.add_paragraph(
        "raw_operational holds the full dump exactly as downloaded and is "
        "never modified. A separate extraction step, "
        "src/extract/olist_incremental.py, reads from it with SQL and writes "
        "into a second schema, raw, for the two tables that grow over time: "
        "raw.orders and raw.order_items. Each run takes the orders whose "
        "purchase timestamp falls between the saved watermark minus a 7-day "
        "overlap window and the end of the cutoff date. The cutoff moves "
        "forward 30 days per run by default and stops at the last real "
        "order date. The watermark is the latest purchase timestamp loaded "
        "so far. The load is an upsert on order_id in a single transaction: "
        "the rows already in raw for the pulled orders are deleted and "
        "reinserted together with their items. Re-pulling the overlap "
        "window on a later run therefore replaces identical rows and never "
        "duplicates them (decision D20)."
    )
    doc.add_paragraph(
        "The extraction state lives in the same DuckDB file, in a pipeline "
        "schema: the watermark, the current cutoff, and a check that rows "
        "extracted equal rows loaded (raw never rejects rows, following the "
        "medallion principle). Keeping the state in the warehouse file means "
        "it travels with the data, including into the scheduled GitHub "
        "Actions run (section 7). Each extraction also appends one entry to "
        "data/raw/manifest.json with the source, query, timestamp and record "
        "count. The two APIs are pulled once and loaded into DuckDB the same "
        "way as the Olist CSVs, through a load_into_duckdb() step in each "
        "extractor, because both cover a fixed historical range and do not "
        "grow over time (decision D18)."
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
        "last full run, the project has 97 automated dbt tests: 96 pass and "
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
    doc.add_paragraph(
        "The whole pipeline runs with one command, python run_pipeline.py. "
        "It makes sure the operational database and both APIs are loaded, "
        "extracts the next window of orders, checks that rows extracted "
        "equal rows loaded, runs dbt (seed, run, snapshot, run, test), "
        "counts the quarantined rows, and writes one row to "
        "pipeline.run_log. The row is written even when the run fails, so "
        "a failed run leaves a record that can be inspected."
    )
    doc.add_paragraph(
        "A GitHub Actions workflow (.github/workflows/pipeline.yml) runs "
        "the pipeline daily at 05:17 UTC, with read-only repository "
        "permissions and a concurrency guard so two runs never overlap. It "
        "starts by running the pytest suite. Each run needs the previous "
        "run's watermark to know where to continue, so the workflow "
        "restores data/warehouse.duckdb from a cache before the run and "
        "saves it afterwards. After adding the KAGGLE_API_TOKEN repository "
        "secret, we triggered the workflow by hand from the Actions tab and "
        "checked the resulting run_log row: status success, cutoff advanced "
        "to 2016-10-03, 28 rows extracted, 28 loaded, 0 quarantined. That "
        "was a cold start with no cached warehouse."
    )
    doc.add_paragraph(
        "Idempotency is proven by a script rather than assumed. "
        "scripts/prove_idempotency.py runs the pipeline twice in a row (the "
        "first run catches the data up fully, the second runs at the same "
        "cutoff) and compares the row count and a content hash of every "
        "table across both runs. In the latest run every table, from raw to "
        "gold and including the two quarantine tables, was identical "
        "(docs/proof/idempotency_run.txt)."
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
    figure(
        doc,
        SCREENSHOTS_DIR / "dashboard_1.png",
        "Figure 3. Late rate by purchase month.",
    )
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
    figure(
        doc,
        SCREENSHOTS_DIR / "dashboard_2.png",
        "Figure 4. Late rate by product category.",
    )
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
    figure(
        doc,
        SCREENSHOTS_DIR / "dashboard_3.png",
        "Figure 5. Late rate by region, holiday vs. non-holiday.",
    )
    doc.add_paragraph(
        "This is the chart that answers the second half of the question "
        "directly, and the honest answer is: not really, at least not in "
        "the direction expected. Grouped by seller region, holiday "
        "purchase dates show a late rate at or slightly below the "
        "non-holiday rate in the two regions with real volume on holiday "
        "dates: Southeast (6.3 versus 6.9 percent, 2,575 holiday items) "
        "and South (4.9 versus 4.9 percent, 409 holiday items). The "
        "Northeast (7.1 versus 7.9 percent, 42 holiday items) and "
        "Central-West (2.1 versus 4.8 percent, 47 holiday items) gaps "
        "point the same way but rest on too few items to read anything "
        "into, and no significance test was run on any of them. The chart "
        "can be toggled to group by customer region instead of seller "
        "region. The data gives no evidence that holidays make late "
        "deliveries worse; it does not prove they have no effect. One "
        "possible explanation, which we did not test, is that sellers and "
        "carriers already plan around well-known public holidays, so the "
        "slowdown that intuition expects is absorbed into normal "
        "operations rather than showing up as an extra penalty on top."
    )
    h2(doc, "The seller tier picture")
    doc.add_paragraph(
        "Of the 3,095 real sellers, 2,392 currently carry a Good on-time "
        "tier, 401 Average, 177 Poor, and 125 have not yet delivered enough "
        "orders to be rated. dim_seller is built as a Type-2 dimension "
        "(section 4) and the point-in-time join from the fact table works, "
        "but in the warehouse behind these numbers every seller has exactly "
        "one version. It was caught up to the last order date in a single "
        "run, so no tier change was ever recorded. Tier changes only appear "
        "when the scheduled runs accumulate day by day. The question of "
        "whether orders run later once a seller has already drifted into a "
        "Poor tier is therefore not answered here; it is the main next step "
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
        "already shows its real delivery date in the data, which a live "
        "feed would not know yet.",
        "Simulated, not live, data",
    )
    bullet(
        doc,
        "The History extension is built and tested, but in the warehouse "
        "used for this report every seller has a single version, because "
        "the data was caught up in one run. The tier changes that make the "
        "Type-2 history informative only appear as scheduled runs "
        "accumulate, so we cannot yet say whether late deliveries are "
        "concentrated among sellers who were already rated Poor at the "
        "time.",
        "No tier changes recorded yet",
    )
    bullet(
        doc,
        "The question asks which sellers cause late deliveries. The "
        "dashboard answers it by seller region and, in this report, by "
        "tier; it does not rank individual sellers.",
        "No per-seller ranking",
    )
    bullet(
        doc,
        "122 repeat customers have conflicting state or city across their "
        "own orders. The project resolves this with a fixed tie-break "
        "(lowest customer_id) rather than a recency-based rule, since "
        "recency would make a dimension model depend on fact-grain data "
        "(D15). A system with a real customer-profile table would not need "
        "this trade-off.",
        "An address tie-break",
    )
    bullet(
        doc,
        "623 products have no usable English category (D16), 125 sellers "
        "have no tier yet, and 8 orders trigger a warn-level date "
        "inconsistency. These come from the dataset, not from defects in "
        "the pipeline, and each one is named in the data and the tests.",
        "Known data gaps",
    )
    bullet(
        doc,
        "Quarantine currently catches 6 orders and 0 order items, because "
        "the Olist dump is fairly clean. The mechanism and its tests are "
        "exercised (D23), but a noisier feed would test the quarantine "
        "path harder than this dataset can.",
        "Quarantine is lightly exercised",
    )
    bullet(
        doc,
        "A dbt snapshot's check strategy timestamps a new version with "
        "wall-clock time, not a date from the 2016-2018 orders. The "
        "project backdates each seller's first known tier to 1900-01-01 so "
        "historical orders still fall inside it (D21). The 2023 rows left "
        "in the FX table from the proposal's test pull are never used by "
        "the fact table (D22).",
        "Two documented workarounds",
    )
    bullet(
        doc,
        "A seller-tier-over-time chart (late rate by the tier a seller was "
        "in at the time of the order); a per-seller ranking; a date-range "
        "filter on the dashboard; alerting from pipeline.run_log when a "
        "scheduled run fails; and a significance test on the holiday "
        "comparison.",
        "Next steps",
    )


# ---------------------------------------------------------------------------
# Section 10: Contributions and AI disclosure
# ---------------------------------------------------------------------------
def section_contributions(doc):
    h1(doc, 10, "Contributions and AI Disclosure")
    h2(doc, "Contributions")
    doc.add_paragraph(
        "After the shared Milestone 0 extraction work, we split the "
        "engineering into two tracks. Once both tracks were merged, Adam "
        "wired the fact table's remaining keys together."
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
    doc.add_paragraph(
        "We used an AI coding assistant, Claude Code (Anthropic), "
        "throughout this project. We planned the work together first: the "
        "design in CLAUDE.md and docs/DESIGN.md, the decision log, and the "
        "split into two tracks. Each of us then directed the assistant to "
        "implement our own track against that plan. We did not accept its "
        "output as it came. We refined it step by step, ran it, checked it "
        "against the data and the plan, and pushed back where it fell "
        "short. Every design decision is logged in docs/decisions.md with "
        "the alternatives we rejected."
    )
    doc.add_paragraph("Two examples of that back-and-forth:")
    bullet(
        doc,
        "The plan called for a simulated daily feed with a moving cutoff "
        "and a watermark. The first way of building it left the dbt models "
        "reading the full operational database, so the watermark limited "
        "nothing: every model could still see every order. We reworked it "
        "so that a separate extraction step pulls from raw_operational "
        "with SQL into a new raw schema, with the watermark, cutoff and "
        "overlap window stored in the warehouse. We rejected an "
        "append-only raw layer, a JSON state file and a cutoff inside dbt "
        "(D20).",
        "Incremental feed (Christ)",
    )
    bullet(
        doc,
        "The dbt snapshot for the seller dimension stamped each new "
        "version with the wall-clock time of the run, not a 2016-2018 "
        "order date, so nearly every order would have fallen back to the "
        "unknown seller. We considered a timestamp strategy built from "
        "order dates and rejected it, because its value does not increase "
        "between runs in the way dbt needs. We backdated each seller's "
        "first version to 1900-01-01 instead and documented it (D21).",
        "Seller history (Adam)",
    )
    doc.add_paragraph(
        "On the last day we also had the assistant cross-check this report "
        "against the warehouse. It found a wrong test count (97 dbt tests, "
        "not 122), an overstated holiday finding, and a few inaccurate "
        "figures in the sources and data model sections, and we corrected "
        "them. The report itself was drafted and edited with the "
        "assistant's help and reviewed by both of us. The question, the "
        "choice of sources, the design decisions and the interpretation of "
        "the results are ours, and so is responsibility for the code and "
        "the content of this report."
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

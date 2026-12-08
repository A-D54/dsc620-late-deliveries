# Late Deliveries in a Brazilian E-Commerce Marketplace

**Course:** DSC 620 – Data Engineering, Lebanese American University (pair project)
**Team:** Adam Dandan (ID: 202207867) and Christ Trad (ID: 202506185)

## Question

Which product categories, sellers and regions cause the most late deliveries in the
Olist marketplace, and do public holidays make lateness worse?

## Sources

| # | Source | Type | Access |
|---|---|---|---|
| 1 | Olist Brazilian e-commerce (Kaggle) | relational database | CSV download, loaded into DuckDB as the operational store, extracted with SQL incrementally by order date |
| 2 | Nager.Date public holidays (Brazil) | API | `https://date.nager.at/Api`, no key |
| 3 | Frankfurter FX (BRL→USD) | API | `https://frankfurter.dev/`, no key |

## Architecture

Bronze (raw files in `data/raw/`) to staging + silver (dbt, conform the data)
to gold/dimensions + gold/facts (dbt, star schema) to the Dash dashboard. One
DuckDB file (`data/warehouse.duckdb`) with the schemas `raw_operational` (the
store's database), `raw` (incremental extract), `staging`, `silver`, `gold` and
`pipeline` (watermark and `run_log`). See [`CLAUDE.md`](CLAUDE.md) and
[`docs/DESIGN.md`](docs/DESIGN.md) for the full design and the reasoning
behind it.

## How to run

```bash
pip install -r requirements.txt
cp .env.example .env   # fill in your own Kaggle API token: kaggle.com/settings
python run_pipeline.py
python dashboard/app.py
```

`run_pipeline.py` loads all three sources on a fresh machine (Olist via Kaggle,
then Brazil holidays from Nager.Date and BRL->USD rates from Frankfurter, both
pulled once since they cover a fixed historical range, see D18), extracts the
next window of orders, runs `dbt seed`, `dbt run`, `dbt snapshot` (the seller
History extension) and `dbt test`, and writes one row to `pipeline.run_log`.
Each run moves a simulated cutoff date forward by 30 days, so a new slice of
orders arrives, and re-pulls the last 7 days as an overlap (decision D20).

```bash
python run_pipeline.py --no-advance   # same cutoff again, changes nothing
python run_pipeline.py --full         # load everything up to the last order
python scripts/prove_idempotency.py   # runs both and compares every table
python -m pytest                      # unit tests
```

Every run writes a log to `logs/` and one row to `pipeline.run_log`, and exits
with a non-zero code if a step or a dbt test fails. A GitHub Actions workflow
(`.github/workflows/pipeline.yml`) runs it daily and needs a `KAGGLE_API_TOKEN`
repository secret.

`data/` is gitignored (rebuilt by re-running the above, never synced through
git), so the first time you set this up on a machine, `run_pipeline.py` loads
Olist for you. If `data/raw/olist/*.csv` isn't already there and
`KAGGLE_API_TOKEN` is set, it downloads the dataset via the Kaggle API.
Otherwise, download it manually from
[kaggle.com/datasets/olistbr/brazilian-ecommerce](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)
and extract the CSVs into `data/raw/olist/` yourself first.

## Screenshot

Late rate by purchase month:

![Late rate by purchase month](docs/screenshots/dashboard_1.png)

Late rate by product category, sortable by rate or by volume:

![Late rate by product category](docs/screenshots/dashboard_2.png)

Late rate by region, holiday vs. non-holiday purchase dates:

![Late rate by region, holiday vs non-holiday](docs/screenshots/dashboard_3.png)

Seller reliability over time, the History extension, interactive (not one of
the three required charts, a bonus fourth panel):

![Seller reliability over time](docs/screenshots/dashboard_4.png)

## Repository layout

```
├── CLAUDE.md          standing design/engineering context
├── src/extract/        one module per source
├── src/transform/       empty, kept as a placeholder; see note below
├── src/quality/         empty, kept as a placeholder; see note below
├── src/load/            run_log + the row-count reconciliation check
├── dbt/                 dbt project: staging -> silver -> gold/{dimensions,facts},
│                          plus seeds, snapshots, macros, YAML tests
├── dashboard/app.py     the Dash app
├── tests/               pytest unit tests
├── scripts/             idempotency proof, diagrams, report build
└── docs/                design doc, decision log, worklog, tasks, report, slides
    ├── report.pdf            the final report (LaTeX source in docs/report/)
    ├── report_appendix.pdf   supplementary detail, not part of the graded report
    ├── slides.pdf            the presentation (source and speaker script in docs/slides/)
    └── slides/               slides.tex, script.md (who says what), qa.md (questions drill)
```

`src/transform/` and `src/quality/` are empty on purpose, kept as `.gitkeep`
placeholders matching the layout `CLAUDE.md` originally planned. Both jobs
ended up fully inside the dbt project instead: transformation is
`dbt/models/staging/` and `dbt/models/silver/`, and data quality is
`dbt/models/quality/` (the two quarantine tables) plus the dbt tests
themselves (severities: stop, warn, quarantine). The dbt extension
(`CLAUDE.md` 3.9) absorbs the whole Transform and Test phases, so no
hand-rolled Python was ever needed for either.

## Building the report

The report is LaTeX (`docs/report/`). Every number, table and chart series in it
is generated from the warehouse by `scripts/report_data.py`, so the text cannot
drift from the data. With a LaTeX distribution that provides `latexmk` installed:

```bash
python scripts/build_report.py   # regenerates the numbers, compiles both PDFs,
                                 # fails if the report exceeds 12 pages
```

Without a warehouse (`data/` is gitignored) the build uses the committed
fragments in `docs/report/generated/`, so the PDFs can still be rebuilt.

## Working together

Everything that keeps the two of us (and our AI tools, if used) in sync lives
in the repo, not in chat: `CLAUDE.md` for the stable design, `docs/decisions.md`
for dated decisions, `docs/worklog.md` for session-by-session progress, and
`docs/tasks.md` for what's claimed and what's still open. Pull, read those,
claim a task, do the work, log it, push. See `CLAUDE.md` §8 for the full
protocol.

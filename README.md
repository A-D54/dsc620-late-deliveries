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
DuckDB file (`data/warehouse.duckdb`), four schemas: `raw_operational`,
`staging`, `silver`, `gold`. See [`CLAUDE.md`](CLAUDE.md) and
[`docs/DESIGN.md`](docs/DESIGN.md) for the full design and the reasoning
behind it.

## How to run

> **Status: partially runnable.** `run_pipeline.py` is still a stub (not
> wired up yet, see `docs/tasks.md`), so for now run these steps directly.
> Once that's done, this collapses to one command.

```bash
pip install -r requirements.txt
cp .env.example .env   # fill in your own Kaggle API token: kaggle.com/settings

# Extract: pulls real data into data/raw/ and loads Olist into DuckDB.
# Deterministic: you get the same data regardless of who runs this or when.
python -m src.extract.olist_db
python -m src.extract.holidays_api
python -m src.extract.fx_api

# Transform + load: builds the star schema in data/warehouse.duckdb
dbt build --project-dir dbt --profiles-dir dbt

python dashboard/app.py
```

`data/` is gitignored (rebuilt by re-running the above, never synced through
git), so the first time you set this up you need to run the extraction
steps yourself, even on a machine that already has the rest of the repo.
For Olist specifically: if `data/raw/olist/*.csv` isn't already there and
`KAGGLE_API_TOKEN` is set, the script downloads it automatically via the
Kaggle API. Otherwise, download the dataset manually from
[kaggle.com/datasets/olistbr/brazilian-ecommerce](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)
and extract the CSVs into `data/raw/olist/` yourself first.

## Screenshot

> TODO, add once the dashboard exists.

## Repository layout

```
├── CLAUDE.md          standing design/engineering context
├── src/extract/        one module per source
├── src/transform/       staging + joins (where not handled by dbt)
├── src/quality/         data tests + quarantine
├── src/load/            schema + idempotent loading
├── dbt/                 dbt project: staging -> silver -> gold/{dimensions,facts},
│                          plus seeds, snapshots, macros, YAML tests
├── dashboard/app.py     the Dash app
├── tests/               pytest unit tests
└── docs/                design doc, decision log, worklog, tasks, report, slides
```

## Working together

Everything that keeps the two of us (and our AI tools, if used) in sync lives
in the repo, not in chat: `CLAUDE.md` for the stable design, `docs/decisions.md`
for dated decisions, `docs/worklog.md` for session-by-session progress, and
`docs/tasks.md` for what's claimed and what's still open. Pull, read those,
claim a task, do the work, log it, push. See `CLAUDE.md` §8 for the full
protocol.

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

Bronze (raw files in `data/raw/`) → Silver (dbt staging models) → Gold (dbt marts,
star schema) → Dash dashboard. One DuckDB file (`data/warehouse.duckdb`) with the
schemas `raw_operational` (the store's database), `raw` (incremental extract),
`staging`, `silver`, `gold`, and `pipeline` (watermark and `run_log`). See [`CLAUDE.md`](CLAUDE.md) and [`docs/DESIGN.md`](docs/DESIGN.md)
for the full design and the reasoning behind it.

## How to run

> **Status:** the order pipeline runs end to end. The product, customer and
> seller dimensions, the two APIs and the other charts are still being added.

```bash
pip install -r requirements.txt
cp .env.example .env   # put your Kaggle API token in KAGGLE_API_TOKEN
python run_pipeline.py
python dashboard/app.py
```

Each run moves a simulated cutoff date forward by 30 days, so a new slice of
orders arrives, and re-pulls the last 7 days as an overlap (decision D16).
The first run downloads Olist from Kaggle; later runs reuse the database.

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

## Screenshot

> TODO — add once the dashboard exists.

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
claim a task, do the work, log it, push — see `CLAUDE.md` §8 for the full
protocol.

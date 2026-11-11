# Late Deliveries in a Brazilian E-Commerce Marketplace

**Course:** DSC 620 – Data Engineering, Lebanese American University (pair project)
**Team:** [Name, ID] and [Partner name, ID]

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
star schema) → Dash dashboard. One DuckDB file, three schemas: `raw_operational`,
`staging`, `marts`. See [`CLAUDE.md`](CLAUDE.md) and [`docs/DESIGN.md`](docs/DESIGN.md)
for the full design and the reasoning behind it.

## How to run

> **Status: not yet runnable end to end.** This section will be filled in as the
> pipeline is built.

```bash
pip install -r requirements.txt
cp .env.example .env   # fill in your Kaggle credentials
python run_pipeline.py
python dashboard/app.py
```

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
└── docs/                design doc, decision log, worklog, report, slides
```

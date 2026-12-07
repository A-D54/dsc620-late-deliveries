# DSC 620 Data Engineering Project: Engineering Reference

> **Picking this up cold (including via an AI coding assistant)? Read in this
> order:** this file, then `docs/DESIGN.md`, then `docs/decisions.md`, then
> the latest entry in `docs/worklog.md`, then `docs/tasks.md` to see what's
> claimed and what's open. Don't start on anything in `tasks.md` without
> claiming it there first. See §8.
>
> Our working reference for this project: read this first, then
> `docs/DESIGN.md` for the detailed design and `docs/decisions.md` for the
> decision history.
>
> It lays out the **data-engineering patterns** we're following (medallion
> layering, SCD2, star-schema modeling, idempotent/incremental loading,
> data-quality gates, dbt conventions), standard practice (Kimball
> dimensional modeling + the Databricks medallion architecture + dbt
> conventions), and maps each one onto this specific project.

---

## 0. The project in one paragraph

Build a small, correct, tested, reproducible data pipeline that answers one real
question about an online store's **late deliveries**, using the Olist Brazilian
e-commerce dataset as the operational source plus two public APIs. Extract to an
untouched raw layer, transform and test through staging, load a star schema, and
serve the answer in a Dash app. One command runs the whole pipeline; running it
twice changes nothing. This is a **pair** project (larger scope). What is graded
is the engineering, not the volume: a few thousand rows per source is plenty.

**The question:** Which product categories, sellers and regions cause the most
late deliveries, and do public holidays make it worse?

**Deadlines:** proposal 2026-11-14; final repo (tagged `v1.0`) + report + slides
2026-12-08 09:00; presentation 2026-12-08 to 12-11.

---

## 1. Sources (3 sources, at least 2 types, at least one API)

| # | Source | Type | Access | Changes over time | Terms |
|---|---|---|---|---|---|
| 1 | **Olist Brazilian e-commerce** (9 related tables) | relational database | Download CSVs from Kaggle (free account), load into **DuckDB** (schema `raw_operational`) as the store's *operational database*, then extract from it with **SQL, incrementally by order date** | Static dump, but we **simulate** arrival by order date (see incremental pattern) | CC BY-NC-SA 4.0 (non-commercial use, attribution, share-alike); a student project is covered |
| 2 | **Nager.Date public holidays** (Brazil) | API | `https://date.nager.at/Api` (no key) | Yearly holiday calendars | Free API |
| 3 | **Frankfurter FX** (ECB rates, BRL→USD) | API | `https://frankfurter.dev/` (no key) | Daily rates | Free API |

Proposal proof requirement: pull **at least 50 real records** from each source
with code before claiming it. For Olist that means: load the CSVs into the DB and
run a `SELECT` returning 50+ rows.

---

## 2. Architecture: the medallion pattern (Bronze → Silver → Gold)

This is the **Databricks medallion architecture**, an industry-standard lakehouse
convention (it is NOT a one-company invention). It maps one-to-one onto the three
layers the rubric demands (raw / staging / warehouse):

| Rubric term | Medallion name | What it is here | Rule |
|---|---|---|---|
| raw layer | **Bronze** | `data/raw/` files + a `manifest` (source, URL/query, time, record count) | **Never edited.** Extracted exactly as received. |
| staging layer | **Silver** | dbt `models/staging/` + `models/silver/` (two dbt layers, one medallion tier; see below) | **Conforms** the data (make it correct and consistent) |
| modeled warehouse | **Gold** | dbt `models/gold/dimensions/` + `models/gold/facts/`: the star schema (1 fact + its dimensions) in DuckDB | **Classifies** the data (business rules, derived fields) |

Governing principle: **"Silver conforms, Gold classifies."** If every consumer
would agree on a value regardless of purpose (typing, dedup, decoding a code to a
label), it belongs in Silver. If it depends on a business rule or threshold
(`is_late`, a performance tier, a holiday flag), it belongs in Gold.

**Silver is itself two dbt layers**, one job each, mirroring standard practice (the
rubric's "one staging table per source" is still satisfied by the first of the
two; the second is additional, not a substitute):
- `models/staging/`, strictly 1:1 with one raw source table. Rename, light type
  casts, and dedup on the natural key (latest-record-wins, pattern 3.1). No joins,
  no business meaning.
- `models/silver/`, the actual "conform" step: standardize values, turn
  placeholders into nulls, flag invalid rows, and joins that attach only
  *descriptive* attributes (e.g. the category-translation join, or the `region`
  seed join onto sellers/customers), never a business threshold.

**Gold is split by table kind**, purely for navigability as the mart grows:
`models/gold/dimensions/` (`dim_date`, `dim_product`, `dim_customer`, `dim_seller`,
plus the `int_seller_on_time_tier` feeder; see 3.7) and `models/gold/facts/`
(`fact_order_item`).

Naming note for the dbt extension: dbt's own house style is `staging` / `marts`
(not bronze/silver/gold). Either vocabulary is fine; pick one and state the
mapping once in the report. In this small project "Bronze" is just the raw files,
not a separate database.

---

## 3. The transferable engineering patterns (and how to apply each here)

Each pattern below is generic practice; the **Apply** line pins it to this project.

### 3.1 Raw accumulation + staging dedup (latest-record-wins)
**Pattern.** The raw layer accumulates every extraction (append-only), so the same
natural key can appear more than once across incremental pulls. The staging model
must dedup to one row per natural key before anything downstream reads it:
```sql
select * from (
  select *, row_number() over (partition by <natural_key> order by <loaded_at> desc) as _rn
  from <raw_source>
) where _rn = 1
```
**Apply.** When you re-extract Olist orders by date window (3.3), an order that was
re-pulled lands twice in raw. `stg_orders` dedups on `order_id` keeping the latest
load. Append-only sources (order_items as events) do not need business-key dedup.

### 3.2 Idempotent loading
**Pattern.** Running the pipeline twice must produce **exactly the same** tables,
never duplicates. Load facts/dims with a key-based `MERGE`/upsert or a full replace
keyed on the natural/surrogate key, never a blind `INSERT`.
**Apply.** `fact_order_item` keyed on (`order_id`, `order_item_id`); dims keyed on
their surrogate keys. The rubric grades this directly ("a second run produces
exactly the same tables"). Prove it in the report with before/after row counts.

### 3.3 Incremental extraction with a watermark + overlap window
**Pattern.** Instead of re-reading everything, store a **watermark** (the max
timestamp/id loaded) and next run pull only rows newer than it, with a small
**overlap window** back from the watermark to catch late/edited rows. Upsert on the
key so overlap re-pulls update, not duplicate.
**Apply.** Watermark on `order_purchase_timestamp`. Because Olist is a static dump,
**simulate** a daily feed: each run advances a cutoff date and only loads orders up
to that cutoff (and re-pulls the last N days as the overlap). This makes the
required "incremental extraction with a saved watermark and overlap window" real,
and it pairs with the Scheduling extension (3.10).
**How it is built (update by Christ, 2026-11-28, see D20).** `src/extract/olist_incremental.py`
pulls from `raw_operational` with SQL into a `raw` schema (`raw.orders`,
`raw.order_items`, each row with `_loaded_at`), as an upsert on `order_id`. The
watermark and cutoff are saved in `pipeline.watermark` and every run writes
`pipeline.run_log`, both inside `data/warehouse.duckdb`. Defaults: the cutoff
moves 30 days per run, the overlap is 7 days. `stg_olist__orders` and
`stg_olist__order_items` read from `raw`, so run models through
`python run_pipeline.py`, not `dbt run` alone. Products, sellers and customers
still read `raw_operational`.

### 3.4 Star schema + fact grain discipline
**Pattern.** Pick ONE explicit grain for the fact table and state it. Every join to
add a dimension attribute must not change the fact row count: **check row counts
before and after every join** (the classic fan-out bug: one order has many items
and many payments).
**Apply.** **Grain = one row per order item** (`order_id` + `order_item_id`). An
order has multiple items (different sellers/products); delivery timing is per order
and is carried onto each item. Do NOT join payments at item grain without
aggregating first (payments are per order, so they fan out). Measures:
`price`, `freight_value`, `delivery_days`, `is_late`, `days_late`.

### 3.5 Conformed dimensions + a date dimension
**Pattern.** Dimensions are shared, reusable descriptive tables. A **date dimension**
(`dim_date`) is mandatory here: one row per calendar date with flags (weekend,
holiday, month, quarter). Facts carry date **keys** (YYYYMMDD integers), not raw
timestamps, and join to `dim_date`.
**Apply.** `dim_date` built from a date spine covering the order range, with a
**`is_brazil_holiday`** flag populated from the Nager.Date API (source 2). This is
how you answer "do public holidays make late deliveries worse": join the fact's
purchase/estimated/delivered date keys to `dim_date` and compare late rates on
holiday vs non-holiday periods.

### 3.6 Unknown-member sentinels
**Pattern.** When a fact's key has no match in a dimension (a gap, a late-arriving
row), FK it to a reserved **unknown-member row** (`'-1'` for a dim, `19000101` for
`dim_date`) rather than NULL, so `not_null`/`relationships` tests stay meaningful (a
failure is a real bug, not background noise).
**Apply.** `union all` a `-1` row into each dimension; map null/out-of-range dates to
`19000101` in the fact's date-key derivation. Consumers filter `where key = '-1'` to
surface data-quality issues.

### 3.7 SCD2 dimension: the **History** extension
**Pattern.** A Type-2 slowly changing dimension keeps history: each version of a
natural key is its own row with `effective_from` / `effective_to` / `is_current`,
and a **surrogate key = hash(natural_key, effective_from)**. A fact joins to the
version **in effect at the event time** (point-in-time join), not the current one:
```sql
left join dim_seller d
  on  f.seller_id  = d.seller_id
  and f.order_date >= d.effective_from
  and (f.order_date < d.effective_to or d.effective_to is null)
```
**Apply (important design note).** Olist's raw dimensions are **static** (a seller's
state never changes in the dump), so SCD2 on a raw attribute would never produce a
second version and the extension would be hollow. Instead, SCD2 a **derived, as-of
attribute**: give `dim_seller` an `on_time_tier` (Good / Average / Poor) computed
from the seller's **rolling on-time rate** as orders accumulate across your
incremental loads. A seller moves between tiers over time; SCD2 records when. Then
the fact joins to the seller's tier **as of the order date**, letting you ask "were
late deliveries concentrated among sellers already trending Poor at the time?" This
is a genuine, meaningful Type-2 dimension and it directly serves the question.
(Keep straight: an order's *status* progressing is a fact/accumulating-snapshot
concept, NOT SCD2. SCD2 is for the descriptive dimension.)

**Implementation.** Split the computation across two layers, per "Silver conforms,
Gold classifies": `models/silver/silver_seller_rolling_on_time_rate.sql` computes
each seller's rolling on-time rate (arithmetic only, no threshold; every consumer
would agree on this number regardless of purpose, so it's Silver). Then
`models/gold/dimensions/int_seller_on_time_tier.sql` bands that rate into
`on_time_tier` (Good/Average/Poor), a real business threshold, hence Gold. Use
dbt's native **snapshot** feature (`dbt/snapshots/`) rather than hand-rolling the
versioning logic: the snapshot targets `int_seller_on_time_tier`, using the
`timestamp`/`check` strategy so dbt auto-generates `dbt_valid_from`/`dbt_valid_to`
and inserts a new row only when the tracked column actually changes. This pairs
naturally with the simulated daily cutoff (3.3/D6): each simulated day's run
re-snapshots, and a tier change only appears in the snapshot history once it
genuinely changes.

### 3.8 Data quality: tests on every run + quarantine + row-count reconciliation
**Pattern.** Tests run on **every** pipeline run, each with a **severity**:
- `stop`: abort the run (e.g. duplicate primary key, broken referential integrity).
- `quarantine`: move the failing rows to a `quarantine` table **with a reason**,
  never silently drop them, and continue.
- `warn`: log and continue.
Test families: unique key, not-null, accepted values, **relationships** (FK), value
ranges, row-count. The pipeline reports **rows extracted / loaded / quarantined**
and the numbers must reconcile.
**Apply.** At least 8 tests for a pair, including a relationships test. Examples:
unique (`order_id`,`order_item_id`); not-null order/seller/product keys; accepted
values on `order_status`; relationship fact→`dim_seller`/`dim_product`/`dim_date`;
range on `delivery_days` (quarantine negatives / absurd values: delivered before
purchased, estimated dates in the far future); `price`/`freight_value` >= 0.

### 3.9 dbt conventions: the **dbt** extension
**Pattern.** Transformations and tests ARE a dbt project:
- Staging models over sources use `{{ source(...) }}`; everything downstream uses
  `{{ ref(...) }}`. Never hardcode table names.
- One model per file. Naming by layer: `models/staging/stg_<source>__<table>`
  (e.g. `stg_olist__orders`); `models/silver/silver_<entity>` (e.g.
  `silver_sellers`, `silver_fx_rates`); `models/gold/dimensions/dim_*` and
  `models/gold/facts/fact_*`.
- Tests live in YAML next to the models (`unique`, `not_null`, `accepted_values`,
  `relationships`), plus a few custom SQL tests for the range/quarantine logic
  (reusable range checks, e.g. "non-negative", live as generic test macros in
  `dbt/macros/`; one-off checks live as singular SQL files in `dbt/tests/`. Note
  this is dbt's own tests folder, distinct from the top-level `tests/` which holds
  pytest unit tests).
- Layer folders: `models/staging/`, `models/marts/` (+ optional `models/intermediate/`).
- `dbt/seeds/`: hand-authored static reference data that isn't pulled from any API.
  Concretely: `br_state_region_map.csv` (Brazil's 27 states mapped to their 5
  official macro-regions), loaded via `dbt seed` and joined into `dim_customer` /
  `dim_seller` to give them a real `region` attribute. This is what actually
  answers the "...and regions..." part of the question; state/city alone don't.
- `dbt/snapshots/`: the History extension's SCD2 mechanism (see 3.7).
- `dbt/profiles.yml` kept **in-repo** (not the dbt default of `~/.dbt/profiles.yml`)
  since DuckDB's connection info is just a file path, not a secret. See D10.
**Apply.** The whole Transform + Test phase becomes the dbt project, so this one
extension also satisfies large parts of the required scope. **Decision (2026-11-11,
see `docs/decisions.md` D7): DuckDB only**, one file (`data/warehouse.duckdb`),
three schemas (`raw_operational`, `staging`, `marts`), `dbt-duckdb` adapter. No
Postgres server to install or keep in sync across the two partners' machines.

### 3.10 Scheduling + a run-log table: the **Scheduling** extension
**Pattern.** The pipeline runs automatically on a schedule (GitHub Actions `cron`),
and **every run writes a row to a `run_log` table**: start, end, rows in, rows
loaded, rows quarantined, status.
**Apply.** A daily GitHub Actions workflow runs `python run_pipeline.py`, which
advances the simulated date cutoff (3.3) so each run ingests the next slice, writes
its `run_log` row, and exits non-zero on a `stop`-severity failure. Pairs naturally
with the same GitHub Actions file you could later use for CI (bonus extension).

### 3.11 One command, logging, a manifest
**Pattern.** A single entrypoint runs extract→transform→test→load, writes a **log**,
and is safe to re-run. Raw extraction writes a **manifest** (what was pulled, when,
how many).
**Apply.** `python run_pipeline.py` is the one command. It writes `logs/run_<ts>.log`
and `data/raw/manifest.json`. The README must let a fresh clone run it end to end.

---

## 4. Recommended repo layout

```
dsc620-late-deliveries/
├── CLAUDE.md                 # this file
├── README.md                 # question, sources, how to run, one screenshot
├── requirements.txt          # pinned versions
├── .env.example              # variable names only, no secrets
├── .gitignore                # excludes .env and data/
├── run_pipeline.py           # one command: extract, transform, test, load
├── src/
│   ├── extract/              # one module per source (olist_db, holidays_api, fx_api)
│   ├── transform/            # (if not using dbt for a step) staging + joins
│   ├── quality/             # data tests + quarantine
│   └── load/                # schema + idempotent loading
├── dbt/                      # the dbt project
│   ├── models/
│   │   ├── staging/           # 1:1 per raw source table: rename + dedup only
│   │   ├── silver/             # conform: standardize, null placeholders, flag
│   │   │                       #   invalid rows, join descriptive attributes
│   │   └── gold/
│   │       ├── dimensions/     # dim_date, dim_product, dim_customer, dim_seller
│   │       │                   #   + int_seller_on_time_tier (feeds the snapshot)
│   │       └── facts/          # fact_order_item
│   ├── seeds/                 # br_state_region_map.csv (hand-authored, not an API)
│   ├── snapshots/              # dim_seller SCD2 (History extension)
│   ├── macros/                 # reusable generic tests (e.g. non-negative)
│   ├── tests/                  # dbt's own singular SQL tests
│   ├── dbt_project.yml
│   └── profiles.yml            # in-repo: no secrets, just a DuckDB file path
├── dashboard/app.py          # Dash app (3 charts, >=2 callbacks)
├── tests/                    # pytest unit tests (>=6 for a pair)
├── docs/
│   ├── DESIGN.md             # the detailed design spec (model, grain, SCD2, rules)
│   ├── decisions.md          # dated decision log (ADR-style)
│   ├── worklog.md            # end-of-session handoff notes
│   ├── architecture.png      # sources -> raw -> staging -> warehouse -> dashboard
│   ├── schema.png            # star schema diagram
│   ├── report/               # LaTeX source of the report and appendix (+ generated/ fragments)
│   ├── report.pdf            # the report (<= 12 pages), built by scripts/build_report.py
│   └── report_appendix.pdf   # supplementary detail, not part of the graded report
└── logs/
```

What is gitignored and therefore does NOT sync between machines: **`data/`** (rebuild
by re-running extraction; it is idempotent) and **`.env`** (copy from `.env.example`
on each machine). Everything else travels via git.

---

## 5. The data model (concrete star schema)

**Fact:** `fact_order_item`. Grain: one order item.
- Keys: `order_id` (degenerate), `order_item_id` (degenerate), `seller_key`
  (SCD2 → `dim_seller`), `product_key` → `dim_product`, `customer_key` →
  `dim_customer`, `purchase_date_key` / `estimated_date_key` /
  `delivered_date_key` → `dim_date`.
- Measures: `price`, `freight_value`, `price_usd`, `freight_usd` (via Frankfurter),
  `delivery_days`, `days_late`.
- Flags/attributes: `is_late`, `is_delivered`, `order_status`.

**Dimensions:**
- `dim_seller`: **SCD2** on derived `on_time_tier` (3.7). Natural key `seller_id`;
  static attrs `seller_state`, `seller_city`, `seller_region` (via the
  `br_state_region_map` seed).
- `dim_product`: `product_id`, `product_category_name` (English via the
  translation table), size/weight bands.
- `dim_customer`: `customer_unique_id`, `customer_state`, `customer_city`,
  `customer_region` (via the `br_state_region_map` seed).
- `dim_date`: the date spine with `is_weekend`, `is_brazil_holiday` (Nager.Date),
  month/quarter/year. Includes the `19000101` unknown member.

**Business rules (Gold):**
- `is_late` = `order_delivered_customer_date > order_estimated_delivery_date`.
- `days_late` = `date_diff(delivered, estimated)` (null if not delivered).
- `delivery_days` = `date_diff(delivered, purchased)`.
- `price_usd` / `freight_usd` = BRL amount × the Frankfurter BRL→USD rate **as of
  the order date** (as-of join on `dim_date` / a rates table).
- `on_time_tier` (for SCD2) = banded rolling on-time rate per seller over time.

---

## 6. The chosen extensions (two required + one bonus)

- **dbt** (required): §3.9. Absorbs the Transform + Test phases.
- **Scheduling** (required): §3.10. GitHub Actions daily `cron` + `run_log`.
- **History / SCD2** (bonus): §3.7. `dim_seller` on derived `on_time_tier`.

If time is tight near the deadline, History is the one to downgrade to a "bonus
attempt". dbt + Scheduling already satisfy the two-extension requirement.

---

## 7. Build order (do this, in this order)

1. **Week 2 goal:** one source end to end. Load Olist CSVs into Postgres/DuckDB →
   `stg_orders` + `stg_order_items` → a minimal `fact_order_item` + `dim_date` →
   one Dash chart (late rate by month). A pipeline that runs end to end early can
   only get better.
2. Add `dim_product`, `dim_customer`, `dim_seller` (static first).
3. Add the two APIs (holidays → `dim_date`; FX → USD measures).
4. Add the incremental/simulated watermark + the `run_log` + GitHub Actions.
5. Turn `dim_seller` into SCD2 on `on_time_tier` (the History extension) last.
6. Finish tests (>=8, with a relationships test, severities, quarantine), the Dash
   app (3 charts, >=2 callbacks), the report and slides.

---

## 8. Working conventions in this repo (read every session)

This is a two-person project, and the repo (not a chat transcript, not
either of our memories) is the only thing that actually syncs between us.
Same protocol every session, for both of us:

1. **`git pull` before touching anything.**
2. **Read before you write:** the latest `docs/worklog.md` entry, any new
   `docs/decisions.md` entries since you last looked, and `docs/tasks.md` to
   see what's claimed.
3. **Claim your task** in `docs/tasks.md` (put your name on it) before
   starting, so we don't duplicate work. Commit and push the claim; don't
   just say it, write it down.
4. **Log real decisions as you make them**, not batched at the end: a dated
   entry in `docs/decisions.md` (context, decision, rationale, alternatives
   rejected, consequences). If it changes how we build, update this
   `CLAUDE.md` too.
5. **Before you stop:** append one `docs/worklog.md` entry (where we are /
   what's next / open questions), check off or update your `tasks.md` line,
   commit under your own name with a real message, push.

Writing style in this repo: plain prose, no em dashes. Use a period, comma,
colon or semicolon instead, whichever actually fits the sentence. Applies to
every doc and comment here, by either of us.

Other hard rules:
- **Secrets:** API keys/tokens live only in `.env` (gitignored). `.env.example`
  lists variable names with no values. Never commit `.env` or files under `data/`.
- **Idempotency is a hard rule:** never write a load step that duplicates rows on a
  second run. Prove re-runnability with row counts.
- **Row-count checks around every join**, and reconcile extracted/loaded/quarantined
  counts in every run's log.

---

## 9. A note on sourcing

The patterns above are standard, publicly documented data-engineering
practice: Kimball's dimensional modeling, the Databricks medallion
architecture, and dbt's own conventions. None of it is specific to a
particular company. Where
the staging/silver/gold layering was inspired by how one of us structures
things at work, we've kept the write-up here to the general pattern only, with
no actual business rules or proprietary logic carried over from that job.

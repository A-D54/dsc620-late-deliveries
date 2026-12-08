# decisions.md: DSC 620 Late Deliveries Pipeline

> Dated decision log (ADR-style). Append a new entry when a real choice is made;
> do not rewrite old ones. When a decision changes the design, also update
> `docs/DESIGN.md` (and `CLAUDE.md` if it changes how we build). Status is one of
> Proposed / Accepted / Superseded.

Template:
```
## D<n>. <short title>
Date: YYYY-MM-DD | Status: <Proposed|Accepted|Superseded>
Context: <why this came up>
Decision: <what we chose>
Rationale: <why>
Alternatives rejected: <and why>
Consequences: <what this commits us to>
```

---

## D1. Topic 8: online store late deliveries
Date: 2026-11-__ | Status: Accepted
Context: Pair project; had to pick one topic from the catalogue (first come, first
served).
Decision: Topic 8, "An online store's late deliveries" (Olist + holidays API + FX API).
Rationale: A real relational source with keys/FKs, a natural star schema, a real
watermark-extraction story, and joins that can multiply rows: the richest topic
for practicing the engineering, and the closest to a production lakehouse workflow.
Alternatives rejected: others in the catalogue were thinner on relational modeling /
incremental extraction.
Consequences: Three sources of two types; pair-scope requirements apply.

## D2. Medallion layering (Bronze/Silver/Gold) mapped to raw/staging/warehouse
Date: 2026-11-__ | Status: Accepted
Context: The rubric requires a raw layer, a staging layer and a modeled warehouse.
Decision: Use the Databricks medallion vocabulary (Bronze=raw files, Silver=dbt
staging, Gold=star-schema marts), stated as a mapping in the report.
Rationale: Industry-standard convention; maps one-to-one onto the required layers;
reinforces the "modeled like a real platform" story.
Alternatives rejected: dbt's own staging/marts naming (fine too, but medallion is
clearer for the report's architecture section). Keep ONE vocabulary consistently.
Consequences: "Bronze" here is just `data/raw/`, not a separate database.

## D3. Fact grain = one order item
Date: 2026-11-__ | Status: Accepted
Context: An order has multiple items (different sellers/products), multiple payments.
Decision: `fact_order_item`, grain one row per (`order_id`, `order_item_id`).
Rationale: Lateness must be attributable to the seller and product on each item;
order grain loses multi-seller detail. Payments are per order and fan out, so they
are aggregated (or excluded) rather than joined at item grain.
Alternatives rejected: one row per order (loses seller/product attribution); one row
per delivery (Olist has no clean delivery-leg grain).
Consequences: Row-count checks around every join; delivery timing (per order) is
carried onto each item.

## D4. Extensions: dbt + Scheduling (required), History (bonus)
Date: 2026-11-__ | Status: Accepted
Context: A pair must do two extensions; a third earns bonus.
Decision: dbt and Scheduling as the two required; History (Type-2 SCD) as the bonus.
Rationale: dbt absorbs the Transform+Test phases and is the strongest fit; Scheduling
is cheap and pairs with the incremental extraction; History is the most impressive and
most "real platform" but highest effort, so it is the droppable bonus.
Alternatives rejected: NoSQL (relational source, weaker fit); CI (easy but less
educational than History).
Consequences: If time is tight near the deadline, History can drop to a bonus attempt
without losing a required extension.

## D5. History via a derived `on_time_tier` on `dim_seller`
Date: 2026-11-__ | Status: Accepted
Context: Olist's raw dimensions are static, SCD2 on a raw attribute (e.g. seller
state) would never produce a second version, making the extension hollow.
Decision: SCD2 `dim_seller` on a derived `on_time_tier` computed from the seller's
rolling on-time rate as orders accumulate over the incremental loads.
Rationale: Produces genuine history, is meaningful for the question ("were late
deliveries from sellers already trending poor?"), and demonstrates the point-in-time
join properly.
Alternatives rejected: SCD2 on a static attribute (no versions); treating order-status
progression as SCD2 (that is a fact/accumulating-snapshot concept, not a dimension).
Consequences: Need a rolling-rate computation ordered by date; tier thresholds and the
rolling window must be chosen (open).

## D6. Simulate a daily feed by advancing a date cutoff
Date: 2026-11-__ | Status: Accepted
Context: Olist is a static dump, so a daily scheduled re-run would ingest no new data,
and the incremental watermark would never advance.
Decision: Each pipeline run advances a `cutoff_date` and loads only orders up to it
(with an overlap window back from the watermark), simulating daily arrival.
Rationale: Makes the required incremental extraction and the Scheduling extension both
real on a static source.
Alternatives rejected: full reload each run (not incremental); leaving scheduling as a
no-op (hollow extension).
Consequences: Need a persisted cutoff/watermark; upsert on `order_id` so overlap
re-pulls update rather than duplicate.

## D7. Warehouse engine: DuckDB only
Date: 2026-11-11 | Status: Accepted
Context: The star schema must load into SQLite, DuckDB or Postgres, with a dbt
adapter. The Topic 8 catalog entry says to load Olist into "PostgreSQL or SQLite" as
the operational database, while the general rubric allows DuckDB for the final
warehouse. These can be the same engine or two separate ones.
Decision: One DuckDB file for everything, with three schemas: `raw_operational`
(simulates the Olist operational store), `staging`, `marts`. No Postgres server.
Rationale: No server to install or keep running on either machine; nothing beyond
the git repo needs to stay in sync between the two partners' machines; `dbt-duckdb`
is the lightest adapter; DuckDB handles both the "SQL against an operational store"
step and the analytical marts fine at this project's scale (a few thousand rows).
Schema separation inside one engine still tells the "operational DB -> analytical
warehouse" story the rubric wants.
Alternatives rejected: Postgres (operational) + DuckDB (marts) split, more literal
match to the catalog wording, but adds a second thing (a running Postgres server)
that must be set up and kept in sync on two machines, for no real benefit at this
scale. Postgres only: same server overhead, plus `dbt-postgres` instead of
the lighter `dbt-duckdb`. SQLite: weaker analytics/dbt story.
Consequences: `data/warehouse.duckdb` lives under `data/` (gitignored, rebuilt by
re-running the pipeline). dbt profile targets `dbt-duckdb` against that file.

## D10. Full dbt project structure: profiles.yml kept in-repo
Date: 2026-11-11 | Status: Accepted
Context: The initial scaffold only had `dbt/models/`. A real dbt project also uses
`seeds/`, `snapshots/`, `macros/`, its own `tests/`, `dbt_project.yml` and
`profiles.yml`, the last of which normally lives outside the repo (`~/.dbt/`)
since it can hold connection secrets.
Decision: Add `dbt/seeds/`, `dbt/snapshots/`, `dbt/macros/`, `dbt/tests/` (dbt's
own singular-test folder, distinct from the top-level pytest `tests/`), and keep
`dbt/profiles.yml` **in-repo** rather than at `~/.dbt/profiles.yml`.
Rationale: DuckDB's "connection info" is just a file path
(`data/warehouse.duckdb`), not a secret, so the usual reason to keep
profiles.yml out of git doesn't apply here. Keeping it in-repo means neither
partner has to do a manual per-machine setup
step; it travels with the same git sync everything else relies on.
Alternatives rejected: standard `~/.dbt/profiles.yml`, safer in general, but pure
overhead for a project with no credentials to protect in that file.
Consequences: Always invoke dbt with `--profiles-dir dbt` (and `--project-dir dbt`)
from the repo root so the relative DuckDB path resolves. Revisit if we ever add a
real warehouse with credentials (we won't, per D7).

## D11. `region` as a derived dimension attribute (via a dbt seed)
Date: 2026-11-11 | Status: Accepted
Context: The question explicitly asks about "regions," but the star schema so far
only carried `seller_state`/`seller_city` and `customer_state`/`customer_city`.
State is too granular to be the "region" answer, and Olist has no region column.
Decision: Add a hand-authored seed, `br_state_region_map.csv` (Brazil's 27 states
mapped to the 5 official IBGE macro-regions: North, Northeast, Central-West,
Southeast, South), loaded via `dbt seed` and joined into `dim_customer` and
`dim_seller` to add a `region` attribute to each.
Rationale: This is exactly what dbt seeds are for: static reference data that
isn't pulled from any API or present in the source. Gives a direct, defensible
answer to the "regions" part of the question instead of leaving it to be inferred
from 27 states.
Alternatives rejected: skipping "region" and answering only at the state level
(technically meets the rubric, but weaker as a direct answer to the stated
question); deriving region some other way (there is no other way; it's not in
any source; it's geographic domain knowledge, hence a seed).
Consequences: One more seed to maintain (27 rows, static, low risk of needing
changes); `dim_customer`/`dim_seller` gain a `region` column from a left join on
state code.

## D12. Split Silver into staging + silver; split Gold into dimensions + facts
Date: 2026-11-11 | Status: Accepted
Context: The original scaffold had `models/staging/` and `models/marts/` only, with
"staging" doing everything the rubric calls staging (rename, cast, standardize,
dedup, flag invalid) in one layer. One of us uses a four-folder layering at work:
`staging` (1:1 to raw, rename + dedup only; raw accumulates every
extraction batch, so the same natural key can reappear across batches and staging
keeps latest-record-wins), `silver` (the actual conforming step), and `gold` split
into `dimensions/` and `facts/`.
Decision: Adopt this structure. `models/staging/` narrows to rename + dedup only
(no joins, no business meaning). A new `models/silver/` layer takes over
standardizing values, nulling placeholders, flagging invalid rows, and joins that
attach only descriptive (non-business) attributes. `models/marts/` is replaced by
`models/gold/dimensions/` and `models/gold/facts/`.
Rationale: Matches our own "Silver conforms, Gold classifies" rule more
precisely. The old single "staging" folder blurred technical cleanup with
conforming joins.
Splitting Gold by table kind (dimensions vs. facts) is purely for navigability as
the mart grows. The rubric's "one staging table per source" requirement is still
met by `models/staging/` alone; `silver/` is additional, not a substitute.
Alternatives rejected: keeping one "staging" + one "marts" folder (simpler, but
blurs the conform/classify distinction this project is trying to demonstrate);
naming the middle layer `intermediate` (dbt's own common convention) instead of
`silver`, rejected in favor of staying consistent with the medallion vocabulary
already used throughout this project (D2).
Consequences: The seller rolling-on-time-rate computation is split too: the rate
itself (arithmetic, no threshold) lives in `silver/`; banding it into
Good/Average/Poor (a real threshold) lives in `gold/dimensions/` as a feeder model
for the SCD2 snapshot. `dbt_project.yml`'s `models:` config block gets a `silver:`
and `gold:` entry alongside `staging:`.

## D8. USD conversion via Frankfurter, as of the order date
Date: 2026-11-__ | Status: Accepted
Context: Amounts are in BRL; the question and dashboard are easier to read in USD.
Decision: Convert `price`/`freight_value` to USD using the Frankfurter BRL→USD rate
as of the order purchase date, carrying forward the last rate on non-trading days.
Rationale: An as-of join is the correct way to attach a daily rate; never interpolate.
Alternatives rejected: a single flat rate (wrong across the time range); interpolation
(invented data).
Consequences: Need a rates table keyed by date with carry-forward.

## D9. "Late" definition
Date: 2026-11-__ | Status: Accepted
Context: Need an unambiguous late rule.
Decision: Late = `order_delivered_customer_date::date > order_estimated_delivery_date`;
NULL (unknown) when the order is not delivered.
Rationale: Matches the customer-facing promise (estimated vs actual delivery).
Alternatives rejected: using carrier date (that is the handoff, not customer delivery);
counting undelivered orders as late (they are unknown, not late).
Consequences: Undelivered orders are excluded from the late-rate denominator (or shown
separately). Confirm against the question's intent.

## D13. Kaggle auth: KAGGLE_API_TOKEN, not username/key
Date: 2026-11-11 | Status: Accepted
Context: The original plan assumed the legacy Kaggle auth (`KAGGLE_USERNAME` +
`KAGGLE_KEY` from a downloaded `kaggle.json`). The Kaggle account actually in use
issued a single bearer-style API token instead (the installed `kaggle`/`kagglesdk`
client reads `KAGGLE_API_TOKEN` from the environment directly, confirmed by
inspecting the installed package's own auth error message).
Decision: Use `KAGGLE_API_TOKEN` as the one Kaggle secret in `.env`.
`src/extract/olist_db.py` checks for it and relies on `load_dotenv()` to set it as
a real environment variable before the Kaggle client authenticates.
Rationale: Matches the credentials Kaggle actually issues today; one variable
instead of two.
Alternatives rejected: forcing the older username/key flow (not what the account
was issued).
Consequences: `.env.example` updated. For Milestone 0 itself, the dataset was
obtained via a manually-downloaded zip extracted into `data/raw/olist/` (the token
wasn't in hand yet when the proof was needed). The loader step (CSVs -> DuckDB,
`raw_operational` schema) is fully code-driven either way; only the one-time
dataset acquisition used a manual download this once. Going forward (partner's
machine, CI, a fresh clone), `KAGGLE_API_TOKEN` in `.env` makes the download step
itself code-driven too.

## D14. Work split into two parallel tracks, converging at the fact table
Date: 2026-11-28 | Status: Accepted
Context: 10 days left until the final deadline (2026-12-08 09:00), nothing
built yet beyond extraction. Needed a division of the remaining work
(`docs/tasks.md` Milestones 2-7) that both of us can execute mostly in
parallel without constantly colliding on the same files.
Decision: Two tracks. Track A (Christ): the core order pipeline -
`stg_olist__orders`/`__order_items` -> `silver_orders` -> base `dim_date` ->
a minimal `fact_order_item` (orders + items only) -> first Dash chart, then
the incremental watermark + `run_log` + GitHub Actions scheduling. Track B
(Adam): the other three dimensions (`dim_product`/`dim_customer`/`dim_seller`,
with the region seed and unknown-member rows), both APIs (`stg_holidays`,
`stg_fx`, the FX carry-forward, the holiday flag, the USD as-of join), then
the History/SCD2 extension (it's already Adam's dimension) and the remaining
two Dash charts. The two tracks converge once, jointly, to wire
`fact_order_item`'s remaining FKs together (~Dec 1-2), with row-count checks
before/after each join, done together rather than in parallel since both
would otherwise be editing the same file.
Rationale: Minimizes merge conflicts (each track owns a distinct set of
model files until the one deliberate integration point); plays to continuity
(whoever builds a piece keeps building on it, e.g. Adam's `dim_seller` work
continues naturally into the SCD2 extension on that same dimension); matches
the report/Q&A expectation that whoever built something can explain it.
Alternatives rejected: splitting by milestone number instead of by domain
(would force both of us to touch `fact_order_item` repeatedly, more
conflict-prone); one person doing all dbt modeling while the other does only
Python/dashboard (loses the "owns what they built" property for Q&A, and
front-loads too much onto one person given the timeline).
Consequences: Target timeline in `docs/tasks.md`: parallel work through
Dec 1, integration Dec 1-2, scheduling/History Dec 2-4, dashboard/tests by
Dec 5, full run-through and `v1.0` tag by Dec 6, report/slides/rehearsal
Dec 6-8. If Track B falls behind, History is the first thing to drop to a
"bonus attempt" (CLAUDE.md §6 already flags it as droppable; dbt + Scheduling
alone satisfy the two-extension requirement).

## D15. customer_unique_id collapse: deterministic pick, not a join to orders
Date: 2026-11-28 | Status: Accepted
Context: `stg_olist__customers` is one row per `customer_id` (Olist's
per-order pseudo-key); `dim_customer`'s natural key is `customer_unique_id`
(the real repeat customer). Profiling found 96,096 distinct
`customer_unique_id` values across 99,441 `customer_id` rows (2,997
customers ordered more than once), of which 122 have genuinely conflicting
`customer_state`/`customer_city` across their own rows (real-world noise,
e.g. a customer who moved).
Decision: In `silver_customers`, dedup to one row per `customer_unique_id`
by picking the row with the lowest `customer_id`, deterministically.
Rationale: There is no reliable "most recent" signal at this grain without
joining to `orders` for a purchase date, which would pull a fact-grain
dependency into what should stay a pure dimension model. A fixed, documented
tie-break (lowest `customer_id`) is simple, reproducible, and the 122
affected customers are a small, known, called-out fraction, not a silently
hidden one.
Alternatives rejected: joining to orders for recency (violates the
staging/silver layering: silver should not depend on fact-grain data);
picking the most frequent state/city per customer (adds complexity for 122
rows out of 96,096, not worth it); quarantining the 122 ambiguous customers
(they are not invalid data, just genuinely ambiguous; dropping them would
lose real orders from the dashboard).
Consequences: `dim_customer` and anything built on it reflects one
arbitrary-but-fixed address per repeat customer. Worth a one-line mention in
the report's data-quality section since it is a real, deliberate judgment
call, not an oversight.

## D16. Product category: fallback chain instead of dropping untranslated rows
Date: 2026-11-28 | Status: Accepted
Context: Profiling `silver_products`' join to the category translation table
found 13 products whose Portuguese category name has no match in the
translation table, and 610 products with no category at all.
Decision: `product_category_name_english` = `coalesce(english translation,
original Portuguese name, 'unknown category')`, in that order.
Rationale: "Late rate by category" is one of the three dashboard charts; a
NULL category would either silently disappear from that grouping or break
it, and dropping 623 products via quarantine would lose real order items for
no good reason (a missing/untranslated category name is not a sign the row
itself is invalid). A named "unknown category" bucket keeps those order
items visible and honest about the gap, rather than hidden.
Alternatives rejected: quarantining rows with no valid English category
(too aggressive for a cosmetic translation gap); leaving the column NULL
(breaks grouping and hides the gap instead of naming it).
Consequences: The "unknown category" and untranslated-Portuguese-name
buckets should be called out explicitly if they show up large in the
dashboard, so they read as a known data limitation, not a bug.

## D17. Seeds land in the staging schema
Date: 2026-11-28 | Status: Accepted
Context: `dbt seed` landed `br_state_region_map` in DuckDB's default `main`
schema, since `dbt_project.yml`'s schema config only covered `models:`, not
`seeds:` (same root cause as the schema bug from the first staging run).
Decision: Added a `seeds:` block to `dbt_project.yml` with `+schema:
staging`. Seeds carry no business logic and nothing joins to them at the raw
grain, so they fit staging's definition well enough, and it avoids inventing
a fifth schema for one 27-row reference table.
Alternatives rejected: a dedicated `seeds` schema (correct but overkill for
one table at this project's scale); leaving it in `main` (breaks the
documented three/four-schema separation from D7/D12 for no reason).
Consequences: Re-ran `dbt seed --full-refresh` and dropped the stale
`main.br_state_region_map` left over from the first load.

## D18. Holidays/FX: load into DuckDB via Python, not read_json_auto
Date: 2026-11-28 | Status: Accepted
Context: `stg_holidays`/`stg_fx` need a real DuckDB table to `source()` from;
right now the holidays/FX extractors only save JSON files under `data/raw/`.
Two options: (a) extend the Python extractors to also load into a DuckDB
table, mirroring how `olist_db.py` already works; (b) have the staging
model read the JSON directly via DuckDB's `read_json_auto()`, skipping
`source()` for these two.
Decision: Option (a). Not building yet, this is a placeholder decision so
the choice isn't lost before the work happens.
Rationale: Keeps all three sources loading the same way (Python writes raw
files, then loads into `raw_operational`), so `_sources.yml` stays
consistent and every staging model follows the same `source()` pattern. The
FX JSON in particular is a nested object (one row with a `rates` map keyed
by date), not a flat array, so `read_json_auto()` would need an UNNEST
inside the staging model itself, pushing loading logic into what should be
a thin 1:1 staging model.
Alternatives rejected: `read_json_auto()` directly in staging (simpler for
the holidays array, but inconsistent for FX's nested shape, and blurs the
line between "extraction" and "staging").
Consequences: `src/extract/holidays_api.py` and `fx_api.py` need a loader
step added (same shape as `olist_db.py`'s `load_into_duckdb()`), writing to
`raw_operational.holidays` and `raw_operational.fx_rates`, before
`stg_holidays`/`stg_fx` can be built.

## D19. Date problems are flagged in silver_orders, and sparse months stay off the chart
Date: 2026-11-28 | Status: Accepted | Written by Christ
Context: Profiling the full Olist orders table before building silver_orders
showed a few inconsistent rows. 8 orders have status delivered but no delivery
date, and 6 canceled orders still have one. No order is delivered before it
was bought, and no estimated date falls before the purchase date, so those two
checks catch nothing today. Separately, the first chart showed that 2016-09 has
3 delivered items, all late, which plots as a 100% late rate.
Decision: silver_orders keeps every order and adds `is_delivered` (status is
delivered and a delivery date exists) plus `date_issue`, a text column that
names the problem and is null when the dates look fine. The four values are
delivered_before_purchase, estimated_before_purchase,
delivered_status_without_date and delivery_date_on_undelivered_status. The
fact only treats an order as delivered when `is_delivered` is true, so the 14
odd orders get NULL for is_late, days_late and delivery_days. On the dashboard,
the monthly chart only plots months with at least 100 delivered items, and the
table view under it shows every month.
Rationale: Silver should clean up and label the data without applying business
rules. Dropping rows here would hide them, and quarantine with a reason is the
tests task, which is still to come. Months with a handful of items say
nothing about delivery performance and would squash the real 1% to 18% range.
Alternatives rejected: dropping the 14 rows in silver (silent loss, and the
counts would no longer match staging); counting canceled orders with a
delivery date as delivered (the customer never kept the order); a lower or
higher minimum than 100 (100 was enough to remove the 2016 months and keep
everything from 2016-10 onward).
Consequences: Row counts stay the same from staging to silver (99,441). The
quarantine step can read `date_issue` later to decide what to move out. The
100 is a constant (`MIN_ITEMS_PER_MONTH`) in `dashboard/app.py`.

## D20. Incremental feed: a raw schema, a watermark table and a moving cutoff
Date: 2026-11-28 | Status: Accepted | Written by Christ
Context: D6 says to simulate a daily feed, but dbt was reading
`raw_operational` directly, and `olist_db.py` reloads that whole schema on
every run. With that setup a watermark would not limit anything, because every
model could already see every order.
Decision: `raw_operational` stays the store's operational database (full
dump, never touched by the pipeline). A new extraction step,
`src/extract/olist_incremental.py`, pulls from it with SQL into a new `raw`
schema, only for the two tables that grow over time: `raw.orders` and
`raw.order_items`. Each run takes orders with a purchase timestamp from
`watermark - overlap_days` up to the end of the cutoff date. The cutoff
moves forward by `advance_days` each run (default 30, capped at the last order
date), which is what simulates new orders arriving. The watermark is the latest
purchase timestamp loaded so far. The load is an upsert on `order_id`: the
rows already in `raw` for the pulled orders are deleted and re-inserted in
one transaction, and the items of those orders are replaced the same way. The
state lives in the same DuckDB file, in `pipeline.watermark`, and every run
writes one row to `pipeline.run_log`. `stg_olist__orders` and
`stg_olist__order_items` now read from `raw`. Products, sellers and customers
still read `raw_operational`, so Adam's staging models are unchanged.
Rationale: Puts a real extraction step between the source and the models, so
the watermark, overlap and cutoff actually decide what the warehouse sees.
Re-pulling the overlap days replaces identical rows, so running twice at the
same cutoff gives the same tables. Keeping state inside the warehouse file
means it travels with the data, including in the scheduled GitHub Actions run.
Alternatives rejected: append-only raw with dedup in staging only (the raw row
counts would grow on every re-run, which makes the idempotency proof harder to
show); a JSON state file (separate from the data it describes, easy to get out
of sync); cutting the data off inside dbt with a variable (hides the extraction
step the rubric asks for).
Consequences: dbt now needs `raw.orders` to exist, so models must be built by
`run_pipeline.py` (or after one extraction run). Orders are loaded as complete
rows, so an order bought before the cutoff but delivered after it already shows
its delivery date. Real feeds would not know that yet, and we accept the
simplification. The scheduled run starts on a clean machine, so the workflow
caches `data/warehouse.duckdb` between runs to keep the watermark. A fresh
start (no watermark) loads the first `advance_days` of orders, and
`--full` catches up to the last order in one run.

## D21. Seller History extension: check-strategy snapshot, backdated first version
Date: 2026-11-29 | Status: Accepted
Context: Built out the History extension (CLAUDE.md 3.7, D5): a dbt snapshot
of `dim_seller` on a derived `on_time_tier`, with `fact_order_item` joining to
the version in effect on the order's purchase date. A `dbt snapshot` using the
`check` strategy stamps a brand new row's `dbt_valid_from` with the wall-clock
time of whichever run first captured it, not any date meaningful to the order
data (2016-2018). Left as-is, every order purchased before this project's
first-ever snapshot run would fall outside that first version's
`[effective_from, effective_to)` range and silently fall back to the unknown
seller, which is wrong for nearly the whole fact table.
Decision: `int_seller_on_time_tier` (gold) holds one row per seller: the
current tier computed from everything loaded into `raw.orders` so far.
`dbt/snapshots/dim_seller_history.sql` snapshots it with the `check` strategy
on `on_time_tier`. `dim_seller.sql` then backdates each seller's EARLIEST
version's `effective_from` to `1900-01-01` (the same unknown-date sentinel
year used elsewhere, e.g. `dim_date`'s `19000101`), while later versions (an
actual tier change caught by a later snapshot run) keep their real
`dbt_valid_from`. Sellers with no delivered orders yet (no history row at all)
get a single synthetic `Unrated` version spanning all time, so they still
appear in the dimension instead of being dropped.
Rationale: Backdating only the first version is a one-line, clearly-documented
simplification (same spirit as D20's own "we accept the simplification" on
in-flight orders) that makes the point-in-time join behave correctly for the
entire historical backfill, while still letting genuine tier changes on later
simulated days show up as real, correctly-timestamped new versions.
Alternatives rejected: a `timestamp` strategy with a custom `updated_at`
sourced from each seller's order history (considered using "most recent order
date so far"); rejected because that value does not strictly increase between
snapshot runs in the way dbt's timestamp strategy requires to detect a change,
and does not solve the backdating problem either (it would still land somewhere
in the middle of a seller's order history, not before it). Leaving early orders
pointed at the unknown seller (no backdating): technically simplest, but would
make the fact table misleading for most of its history, not just a handful of
edge rows.
Consequences: `dim_seller`'s `effective_from` for the first known tier of any
seller reads `1900-01-01`, not the date that seller was first evaluated. A
`seller_key` is `md5(seller_id || '|' || effective_from)`, so this is stable
across runs as long as no new tier change is detected. `run_pipeline.py` runs
`dbt run` once (non-strict, since `dim_seller`/`fact_order_item` fail on a
machine that has never snapshotted before), then `dbt snapshot`, then `dbt run`
again so those two models pick up the snapshot's output.

## D22. FX pull covers the real order range, not just the proposal's proof window
Date: 2026-11-29 | Status: Accepted
Context: The Milestone 0 proposal proof pulled Frankfurter rates for
2023-01-01 to 2023-05-01, comfortably over 50 records for the "prove you can
reach each source" requirement. The real `price_usd`/`freight_usd` as-of join
(D8) needs a rate for every order's purchase date, and Olist's orders run
2016-09-04 to 2018-11-12 (confirmed by querying `raw_operational.orders`), a
window the proposal's proof pull does not cover at all.
Decision: `src/extract/fx_api.py`'s real run now pulls 2016-09-01 to
2018-11-12 (563 trading days from the API, carried forward to 647 calendar
days in `silver_fx_rates` once weekends/holidays are filled, D8). The old
2023 proof window is left alone, not deleted; it was genuine proof for the
proposal milestone and `load_into_duckdb()` just unions whatever JSON files
are present, so the extra unused 2023 rows do no harm.
Rationale: A proof-of-access pull for one milestone and the data actually
needed to run the real pipeline are different things, and conflating them
(stretching the one pull to cover both) would have made the proposal's
"pull 50+ real records" proof depend on knowing the full project's date range
up front, which had not been decided yet in November. Also added a loader
step to both API extractors (`load_into_duckdb()`, mirroring `olist_db.py`),
completing the Option (a) placeholder from D18: holidays flatten straight
into one row per record; FX flattens the nested `rates` map into one row per
date.
Alternatives rejected: re-running the original 2023 pull and hoping it
happened to overlap the order range (it does not, and guessing would have
been worse than just querying the real min/max order date first).
Consequences: `raw_operational.fx_rates` now has 647 rows spanning the full
order history; `silver_fx_rates.is_carried_forward` is true for 1,784 of
those, days Frankfurter has no quote for (weekends and Brazilian bank
holidays affecting trading). `raw_operational.holidays` needed no equivalent
change, since the original 2015-2024 pull already covers the order range.

## D23. Real quarantine logic, and what rows_quarantined means in the run_log
Date: 2026-12-03 | Status: Accepted
Context: `CLAUDE.md` 3.8 calls for a third test severity beyond stop/warn:
`quarantine`, moving failing rows to a quarantine table with a reason and
continuing, plus a row-count reconciliation of extracted/loaded/quarantined
in every run's log. Until now `rows_quarantined` in `pipeline.run_log` was
always hardcoded 0; nothing was ever actually quarantined. D19 had already
found 14 orders with a real `date_issue` in `silver_orders` (8
`delivered_status_without_date`, 6 `delivery_date_on_undelivered_status`)
but silver kept all of them, by design, and left "quarantine... is the tests
task, which is still to come" as an open item.
Decision: Two new gold-adjacent models, `models/quality/quarantine_orders.sql`
and `quarantine_order_items.sql` (schema `quality`), each with a `reason`
column. `quarantine_orders` catches the three `date_issue` values that are a
genuine conflict, not just a gap (`delivered_before_purchase`,
`estimated_before_purchase`, `delivery_date_on_undelivered_status`;
currently 6 real rows, the other two 0, same as D19 found).
`quarantine_order_items` catches a negative `price` or `freight_value`
(currently 0 rows). `fact_order_item` now excludes any order/item listed in
either table, dropping its row count from 112,650 to 112,643. A singular
test confirms the exclusion actually holds (`assert_fact_order_item_excludes_
quarantined_rows`). The 8 `delivered_status_without_date` orders are NOT
quarantined, since `silver_orders.is_delivered` already evaluates false for
them and they do no harm downstream; they get a `warn`-severity singular
test instead (`warn_delivered_status_without_date`, which correctly fires on
all 8 real rows without failing the build), the `warn` tier CLAUDE.md 3.8
also calls for.
`run_pipeline.py` now reports a real `rows_quarantined`: the count of order
items currently excluded from `fact_order_item` (both tables combined, at
item grain so it is comparable to `rows_extracted`/`rows_loaded`), queried
after `dbt test`. This is deliberately a separate number from the
`reconcile()` check that already runs right after extraction: that check
stays about the raw layer only (`rows_extracted == rows_loaded`, quarantined
always 0 there), which is correct and unchanged, since raw never filters
anything by the medallion principle (`CLAUDE.md` §2: raw is "never edited,
extracted exactly as received"). Quarantine is a downstream, silver-to-gold
concern, so the two checks do not share one arithmetic identity, and
`pipeline.run_log.rows_quarantined` now means the second one.
Rationale: Quarantining at the raw layer would contradict the project's own
medallion principle. Quarantining in `fact_order_item` directly (inline
`where` with the raw conditions, no separate table) would satisfy the
row-exclusion half but not "move the failing rows to a quarantine table with
a reason", the part that makes them reviewable instead of just gone.
Alternatives rejected: redefining `rows_loaded` to mean "rows that reached
gold cleanly" so the existing `reconcile()` arithmetic would literally add
up end to end; rejected because `rows_loaded` is Christ's established,
tested meaning (the raw upsert count) and silently repurposing it would be
confusing and risked breaking his pytest coverage for no real benefit, since
nothing re-validates the stored run_log row against `reconciles()` anyway.
Also rejected: quarantining `delivered_status_without_date` too, alongside
the other three; rejected because nothing about those 8 rows is actually
unsafe downstream today, so removing them from the fact would throw away
real (if incomplete) data for no correctness reason, exactly the kind of
silent loss the quarantine mechanism exists to avoid, not cause.
Consequences: `fact_order_item` is 112,643 rows, not 112,650; any report
text or screenshot written before this quoting the old count should be
re-checked. `dbt build` is 122 checks now (121 pass, 1 warn), up from 110.
Also fixed a real, unrelated bug surfaced while re-running the idempotency
proof with quarantine's tables added: `silver_holidays`' `array_agg(distinct
holiday_name)` had no `order by`, so two runs over identical input could
serialize the same set of names in a different order and hash differently.
Added `order by holiday_name` inside the aggregate; re-ran the proof,
every table including the two new quarantine tables matches across two runs.

## D24. Build the canonical warehouse day by day, not with --full
Date: 2026-12-08 | Status: Accepted
Context: Every prior build (including the one the submitted report's numbers
and `v1.0` came from) used `run_pipeline.py --full`, which jumps the cutoff
straight to the last order in one run. The dbt snapshot that drives the
History extension only ever got one chance to observe each seller's tier,
so every seller ended up with exactly one `dim_seller` version. Section 6
and the Limitations table said this plainly: the point-in-time join is
tested but has never actually been exercised against a real change.
Decision: rebuilt the warehouse from scratch using the pipeline the way
`run_pipeline.py` is actually meant to run, one simulated day at a time
(the default `--advance-days 30`, no `--full`), 25 runs to reach the same
final cutoff. Kept everything else identical: same CSVs, same APIs, same
code. Confirmed first that this does not change any of the data itself:
every table except `dim_seller`/`dim_seller_history` matches the `--full`
build exactly (`raw.orders` 99,441, `fact_order_item` 112,643, 6
quarantined orders, all identical). `dim_seller` goes from 3,096 rows
(one version per seller) to 4,437, because 734 of 3,095 real sellers
(24%) now carry genuine tier history, up to 10 versions for one seller.
Re-ran the full idempotency proof against this build (still IDEMPOTENT,
19 tables including the new `dim_seller` count) and the full dbt/pytest
suite (still 121 dbt checks pass + 1 real warn, 19/19 pytest), then
regenerated the report (`scripts/report_data.py`, `scripts/build_report.py`)
and hand-edited the two places that stated the old limitation as fact
(section 6's "what this data shows" box, the Limitations table's seller
history row), since that claim is prose, not a generated number.
Rationale: `--full` is a legitimate way to catch a warehouse up quickly
(useful for a fast local check, and what `prove_idempotency.py` still uses
to get to a known state before testing re-runnability), but it is not how
the pipeline is meant to run in production: the whole point of the
simulated cutoff (D6, D20) is daily arrival. Building it the intended way
once and finding real, reproducible history on the second run justified
making this the standard way to build the canonical local warehouse going
forward, not a one-off demo trick.
Alternatives rejected: leaving the limitation as written and only
demonstrating the richer history live in a separate, throwaway warehouse;
rejected because the finding is fully reproducible (anyone can get the
same 734/3,095 by running the same way) and directly closes a limitation
the report itself named, so it belongs in the submitted report, not kept
out of it.
Consequences: `docs/report.pdf`/`docs/report_appendix.pdf` regenerated;
`docs/proof/idempotency_run.txt` regenerated against this build.
`data/warehouse.duckdb` itself is still never committed (gitignored, as
always); the prior `--full`-built warehouse is kept locally as
`data/warehouse.duckdb.submitted-backup` in case anything needs
reverting, but no commit depends on it. `v1.0` needs moving to whatever
commit includes this update plus the dashboard work and the slides,
once, as the very last step before the deadline, not before.

## D25. A fourth dashboard panel for the History extension, keyed on order count
Date: 2026-12-08 | Status: Accepted
Context: The dashboard satisfied the rubric (3 charts, 2 callbacks) but had
no view at all for the History/SCD2 extension, the bonus extension, despite
D24 now giving it real data to show. Separately, the dashboard's look (plain
white page, inline styles) did not match the effort put into the rest of
the project.
Decision: added a visual pass (a card layout, a KPI summary row, a proper
font, in `dashboard/assets/style.css`, Dash's own mechanism for
project-local CSS) and a fourth, genuinely new panel: "Seller reliability
over time." It reads `gold.dim_seller_history` directly, lists every
seller with more than one version (734, sorted by version count) in a
dropdown, and plots that seller's rolling on-time rate and tier at each
version. The x-axis is the seller's own delivered-order count
(`orders_so_far`), not a date or a version index.
Rationale: `dbt_valid_from`/`dbt_valid_to` are wall-clock snapshot
timestamps, not simulated business time (D21), so plotting against them
would be actively misleading, the same reason the report's own seller-history
example (D24) describes versions by sequence and order count rather than by
date. `orders_so_far` is the actual quantity the tier is banded from, so
it is the one honest x-axis available. This is additional to the three
required charts, not a replacement for any of them.
Alternatives rejected: a version index (1, 2, 3...) on the x-axis instead of
order count; rejected because two sellers' version 3 are not comparable
events (one might be their 6th delivered order, another their 60th), while
`orders_so_far` is at least comparable in what it measures, if not in scale.
Consequences: 2 new pytest tests (`seller_history_options`,
`seller_history_figure`), 21 total. `docs/screenshots/dashboard_*.png` and
the report's dashboard figures still reflect the old plain styling and do
not show this panel; no tool available on this machine right now can save
a browser screenshot to disk, so this needs a manual recapture before the
report/README are visually in sync with the live app again.

## D26. Presentation slides built as a fourteen-slide deck, not the report reformatted
Date: 2026-12-08 | Status: Accepted
Context: The assignment needs a presentation (15 minutes) in addition to the
written report. The two have different jobs: the report is read at leisure
with full detail, a talk needs to be paced and visual.
Decision: Built `docs/slides.pptx` as its own deck (not exported from the
LaTeX report): title, the question, sources, architecture, data model,
extraction, transformation and data quality, the History/SCD2 extension
(with its own chart of seller `a416b6a8`'s real version-by-version on-time
rate, same numbers as the report's section 6 example), running and
reliability/idempotency, results part 1 (late rate by month) and part 2
(categories/regions/holiday finding, including the Mantel-Haenszel result),
a pause slide for the live dashboard demo, limitations and next steps, and
a closing contributions/AI-disclosure slide. Each slide carries a speaker
note with a rough time budget; they sum to about 15 minutes, leaving the
live demo and questions outside that count. A visual QA pass (every slide
rendered to an image and inspected) caught and fixed two layout bugs before
committing: slide 5's dimension-to-fact arrows were drawn through the
boxes' own label text instead of stopping at the edge, and the closing
slide's title sat on the shared dark layout's default position, which
overlapped the contribution list below it on a slide this dense.
Rationale: A slide deck built to be read, not presented, runs long and
loses an audience; pacing it to the time limit up front is the only way to
know it fits. The same AI-disclosure standard applies here as in the report
(section 10): built with an AI coding assistant throughout, each of us
directing and reviewing our own sections.
Alternatives rejected: converting the report to slides mechanically (would
run far over 15 minutes and read as a report, not a talk).
Consequences: `docs/slides.pptx` committed; the scratch PDF made only to
render QA images was not kept. The commit-count figures reported in
section 10 of the written report are regenerated from `git log` right
before `v1.0` moves, so this commit (and any after it) are counted; no
manual edit to that number was needed since it was never hardcoded.

## D27. Adopt Christ's Beamer slide deck, superseding D26
Date: 2026-12-08 | Status: Accepted
Context: Christ independently built a second presentation deck while this
session built the pptxgenjs one (D26), pushing it straight to `master`
along with an unrelated customer-region chart addition to
`scripts/report_data.py`. Both decks cover the same content; only one can
be submitted.
Decision: Use Christ's deck (`docs/slides.pdf`, built from
`docs/slides/slides.tex` by `python scripts/build_slides.py`), drop the
pptxgenjs one. It reuses the report's own TikZ style and generated
numbers (so slides and report cannot drift apart the way two
independently authored decks can), and it comes with two things the
pptxgenjs deck did not: a full word-for-word speaker script
(`docs/slides/script.md`) and a 15-slide backup bank for likely questions
(`docs/slides/qa.md`), on top of the same 14 main slides. Merged his two
commits in; kept the customer-region chart addition (it feeds a slide
chart, not dead code, confirmed by grep before deciding to keep it).
Found and fixed, before committing: his deck was built before today's
real-SCD2-history rebuild (D24) and dashboard overhaul (D25), so the
History slide and its backup (B4) still said "every seller has one
version" and the dashboard slide still showed three panels with the old
screenshots; updated both to the real numbers and the fourth panel, in
`slides.tex`, `script.md` and `qa.md`. Also found the tier late-rate
figures on the History slide (4.9/13.6/39.4%) were hardcoded literals,
not generated, and had drifted from the real current figures (6.1/7.7/
14.5%, confirmed against `docs/report/generated/tiers.tex`); added
`TierGoodRate`/`TierAverageRate`/`TierPoorRate` macros to
`scripts/report_data.py` so this can't happen again, same principle as
every other number in the report and slides. Also applied the same
path-with-spaces `pages_in()` regex fix (see the build_report.py entry
above) to `scripts/build_slides.py`, which had the identical bug and
would have hit it on this machine.
Rationale: the deck with the full script and a dedicated Q&A bank is the
stronger submission for a talk that is graded individually on how well
each of us can answer questions, not just on the slides shown.
Alternatives rejected: keeping both decks (confusing for whoever reviews
the submission, and double the maintenance to keep each in sync with the
warehouse); merging content from both into one new deck (more work for
no real gain, since Christ's already covers everything the other one did).
Consequences: `docs/slides.pptx` removed; `docs/slides.pdf` (29 pages: 14
main + 15 backup) is the one deck. Visual QA re-run on every slide
touched by these fixes before committing; the dashboard card's fourth
title ("4 | Seller history, bonus") overflowed past its card and off the
slide at the narrower four-column width, shortened to "4 | History
(bonus)" and re-checked.

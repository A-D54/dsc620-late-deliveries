# DESIGN.md — DSC 620 Late Deliveries Pipeline

> Living design spec. `CLAUDE.md` holds the stable plan and patterns; this file
> holds the evolving detail and the profiling findings. Update it as the design
> changes. Discrete choices are logged in `docs/decisions.md`.

## 1. Question and users
**Question:** Which product categories, sellers and regions cause the most late
deliveries, and do public holidays make it worse?
**Users:** an operations/logistics lead at the store who wants to know where
lateness concentrates (which sellers, categories, regions) and whether holidays
amplify it, to target interventions.

## 2. Sources (profiling)
> Fill the "Profiling notes" after you actually pull each source.

### 2.1 Olist Brazilian e-commerce (operational database)
- Loaded from Kaggle CSVs into the warehouse engine as the "operational DB", then
  extracted with SQL incrementally by order date.
- Tables we use: `orders`, `order_items`, `products`,
  `product_category_name_translation`, `sellers`, `customers`.
  (Not needed for the core question: `order_payments`, `order_reviews`,
  `geolocation` — pull only if a chart needs them; payments fan out, so never join
  at item grain without aggregating.)
- Key date columns on `orders`: `order_purchase_timestamp`,
  `order_approved_at`, `order_delivered_carrier_date`,
  `order_delivered_customer_date`, `order_estimated_delivery_date`, `order_status`.
- `order_items` grain: (`order_id`, `order_item_id`); carries `product_id`,
  `seller_id`, `price`, `freight_value`, `shipping_limit_date`.
- Known quirks to handle (confirm with profiling):
  - Not every order is delivered (status canceled / unavailable / shipped), so
    `order_delivered_customer_date` is NULL for those → `is_late` is NULL (unknown),
    not false. Decide this explicitly.
  - Estimated delivery is date-only; actual is a timestamp. Compare on date.
  - Bad rows exist (delivered before purchased, impossible deltas) → quarantine.
- **Profiling notes (TODO):** row counts per table, % delivered, % with null
  delivery date, date range of orders, any duplicate keys.

### 2.2 Nager.Date public holidays (API, Brazil)
- `https://date.nager.at/Api`, no key. Endpoint for public holidays by year and
  country code (`BR`). Returns date, localName, name, types.
- Feeds `dim_date.is_brazil_holiday`. Pull each year that the order range spans.
- **Profiling notes (TODO):** # holidays/year, national vs regional (we use national).

### 2.3 Frankfurter FX (API, BRL→USD)
- `https://frankfurter.dev/`, no key. Daily ECB rates; supports date ranges.
- Weekends/holidays have no published rate → carry forward the last available rate
  (as-of join), never interpolate. USD = base.
- Feeds the USD measures via an as-of join on the order date.
- **Profiling notes (TODO):** date coverage vs order range, missing days.

## 3. Architecture (Bronze → Silver → Gold)
Raw (`data/raw/` + manifest) → staging (dbt, typed/cleaned/deduped, one per source)
→ marts (star schema). See `CLAUDE.md` §2–3 for the pattern detail.
Diagram: `docs/architecture.png` (TODO).

## 4. Extraction design
- **Olist:** SQL against the operational DB. Watermark on `order_purchase_timestamp`,
  stored in a small state file/table; each run pulls `(watermark - overlap, cutoff]`
  and upserts on `order_id`. Because the dump is static, **simulate a daily feed**:
  advance a `cutoff_date` each run so a new slice of orders "arrives".
- **APIs:** idempotent full pulls (holidays per year; FX for the needed date range).
  Save raw JSON untouched to `data/raw/` with the manifest entry.
- **Manifest:** per source — name, URL/query, timestamp, record count.

## 5. Star schema
**Fact:** `fact_order_item` — **grain: one row per order item** (`order_id`,
`order_item_id`). Stated reason: lateness must be attributable to the seller and
product on each item; order grain would lose multi-seller orders.
- FKs: `seller_key` (SCD2 → `dim_seller`), `product_key`, `customer_key`,
  `purchase_date_key` / `estimated_date_key` / `delivered_date_key` (→ `dim_date`).
- Degenerate: `order_id`, `order_item_id`, `order_status`.
- Measures: `price`, `freight_value`, `price_usd`, `freight_usd`, `delivery_days`,
  `days_late`. Flag: `is_late` (boolean, NULL if not delivered).

**Dimensions:**
- `dim_seller` — SCD2 on derived `on_time_tier` (§7). NK `seller_id`; attrs
  `seller_state`, `seller_city`, `seller_region` (via the `br_state_region_map`
  seed — Brazil's 27 states mapped to 5 official macro-regions; this is what
  actually answers "...and regions..." in the question, since state/city alone
  are too granular to be useful).
- `dim_product` — `product_id`, `product_category_name_english` (via translation
  table), weight/size bands (TODO decide bands).
- `dim_customer` — `customer_unique_id`, `customer_state`, `customer_city`,
  `customer_region` (via the same seed).
- `dim_date` — date spine over the order range; `is_weekend`, `is_brazil_holiday`,
  month/quarter/year; includes the `19000101` unknown member.
- Unknown-member `-1` row in every dim.

Diagram: `docs/schema.png` (TODO).

## 6. Business rules (Gold)
- `is_late` = `order_delivered_customer_date::date > order_estimated_delivery_date`.
  NULL when not delivered.
- `days_late` = days between delivered and estimated (NULL if not delivered).
- `delivery_days` = days between delivered and purchased.
- `price_usd` / `freight_usd` = BRL × Frankfurter BRL→USD rate **as of the order
  purchase date** (carry-forward on non-trading days).
- `on_time_tier` (for SCD2) = band of the seller's rolling on-time rate (§7).
- **TODO:** confirm the exact tier bands and the rolling window.

## 7. SCD2 design (History extension)
Olist dimensions are static, so SCD2 uses a **derived, as-of** attribute:
- Compute each seller's **rolling on-time rate** as orders accumulate by date.
- Band it into `on_time_tier` ∈ {Good, Average, Poor} (TODO thresholds, e.g.
  Good ≥ 0.9, Average 0.7–0.9, Poor < 0.7; min order count before tiering).
- `dim_seller` is Type-2 on `on_time_tier`: surrogate `seller_key =
  hash(seller_id, effective_from)`, with `effective_from` / `effective_to` /
  `is_current`.
- `fact_order_item` joins to the seller version **in effect at the order date**:
  ```sql
  left join dim_seller d
    on  f.seller_id  = d.seller_id
    and f.order_date >= d.effective_from
    and (f.order_date < d.effective_to or d.effective_to is null)
  ```
- Enables the question "were late deliveries concentrated among sellers already
  trending Poor at the time?"
- NOT SCD2: order status progression (that is a fact/accumulating-snapshot idea).
- **Implementation:** split across layers (Silver conforms, Gold classifies).
  `silver_seller_rolling_on_time_rate.sql` computes the rate (arithmetic only).
  `gold/dimensions/int_seller_on_time_tier.sql` bands it into the tier (the
  threshold — Gold). A dbt **snapshot** (`dbt/snapshots/`) targets that feeder
  model, using the `timestamp`/`check` strategy so dbt auto-generates
  `dbt_valid_from`/`dbt_valid_to`. Not hand-rolled SQL — this is dbt's native
  SCD2 mechanism.

## 8. Data quality (tests + quarantine)
Every run; each test has a severity (`stop` / `quarantine` / `warn`). Target ≥ 8
(pair), including a relationships test. Planned set (TODO finalize):
- `stop`: unique (`order_id`,`order_item_id`); not-null order/seller/product/date
  keys; relationships fact → `dim_seller` / `dim_product` / `dim_date`.
- `quarantine` (to a `quarantine` table with a reason): `delivery_days` < 0
  (delivered before purchased); `price` or `freight_value` < 0; estimated date far
  in the future; order with a product/seller id absent from the dimension.
- `warn`: null `order_delivered_customer_date` on a delivered-status order.
- Row-count reconciliation per run: extracted / loaded / quarantined must add up.

## 9. dbt project structure
Four model layers (two dbt folders implement the one medallion "Silver" tier — see
`CLAUDE.md` §2 for the full rationale):

- `models/staging/` — 1:1 per raw source table, rename + dedup only (no joins, no
  business meaning): `stg_olist__orders.sql`, `...__order_items.sql`,
  `...__products.sql`, `...__sellers.sql`, `...__customers.sql`,
  `...__product_category_translation.sql`; `stg_holidays.sql`; `stg_fx.sql`.
- `models/silver/` — conform: standardize values, null out placeholders, flag
  invalid rows, join in descriptive (non-business) attributes:
  `silver_products.sql` (+ English category name), `silver_sellers.sql` /
  `silver_customers.sql` (+ `region` via the seed), `silver_orders.sql`
  (standardized dates, invalid-sequence flags), `silver_fx_rates.sql`
  (carry-forward fill for weekend/holiday gaps — a technical fill, not a business
  rule), `silver_seller_rolling_on_time_rate.sql` (rolling rate only, no banding).
- `models/gold/dimensions/` — business classification + final shape:
  `dim_date.sql`, `dim_product.sql`, `dim_customer.sql`, `dim_seller.sql` (built
  from the snapshot below), and the feeder model
  `int_seller_on_time_tier.sql` (bands the silver rolling rate into
  Good/Average/Poor — the actual threshold, hence Gold not Silver).
- `models/gold/facts/` — `fact_order_item.sql`.
- `seeds/br_state_region_map.csv` — Brazil state → region lookup, loaded via
  `dbt seed`, joined in at the silver layer for `*_region`.
- `snapshots/seller_on_time_tier_snapshot.sql` — dbt snapshot over
  `int_seller_on_time_tier`, the SCD2 mechanism for the History extension.
- `macros/` — reusable generic tests (e.g. a "non-negative" test reused across
  `price` and `freight_value`).
- Tests in YAML beside models (`unique`, `not_null`, `accepted_values`,
  `relationships`) + custom SQL tests for ranges/quarantine, as generic test
  macros (reusable) or singular tests in `dbt/tests/` (one-off).
- `source()` for raw, `ref()` everywhere else.
- `profiles.yml` lives in-repo at `dbt/profiles.yml` (not `~/.dbt/`) since DuckDB's
  connection info is just a file path, not a secret — see `decisions.md` D10.

## 10. Scheduling (extension)
- GitHub Actions `cron` (daily) runs `python run_pipeline.py`.
- `run_log` table columns: `run_id`, `started_at`, `ended_at`, `rows_extracted`,
  `rows_loaded`, `rows_quarantined`, `status`.
- Advances the simulated `cutoff_date` each run so it ingests the next slice.

## 11. Dashboard (Dash)
Answers the question. ≥ 3 charts, ≥ 2 callbacks (TODO finalize):
- Late rate by product category (bar), filterable by region (callback).
- Late rate by seller on-time tier over time (uses SCD2).
- Late rate on holiday vs non-holiday periods (uses `dim_date`).
- Interactive filter: region / date range.

## 12. Open questions / risks
- Warehouse engine: DuckDB vs Postgres (see decision D7).
- Exact `on_time_tier` thresholds and rolling window.
- How much Olist history to load (keep volume small; a slice is fine).
- `is_late` handling for undelivered orders (NULL vs excluded) — confirm with the
  question's intent.

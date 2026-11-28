# Tasks

> Claim a task before starting it: put your name next to it, commit, push.
> Check it off when done. Log any real decision made along the way in
> `docs/decisions.md`, and append a `docs/worklog.md` entry either way before
> you stop for the session. Pull first, always — this file is only accurate
> if everyone reads it before claiming something.

Deadline: final repo (tagged `v1.0`) + report + slides, 2026-12-08 09:00.

## Timeline (target)

| When | What |
|---|---|
| Nov 28 – Dec 1 | Track A and Track B in parallel (below) |
| Dec 1–2 | **Integration** (joint): wire `fact_order_item`'s remaining FKs together |
| Dec 2–4 | Scheduling (Track A) + History extension (Track B), in parallel |
| Dec 4–5 | Dashboard finished, all tests finished |
| Dec 5–6 | Full end-to-end run, idempotency proof, bug fixes, tag `v1.0` candidate |
| Dec 6–8 (morning) | Report, slides, rehearsal, final tag, submit |

Report sections can be drafted early, in parallel with engineering — most of
the content (question/users, sources, architecture, grain rationale) already
exists in `CLAUDE.md` / `docs/DESIGN.md` / `docs/decisions.md`.

## Track A — core order pipeline — Christ
- [ ] `stg_olist__orders`, `stg_olist__order_items`
- [ ] `silver_orders` (standardize, flag invalid rows)
- [ ] `dim_date` (base: date spine, `is_weekend` — holiday flag comes from Track B)
- [ ] `fact_order_item` (minimal: orders + items only, no other FKs yet)
- [ ] First Dash chart: late rate by month
- [ ] Simulated watermark / cutoff-date logic
- [ ] `run_log` table
- [ ] GitHub Actions daily cron
- [ ] pytest tests for the extraction/staging path

## Track B — supporting dimensions + both APIs — Adam
- [ ] `stg_olist__products`, `stg_olist__sellers`, `stg_olist__customers`
- [ ] `silver_products` (+ category translation)
- [ ] `silver_sellers` / `silver_customers` (+ region seed join)
- [ ] `dim_product`, `dim_customer`, `dim_seller` (static first, no SCD2 yet)
- [ ] Unknown-member `-1` row in every dimension
- [ ] `stg_holidays`, `stg_fx`
- [ ] `silver_fx_rates` (carry-forward fill for gaps)
- [ ] `dim_date.is_brazil_holiday` (coordinate with Christ once `dim_date` skeleton exists)
- [ ] `price_usd` / `freight_usd` as-of join
- [ ] `silver_seller_rolling_on_time_rate`
- [ ] `int_seller_on_time_tier` + dbt snapshot (History/SCD2 extension)
- [ ] Point-in-time join in `fact_order_item` for the seller SCD2
- [ ] 2nd and 3rd Dash charts + callbacks

## Integration — joint, ~Dec 1–2
- [ ] Wire `fact_order_item`'s remaining FKs (seller/product/customer keys,
      holiday flag, USD measures) — do this one together, not in parallel,
      since you're both touching the same file
- [ ] Row-count checks before/after each join

## Tests & polish — joint, near the end
- [ ] ≥8 dbt tests with severities + quarantine (each of us tests our own models)
- [ ] ≥6 pytest unit tests total
- [ ] Full idempotency proof (second run produces identical tables)
- [ ] Tag `v1.0`

## Report & slides — joint, split by who built what
- [ ] Report: Extraction; Running & reliability — Christ (matches Track A)
- [ ] Report: Sources; Data model; Transformation & data quality; Results — Adam (matches Track B)
- [ ] Report: Question & users; Architecture; Limitations & next steps; Contributions & AI disclosure — joint
- [ ] Slides — joint

## Still open (carried over)
- [ ] Verify the Olist/Kaggle dataset license line
- [ ] Decide `is_late` handling for undelivered orders (NULL vs. excluded) — see `docs/decisions.md` D9
- [ ] Reassess whether History stays in scope given the timeline (CLAUDE.md §6 already flags it as droppable) — if Track B is running behind by Dec 4, drop this first, dbt + Scheduling already satisfy the two-extension requirement

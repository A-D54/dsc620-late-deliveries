# Tasks

> Claim a task before starting it: put your name next to it, commit, push.
> Check it off when done. Log any real decision made along the way in
> `docs/decisions.md`, and append a `docs/worklog.md` entry either way before
> you stop for the session. Pull first, always — this file is only accurate
> if everyone reads it before claiming something.

Build order follows `CLAUDE.md` §7. Deadline: final repo + report + slides,
2026-12-08 09:00.

## Milestone 2 — one source end-to-end (next up)
- [ ] `stg_olist__orders`, `stg_olist__order_items` (dbt staging) — Claimed by:
- [ ] `silver_orders` (standardize, flag invalid rows) — Claimed by:
- [ ] `dim_date` (date spine + `is_weekend`; holiday flag comes later) — Claimed by:
- [ ] `fact_order_item` (minimal: orders + items only, no other dims yet) — Claimed by:
- [ ] First Dash chart: late rate by month — Claimed by:

## Milestone 3 — remaining dimensions
- [ ] `stg_olist__products`, `stg_olist__sellers`, `stg_olist__customers` — Claimed by:
- [ ] `silver_products` (+ category translation) — Claimed by:
- [ ] `silver_sellers` / `silver_customers` (+ region seed join) — Claimed by:
- [ ] `dim_product`, `dim_customer`, `dim_seller` (static first, no SCD2 yet) — Claimed by:
- [ ] Unknown-member `-1` row in every dimension — Claimed by:

## Milestone 4 — the two APIs
- [ ] `stg_holidays`, `stg_fx` dbt models — Claimed by:
- [ ] `silver_fx_rates` (carry-forward fill for gaps) — Claimed by:
- [ ] `dim_date.is_brazil_holiday` — Claimed by:
- [ ] `price_usd` / `freight_usd` as-of join — Claimed by:

## Milestone 5 — incremental extraction + scheduling
- [ ] Simulated watermark / cutoff-date logic — Claimed by:
- [ ] `run_log` table — Claimed by:
- [ ] GitHub Actions daily cron — Claimed by:

## Milestone 6 — History (SCD2) extension
- [ ] `silver_seller_rolling_on_time_rate` — Claimed by:
- [ ] `int_seller_on_time_tier` + dbt snapshot — Claimed by:
- [ ] Point-in-time join in `fact_order_item` — Claimed by:

## Milestone 7 — tests, dashboard, polish
- [ ] ≥8 dbt tests with severities + quarantine — Claimed by:
- [ ] ≥6 pytest unit tests — Claimed by:
- [ ] Dash: 3 charts, ≥2 callbacks — Claimed by:
- [ ] Report — Claimed by:
- [ ] Slides — Claimed by:

## Still open (carried from worklog/decisions)
- [ ] Verify the Olist/Kaggle dataset license line
- [ ] Decide `is_late` handling for undelivered orders (NULL vs. excluded) — see `docs/decisions.md` D9
- [ ] Reassess whether History stays in scope given the timeline (CLAUDE.md §6 already flags it as droppable)

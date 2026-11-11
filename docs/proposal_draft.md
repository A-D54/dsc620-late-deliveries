# DSC 620 Project Proposal

**Project title:** Late Deliveries in a Brazilian E-Commerce Marketplace: which
categories, sellers and regions drive lateness, and does it get worse on holidays?

**Team:** [Your name, ID] and [Partner name, ID] — pair project.

**Topic:** T8 — An online store's late deliveries (from the catalogue).

---

## Question and users

**Question:** Which product categories, sellers and regions cause the most late
deliveries in the Olist marketplace, and do public holidays make lateness worse?

**Who asks it:** an operations / logistics lead at the marketplace who needs to know
*where* lateness concentrates (which product categories, which sellers, which customer
regions) and *whether* public-holiday periods amplify it, in order to target
interventions (seller coaching, capacity planning around holidays).

**Form of the answer (numbers/charts, not a topic):**
- Late-delivery rate (% of delivered orders arriving after the estimated date) by
  product category, by customer region, and by seller.
- Late-delivery rate during public-holiday periods vs ordinary periods.
- Late-delivery rate by seller reliability tier *as it stood at the time of the order*
  (via a slowly-changing seller dimension).

---

## Sources (3 sources, 2 types, incl. APIs)

| # | Source | Type | How we access it | Key needed | Change frequency | Terms of use |
|---|---|---|---|---|---|---|
| 1 | Olist Brazilian E-Commerce (9 related tables) | relational database | Download CSVs from Kaggle, load into our warehouse as the store's *operational database*, then extract with **SQL incrementally by order date** | Free Kaggle account to download; no API key for extraction | Static historical snapshot (orders ~2016–2018) — we **simulate** daily arrival by order date for the incremental extraction | Public Kaggle dataset, CC BY-NC-SA 4.0 (non-commercial/educational use) — *verify license line before submission* |
| 2 | Nager.Date public holidays (Brazil) | API | HTTP GET, holidays by year for country `BR` — `https://date.nager.at/Api` | No | Holiday calendars published per year | Free public API, open use |
| 3 | Frankfurter FX (ECB rates, BRL→USD) | API | HTTP GET, daily rates / ranges — `https://frankfurter.dev/` | No | Daily (ECB working days) | Free, open-source, ECB-sourced data |

---

## Proof (≥ 50 real records pulled by code, per source)

All three extractors are implemented (`src/extract/`) and have been run for real.
Full printouts are in `docs/proposal_proof/`.

- **Olist:** `python -m src.extract.olist_db` downloaded all 9 tables (already in
  hand as a Kaggle zip; the script also supports a fresh `KAGGLE_API_TOKEN`-based
  pull via the Kaggle API for a clean clone), loaded them into DuckDB
  (`raw_operational` schema), and ran `SELECT * FROM raw_operational.orders ORDER
  BY order_purchase_timestamp LIMIT 50` (the 50 oldest orders, 2016-09-04 to
  2016-10-04 — not an arbitrary/unordered 50). Row counts: 99,441 orders, 112,650
  order items, 32,951 products, 3,095 sellers, 99,441 customers. See
  `docs/proposal_proof/olist_proof.txt`.
- **Nager.Date:** `python -m src.extract.holidays_api` pulled Brazil public
  holidays for 2015–2024 — **141 records** across 10 years. See
  `docs/proposal_proof/holidays_proof.txt`.
- **Frankfurter:** `python -m src.extract.fx_api` pulled daily BRL→USD rates for
  2023-01-01 to 2023-05-01 — **84 records**. See
  `docs/proposal_proof/fx_proof.txt`.

Every raw response is saved untouched under `data/raw/` with a manifest entry
(`data/raw/manifest.json`: source, URL, timestamp, record count) per pull.

---

## Approach (how we'll engineer it)

- **Layers:** raw (untouched extracts + manifest) → staging (typed, cleaned, deduped,
  one model per source, as a **dbt** project) → a **star schema** warehouse.
- **Star schema grain:** one row per **order item** (`fact_order_item`), with
  `dim_product`, `dim_seller`, `dim_customer` and a `dim_date` carrying a
  **Brazil public-holiday flag** (source 2). Amounts converted to USD via source 3.
- **Incremental + idempotent:** watermark on order date with an overlap window; a
  re-run never duplicates rows.
- **Extensions (two required + one bonus):** **dbt** (the transform/test layer),
  **Scheduling** (a daily GitHub Actions run that logs each run to a `run_log` table),
  and **History** (a Type-2 slowly-changing `dim_seller` tracking each seller's
  on-time reliability tier over time, joined to facts as of the order date).
- **Data quality:** tests on every run (unique keys, not-null, accepted values, a
  relationships test, value ranges) with severities; failing rows quarantined with a
  reason; extracted / loaded / quarantined counts reconciled per run.
- **Serve:** a Dash app with 3+ charts and interactive filters answering the question;
  one command (`python run_pipeline.py`) runs extract → transform → test → load.

---

### Checklist before we submit this proposal
- [ ] Fill in both names and IDs.
- [ ] Confirm the topic is still free (email the instructor to claim T8).
- [x] Run all three extractors and attach the 50-record proofs.
- [ ] Verify the Olist license line.

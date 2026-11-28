# Tasks

> Claim a task before starting it: put your name next to it, commit, push.
> Check it off when done. Log any real decision made along the way in
> `docs/decisions.md`, and append a `docs/worklog.md` entry either way before
> you stop for the session. Pull first, always. This file is only accurate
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

Report sections can be drafted early, in parallel with engineering. Most of
the content (question/users, sources, architecture, grain rationale) already
exists in `CLAUDE.md` / `docs/DESIGN.md` / `docs/decisions.md`.

## Track A: core order pipeline (Christ)
- [x] `stg_olist__orders`, `stg_olist__order_items` (Christ, 2026-11-28)
- [x] `silver_orders` (standardize, flag invalid rows) (Christ, 2026-11-28)
- [x] `dim_date` (base: date spine, `is_weekend`, holiday flag comes from Track B)
      (Christ, 2026-11-28. Adam: add `is_brazil_holiday` to this same file)
- [x] `fact_order_item` (minimal: orders + items only, no other FKs yet;
      include the core business rules here: `is_late`, `days_late`,
      `delivery_days`) (Christ, 2026-11-28)
- [x] First Dash chart: late rate by month (Christ, 2026-11-28)
- [x] Simulated watermark / cutoff-date logic **with an overlap window**
      re-pulling the last N days (CLAUDE.md 3.3, named pair-scope
      requirement, not just "incremental") (Christ, 2026-11-28, see D20)
- [x] `run_log` table (Christ, 2026-11-28)
- [x] GitHub Actions daily cron (Christ, 2026-11-28. Written and the YAML
      checked locally, but it has not run on GitHub yet: it needs the
      `KAGGLE_API_TOKEN` repository secret and a merge to the default branch)
- [x] pytest tests for the extraction/staging path (Christ, 2026-11-28.
      17 tests in `tests/`, they cover extraction, run_log and a failing run.
      Staging itself is covered by the dbt tests)

## Track B: supporting dimensions + both APIs (Adam)
- [x] `stg_olist__products`, `stg_olist__sellers`, `stg_olist__customers`
- [x] `silver_products` (+ category translation)
- [x] `silver_sellers` / `silver_customers` (+ region seed join)
- [x] `dim_product`, `dim_customer`, `dim_seller` (static first, no SCD2 yet)
- [x] Unknown-member `-1` row in every dimension
- [ ] `stg_holidays`, `stg_fx`
- [ ] `silver_fx_rates` (carry-forward fill for gaps)
- [ ] `dim_date.is_brazil_holiday` (coordinate with Christ once `dim_date` skeleton exists)
- [ ] `price_usd` / `freight_usd` as-of join
- [ ] `silver_seller_rolling_on_time_rate`
- [ ] `int_seller_on_time_tier` + dbt snapshot (History/SCD2 extension)
- [ ] Point-in-time join in `fact_order_item` for the seller SCD2
- [ ] 2nd and 3rd Dash charts + callbacks

## Integration (joint, ~Dec 1-2)
- [ ] Wire `fact_order_item`'s remaining FKs (seller/product/customer keys,
      holiday flag, USD measures). Do this one together, not in parallel,
      since you're both touching the same file
- [ ] Row-count checks before/after each join

## Tests & polish (joint, near the end)
- [ ] ≥8 dbt tests with severities + quarantine (each of us tests our own
      models); **must include at least one relationships/FK test**, named
      separately in the pair-scope requirements
- [x] ≥6 pytest unit tests total (17 so far, all from Christ's track;
      Adam can add tests for the dimension and API code)
- [ ] Full idempotency proof (second run produces identical tables), done
      for the order pipeline by Christ, see `scripts/prove_idempotency.py` and
      `docs/proof/idempotency_run.txt`. Repeat it once the dimensions and
      APIs are wired in (add their tables to the script's `TABLES` list)
- [ ] Wire `run_pipeline.py` for real: extract → `dbt run` → `dbt test` →
      load, writing a timestamped log and a rows extracted/loaded/quarantined
      summary, done for the order path by Christ (extract, seed, run, test,
      reconcile, run_log). Still missing: calling the two API extractors, and
      a real quarantine count (it reports 0 for now)
- [ ] `docs/architecture.png`: sources → raw → staging → warehouse →
      dashboard diagram (needed for the report's Architecture section)
- [ ] `docs/schema.png`: star schema diagram, fact + dimensions, grain
      labeled (needed for the report's Data model section)
- [ ] Finalize README: verify the run instructions actually work from a
      clean clone, add the required dashboard screenshot
- [ ] Add the instructor as a collaborator on the private GitHub repo (get
      his username off Blackboard); required since the repo is private
- [ ] Tag `v1.0`

## Presentation prep (joint)
- [ ] Rehearse together, timed to 15 minutes + 5 min questions
- [ ] Both of us can answer questions on any part of the project, not just
      our own track (Questions is graded individually)

## Report & slides (joint, split by who built what)
- [ ] Report sections (Christ, matches Track A): Extraction; Running & reliability
- [ ] Report sections (Adam, matches Track B): Sources; Data model; Transformation & data quality; Results
- [ ] Report sections (joint): Question & users; Architecture; Limitations & next steps; Contributions & AI disclosure
- [ ] Slides (joint)

## Still open (carried over)
- [ ] Verify the Olist/Kaggle dataset license line
- [ ] Decide `is_late` handling for undelivered orders (NULL vs. excluded). See `docs/decisions.md` D9
- [ ] Reassess whether History stays in scope given the timeline (CLAUDE.md §6 already flags it as droppable). If Track B is running behind by Dec 4, drop this first: dbt + Scheduling already satisfy the two-extension requirement

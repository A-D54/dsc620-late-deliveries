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
- [x] `dim_product`, `dim_customer` (static), `dim_seller` (SCD2, see below)
- [x] Unknown-member `-1` row in every dimension
- [x] `stg_holidays`, `stg_fx` (Adam, 2026-11-29. Also added the `load_into_duckdb()`
      step to both API extractors, the D18 placeholder; `run_pipeline.py` now
      pulls both on a fresh machine)
- [x] `silver_fx_rates` (carry-forward fill for gaps) (Adam, 2026-11-29)
- [x] `dim_date.is_brazil_holiday` (Adam, 2026-11-29)
- [x] `price_usd` / `freight_usd` as-of join (Adam, 2026-11-29, in `fact_order_item`)
- [x] `silver_seller_rolling_on_time_rate` (Adam, 2026-11-29)
- [x] `int_seller_on_time_tier` + dbt snapshot (History/SCD2 extension)
      (Adam, 2026-11-29, see D21: `dbt/snapshots/dim_seller_history.sql`)
- [x] Point-in-time join in `fact_order_item` for the seller SCD2 (Adam, 2026-11-29)
- [x] 2nd and 3rd Dash charts + callbacks (Adam, 2026-11-29: late rate by
      product category, sortable; late rate by region x holiday, with a
      seller-region/customer-region toggle)

## Integration (joint, ~Dec 1-2)
- [x] Wire `fact_order_item`'s remaining FKs (seller/product/customer keys,
      holiday flag, USD measures). Done by Adam once both tracks had merged
      to master, since Track A's minimal fact was already in and Track B's
      dimensions were the only missing piece; not done jointly in person as
      planned, but nothing in the file was in flux on both sides at once
- [x] Row-count checks before/after each join (112,650 rows before and after,
      see docs/worklog.md)

## Tests & polish (joint, near the end)
- [x] ≥8 dbt tests with severities + quarantine (Adam, 2026-12-03: 97 dbt
      tests now, 96 pass + 1 real warn; the 122 quoted earlier was the whole
      `dbt build` node count, not tests. `quality.quarantine_orders`/
      `quarantine_order_items` hold real quarantined rows with a reason,
      `fact_order_item` excludes them, and `run_pipeline.py` reports the
      real count instead of a hardcoded 0. See D23)
- [x] ≥6 pytest unit tests total (17, all from Christ's track; still true
      that Adam's dimension/API code has no pytest coverage of its own,
      it is covered by the 87 dbt tests instead)
- [x] Full idempotency proof (second run produces identical tables), see
      `scripts/prove_idempotency.py` and `docs/proof/idempotency_run.txt`.
      Started by Christ for the order pipeline, extended by Adam (2026-11-29)
      to cover every Track B table too, all identical across two runs
- [x] Wire `run_pipeline.py` for real: extract → `dbt seed/run/snapshot/test`,
      writing a timestamped log and a rows extracted/loaded/quarantined
      summary. Christ built the order path; Adam added the two API loaders,
      the snapshot step (2026-11-29), and the real quarantine count (2026-12-03,
      see D23, it reports 7 order items as of the current data)
- [x] `docs/architecture.png`: sources → raw → staging → warehouse →
      dashboard diagram (Adam, 2026-12-03; `scripts/generate_diagrams.py`,
      since this machine has no graphviz/matplotlib/kaleido toolchain)
- [x] `docs/schema.png`: star schema diagram, fact + dimensions, grain
      labeled (Adam, 2026-12-03, same script)
- [x] Finalize README: verify the run instructions actually work from a
      clean clone (Adam, 2026-12-03: cloned into a scratch directory, fresh
      venv, no `.env`, manually placed the Olist CSVs the README's fallback
      describes since no real Kaggle token exists on this machine either;
      `run_pipeline.py`, `pytest`, and the dashboard build all worked with
      no fixes needed, even against newer unpinned dbt-core/duckdb/pandas
      versions than this machine has installed). Dashboard screenshots
      added (Adam, 2026-12-03): all three charts, real runs, in
      `docs/screenshots/dashboard_1.png`/`_2.png`/`_3.png`
- [x] Add the instructor as a collaborator on the private GitHub repo
      (Christ, 2026-12-07: not needed, nothing to do)
- [x] Add `KAGGLE_API_TOKEN` as a repository secret and trigger the
      `Daily pipeline` workflow once by hand from the Actions tab to confirm
      it runs on GitHub, not just locally (Adam, 2026-11-29: confirmed a
      clean cold start, run_log shows status=success, cutoff 2016-10-03,
      28 extracted / 28 loaded / 0 quarantined)
- [x] Tag `v1.0` (Christ, 2026-12-08, moved once to the dashboard-fix commit
      `34f0da7`; Adam confirmed on 2026-12-08 with `git pull --tags --force`
      that the tag, the full test suite, `run_pipeline.py`, and the dashboard
      all match and work from a pinned-requirements install)

## Presentation prep (joint)
- [ ] Rehearse together, timed to 15 minutes + 5 min questions
- [ ] Both of us can answer questions on any part of the project, not just
      our own track (Questions is graded individually)

## Report & slides (joint, split by who built what)
- [x] Report sections (Christ, matches Track A): Extraction; Running & reliability
      (Christ, 2026-12-07: wording smoothed, draft notes removed, facts checked
      against the code and the warehouse)
- [x] Report sections (Adam, matches Track B): Sources; Data model; Transformation & data quality; Results
      (Adam drafted; Christ's 2026-12-07 check fixed the test count, the FX
      range, the dim_date size and the holiday finding)
- [x] Report sections (joint): Question & users; Architecture; Limitations & next steps; Contributions & AI disclosure
      (Christ, 2026-12-07: reviewed and corrected, AI disclosure written from
      both our descriptions, Adam to confirm it reads right to him)
- [x] LaTeX report as the PDF deliverable (Christ, 2026-12-07): `docs/report/`,
      built by `python scripts/build_report.py` into `docs/report.pdf`
      (11 pages, limit is 12) and `docs/report_appendix.pdf` (6 pages,
      supplementary). Follows the assignment's section order, all numbers
      generated from the warehouse. Adam: read it, especially section 10 and
      the new analyses in section 7 (order-level holiday test, seller
      concentration), since the questions are graded individually. The older
      Word report (`docs/report.docx`, `scripts/build_report_docx.py`) is now
      redundant; decide together whether to delete it
- [x] Pin `requirements.txt` (Christ, 2026-12-08): runtime packages pinned to
      the versions in use (appendix, section H); authoring-only packages moved
      to `requirements-dev.txt`
- [x] Real seller tier history, and the report updated to match (Adam,
      2026-12-08, see D24): rebuilt the canonical warehouse day by day
      instead of `--full`; 734 of 3,095 sellers now carry genuine
      `dim_seller` history. Section 6 and the Limitations table no longer
      state the old one-version limitation as fact; both PDFs and
      `docs/proof/idempotency_run.txt` regenerated
- [x] Dashboard visual and interactive pass (Adam, 2026-12-08): card layout,
      a KPI row, Google Font, and a genuinely new 4th panel, "Seller
      reliability over time", an interactive view of the History
      extension (pick a seller with recorded tier changes, see their
      rolling on-time rate and tier version by version). 2 new pytest
      tests, 21 total. Screenshots retaken against the new design
      (`docs/screenshots/dashboard_1.png`-`_4.png`)
- [x] Slides, round 1 (Adam, 2026-12-08, see D26): `docs/slides.pptx`,
      a 14-slide pptxgenjs deck. Superseded same day, see D27: Christ's
      Beamer deck (next line) covers everything this one did plus a full
      speaker script and a 15-slide Q&A backup bank, and reuses the
      report's own generated numbers and TikZ style so it cannot drift
      from the report the way a separately-authored deck can.
- [x] Slides (Christ, 2026-12-08, see D27): `docs/slides.pdf`, 14 main
      slides + 15 backup, built from the report data by
      `python scripts/build_slides.py`; full speaker script in
      `docs/slides/script.md`, questions drill in `docs/slides/qa.md`.
      Adopted as the one deck for the submission. Adam (2026-12-08):
      updated the two places it had gone stale by the time it was merged
      in, the History/SCD2 slide (still said "each seller has 1 version"
      from before the real-history rebuild, D24) and the dashboard slide
      (still showed 3 panels and the old plain-white screenshots, before
      the D25 visual pass); read and corrected his half of `script.md`
      and `qa.md`
- [ ] Rehearse the talk aloud with the script, timed (target 14:15), and do the
      live-demo dry run on the presenting laptop (`script.md`, "Before you start")

## Still open (carried over)
- [x] Verify the Olist/Kaggle dataset license line (Adam, 2026-12-06:
      CC BY-NC-SA 4.0, attribution-noncommercial-sharealike; a student
      project is covered. `CLAUDE.md`'s source table updated with the real
      license name instead of the generic placeholder)
- [x] Decide `is_late` handling for undelivered orders (NULL vs. excluded).
      Decided and built per D9: `fact_order_item.is_late` is a plain
      `delivered_date > estimated_date` comparison, and `delivered_date` is
      only ever populated for orders where `is_delivered` is true, so it is
      NULL (not false, not excluded) for every undelivered order. Confirmed
      directly against the warehouse, not just by reading the decision
- [x] Reassess whether History stays in scope given the timeline. Moot now:
      it is built (SCD2 `dim_seller` via a real dbt snapshot, confirmed
      3,096 rows with real Good/Average/Poor/Unrated tiers) and nobody fell
      behind, so there is nothing left to drop

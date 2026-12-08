# Questions drill (5 minutes, graded individually)

The Questions grade is individual and about understanding your own code. Either of us can be asked
about any part. Answers below are short on purpose: say them in your own words, then show the page.

**Page guide for the PDF.** Main slides are pages 1 to 14. Backup: 15 index, 16 B1 demo output,
17 B2 dbt layers, 18 B3 tests, 19 B4 seller history, 20 B5 cold start and overlap, 21 B6 FX,
22 B7 run log, 23 B8 quarantine rules, 24 B9 categories, 25 B10 region by holiday, 26 B11 decisions,
27 B12 who did what, 28 B13 reproduce, 29 B14 idempotency table.

Items marked **check** are things the other person should confirm in the code before the day.

---

## Christ's track: extraction, incremental feed, run log, operations

**1. How does the incremental extraction work?** (slide 5, page 20)
It reads from `raw_operational` with SQL. The watermark is the latest purchase timestamp already in
`raw.orders`; the cutoff moves 30 days forward per run; the window starts at the watermark minus 7
days and ends at the cutoff. Orders and their items in the window are loaded into the `raw` schema,
and the watermark and cutoff are saved in `pipeline.watermark`.

**2. Why a 7-day overlap?**
So a row that changed after its first load, for example a status or a delivery date, is corrected on
the next pull instead of staying stale. A test pins this: a changed source row inside the overlap is
updated.

**3. What stops duplicates when the same orders are pulled twice?**
Inside one transaction the extractor deletes the rows of the windowed orders (orders and items) from
`raw` and inserts them again, so the key `order_id` is replaced, not appended. Staging also keeps the
latest load per natural key, so downstream always sees one row.

**4. What if the extraction fails halfway?**
The delete and insert are one transaction and roll back on any error, so `raw` is never left with half
a window. The pipeline then writes a `failed` row to `run_log` and exits with a non-zero code.

**5. Can the cutoff go backwards?**
No. A cutoff earlier than the saved one raises an error, and a test covers it.

**6. What does `--no-advance` do, and `--full`?** (page 16)
`--no-advance` keeps the saved cutoff, so the run re-pulls only the overlap and changes nothing.
`--full` moves the cutoff to the last order date, which is how the warehouse is caught up in one go.

**7. How do you prove a second run changes nothing?** (slide 6, pages 16 and 29)
`scripts/prove_idempotency.py` runs the pipeline in both modes and compares 19 tables by row count and
a content hash, ignoring the load timestamp. The result is IDEMPOTENT. A cold start and a late edit
are covered by pytest instead, because the proof starts from a caught-up warehouse.

**8. What is in `run_log`, and what does "quarantined" count?** (page 22)
One row per run: run id, start and end, status, cutoff, watermark before and after, rows extracted,
loaded and quarantined, and a message.
Quarantined counts items that left the fact table, so it reads 0 before 2026-12-03 and 7 afterwards
(D23).

**9. How does the scheduling work?** (slide 13)
A GitHub Actions workflow runs daily at 05:17 UTC and on demand. It runs pytest, restores the cached
warehouse so the watermark survives, runs the pipeline, prints the last `run_log` rows, saves the
cache and uploads the logs. A cold start on Actions loaded 28 orders with 0 quarantined.

**10. How are secrets handled?**
The Kaggle token is `KAGGLE_API_TOKEN` in `.env`, which is gitignored; `.env.example` lists only the
names. On Actions it is a repository secret. The two APIs need no key (D13).

**11. How do you treat the APIs politely, and what happens on an error?**
Nager.Date is called once per year with a short pause between calls, a User-Agent header and a
timeout; Frankfurter is one range call. Any HTTP error stops the run with a clear error. There is no
retry with back-off, and we say so as a limitation (slide 14).

**12. What do the pytest tests cover?** (page 20)
19 tests: 13 on the extraction (window and cutoff arithmetic, extracted equals loaded, a second run
changes nothing, overlap re-pull never duplicates, a changed row is updated, a full load matches the
source, the cutoff cannot go backwards), 4 on `run_log` and the failure path, 2 on the dashboard
category ordering.

---

## Adam's track: model, quality, dashboard, analysis

**13. What is the grain and why?** (slide 7)
One row per order item (`order_id`, `order_item_id`). An order has several items from different
sellers and products, so lateness must be attributed per item. Delivery timing is per order and is
carried onto each item. Payments are per order and would fan the fact out, so they are not joined.

**14. How do you make sure a join does not change the row count?** (slide 8)
We check the count after every join into the fact. 112,650 items go in; the only drop is 7 items that
belong to quarantined orders; every other join keeps 112,643. Dimension keys are tested unique, and
unknown members absorb missing keys instead of dropping rows.

**15. Why is `dim_customer` keyed on `customer_unique_id`?** (slide 8, D15)
`customer_id` is created per order, so 99,441 rows hide 96,096 people. 122 people have conflicting
state or city across orders, resolved by a fixed tie-break (lowest `customer_id`) so the result is
deterministic.

**16. How is the seller history (SCD2) built, and what does it not show?** (slide 13, page 19)
A dbt snapshot with the check strategy on `on_time_tier`, which is banded from the seller's rolling
on-time rate. The fact joins to the version in effect at the order date (first version backdated to
1900-01-01, so every order finds a row). Built by rebuilding the warehouse day by day, so the history
is real: 734 of 3,095 sellers carry more than one version, up to 10 for the most-changed seller.
Limits: poor is late by construction, the tier uses hindsight, and 156 of 177 poor sellers have under
10 deliveries.

**17. What happens when a test fails?** (slide 9, pages 18 and 23)
Stop severity aborts the run (96 tests). Quarantine moves failing rows to a table with a reason and
the run continues: 6 orders, 7 items. Warn logs and continues: 8 delivered orders without a date.

**18. What are the three layers for, and what goes where?** (slide 4, page 17)
Silver conforms: values every consumer would agree on, no business thresholds. Gold classifies:
anything that depends on a rule, such as `is_late`, the tier or the holiday flag.

**19. How are reais converted to dollars?** (page 21)
The ECB quotes business days only, so each order uses the last quote on or before its purchase date,
carried forward, never interpolated. A flat rate would be wrong because BRL moved 27 percent.

**20. Why does the holiday effect change sign when you adjust?** (slide 12)
Unadjusted 6.22 against 6.79 is not significant. Lateness varies from 0.6 to 18 percent by month and
holidays are spread unevenly across months, so month confounds it. Within the same month, a
Mantel-Haenszel analysis gives an odds ratio of 0.75. It is an association, not a cause.

**21. Why orders for the holiday test but items elsewhere?**
Items of one order share one delivery, so they are not independent. The holiday test counts each order
once; the rates elsewhere are item-weighted because the fact is item grain, and the report says so.

**22. Why do the highest category rates come from tiny categories?** (slide 11, page 24)
With 30 to 40 items one late item moves the rate by about 3 points, and the intervals are wide.
Largest contributors are simply the biggest categories.

**23. What does each dashboard panel read, and how are the callbacks wired?** (slide 10)
All four read only the gold schema through the fact and dimensions (panel 4 reads
`gold.dim_seller_history` directly). Panel 2 has a radio button that re-sorts the category data;
panel 3 has a radio button that switches the grouping between seller and customer region; panel 4 is
a dropdown that picks which seller's tier history to plot, the bonus beyond the three required
charts. Undelivered items and months under 100 items are excluded. **check** the exact callback ids
in `dashboard/app.py` before the day.

**24. What did the AI assistant get wrong?** (slide 14)
In the final review the category chart sorted descending and then took the last 15, so "Highest late
rate" showed the 15 lowest. We fixed the sort and added a regression test. This is also why we check
every number against the warehouse.

---

## Questions both of us should be ready for

**Why DuckDB and not Postgres?** One file, no server, nothing to keep in sync between two laptops (D7).
At this size it is fast; for more data we would move to a server database with the same dbt models.

**What would you do with another week?** Add retry with back-off to the extractors, a minimum-order
rule for seller tiers, a seller-level view in the dashboard, and run the order-level holiday analysis
by region.

**What if the source schema changes?** The not-null, unique, accepted-values and relationships tests
fail with stop severity, so the run aborts before bad data reaches the fact.

**How do you know the numbers in the report are right?** They are generated from the warehouse by
`scripts/report_data.py`; the slides use the same file. Counts reconcile on every run.

## Cross-training (read before the day)

- Christ reads: `dbt/models/gold/facts/fact_order_item.sql`, `dbt/snapshots/dim_seller_history.sql`,
  `dbt/models/quality/quarantine_orders.sql` and `quarantine_order_items.sql`, `docs/decisions.md`
  D15, D16, D21, D23, and the holiday analysis in report section 7.
- Adam reads: `src/extract/olist_incremental.py`, `run_pipeline.py`, `src/load/run_log.py`,
  `scripts/prove_idempotency.py`, `.github/workflows/pipeline.yml`, `docs/decisions.md` D6, D20.
- Both read the other half of `docs/slides/script.md` once aloud.

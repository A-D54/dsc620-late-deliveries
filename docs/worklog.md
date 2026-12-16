# Worklog

> End-of-session handoff notes. Append, never rewrite. Read this first each session.

## 2026-11-11

Scaffolded the repo: folder layout from `CLAUDE.md`, stub files
(`run_pipeline.py`, `dashboard/app.py`, `README.md`). Decided on the warehouse
engine: DuckDB only, one file, three schemas (`raw_operational`, `staging`,
`marts`). See `docs/decisions.md` D7. Added the full dbt project structure
(`dbt_project.yml`, `profiles.yml` in-repo, `seeds/`, `snapshots/`, `macros/`,
dbt's own `tests/`). See D10. Added a `region` attribute to
`dim_customer`/`dim_seller` via a hand-authored state→region seed, since the
question asks about regions and state/city alone didn't answer that. See D11.
Also restructured `dbt/models/` from a flat `staging`/`marts` into four
layers: `staging` (1:1 rename+dedup), `silver` (conform: standardize/null/
flag/join descriptive attrs), `gold/dimensions`, `gold/facts`, matching the
dbt layering one of us uses at work. See `docs/decisions.md` D12. No real
extraction/transform/load code written yet; not yet committed.

**Next:** Milestone 0: prove all three sources by pulling ≥50 real records
from each with code (Olist via DuckDB SQL, Nager.Date, Frankfurter), for the
proposal due 2026-11-14 23:59. Then finalize and submit the one-page proposal.

**Open questions:**
- Confirm the topic-claim email (T8) actually went out to the instructor.
- `is_late` handling for undelivered orders (NULL vs excluded from the
  denominator), still open. See `docs/DESIGN.md` §12 and `docs/decisions.md` D9.
- Olist dataset license line: verify before submission.

## 2026-11-11 (later): Milestone 0 complete

All three sources proven with real code, real output from
`src/extract/{manifest,holidays_api,fx_api,olist_db}.py`. Results:
- Nager.Date: 141 Brazil holiday records, 2015-2024.
- Frankfurter: 84 daily BRL->USD rates, 2023-01-01 to 2023-05-01.
- Olist: all 9 tables loaded into DuckDB (`raw_operational` schema), 99,441
  orders, 112,650 order items, 32,951 products, 3,095 sellers, 99,441 customers.

Proof printouts saved to `docs/proposal_proof/*.txt`. Raw responses saved
untouched under `data/raw/` with a manifest entry per pull
(`data/raw/manifest.json`); confirmed `.gitignore` keeps all of `data/`
(171MB incl. CSVs and the DuckDB file) out of git.

Kaggle auth turned out to be a single `KAGGLE_API_TOKEN` (not the legacy
username+key). See `docs/decisions.md` D13. For this run the dataset zip was
downloaded manually (token wasn't generated yet); the loader itself
(CSV -> DuckDB) is fully code-driven, and later runs will use the token via
the Kaggle API.

**Next:**
- Finish the proposal: team names/IDs, confirm the topic-claim email was sent,
  verify the Olist license line, export to a one-page PDF. Due 2026-11-14 23:59.
- Then Milestone 2 (`CLAUDE.md` §7): one source end-to-end, `stg_orders`/
  `stg_order_items` -> `silver_orders` -> minimal `fact_order_item` + `dim_date`
  -> one Dash chart.

**Open questions:** same as above, plus: should `KAGGLE_API_TOKEN` get
exercised for real (vs. relying on the manual zip) before final submission,
to have a clean answer for "how did you actually get this data" in Q&A?
(Leaning yes: it's cheap to do once both of us need the data, and it's the
literal grading criterion "code-driven" for extraction.)

**Caught and fixed:** the Olist proof query was `LIMIT 50` with no
`ORDER BY`. Checked the date range of the result (2017-01-23 to 2018-08-09,
scattered across almost the full 2016-09-04..2018-10-17 table range) and
confirmed it was returning an arbitrary 50, not the oldest. Changed to
`ORDER BY order_purchase_timestamp LIMIT 50`, now genuinely the 50 oldest
orders. Matters beyond the proof: the real incremental watermark extraction
(D6) depends on pulling rows in date order, not file order, so this is the
habit to keep from here on.

## 2026-11-11 (later still): Proposal built as a Word doc

`docs/proposal.docx` built via `scripts/build_proposal_docx.py`
(python-docx), cover page (LAU logo, title, course, instructor, group
members) + one-page body + Appendix A with proof tables for all three
sources (Olist 50 oldest orders, 141 holidays, 84 FX rates). Verified
visually by converting to PDF via Word COM automation (PowerShell) and
rendering pages with PyMuPDF, since this machine has no Node/pandoc/
LibreOffice; Word itself plus python-docx covers it instead.
`docs/proposal.pdf` is a byproduct of that same conversion, kept alongside.

**Next / reminders:**
- Still unconfirmed: topic-claim email to the instructor actually sent, and
  the Olist/Kaggle license line verified.
- To change the proposal's content, edit `scripts/build_proposal_docx.py` and
  re-run it. Don't hand-edit the generated `docs/proposal.docx`; a re-run
  would overwrite it.
- Due 2026-11-14 23:59.

## 2026-11-11 (corrected): Two mistakes fixed on the proposal

Caught two problems with the first `proposal.docx` draft:
1. **8 pages, not one.** The rubric says "one page." Rebuilt tight: cover
   page (separate, standard practice) + exactly one content page (team,
   topic, question/users, sources table, proof line, approach); confirmed
   by rendering to PDF and counting pages (now 2 total: cover + 1).
2. **The Appendix A data tables proved nothing.** They were built by
   re-querying already-extracted data and reformatting it into clean Word
   tables, indistinguishable from hand-curating the same data into Excel and
   screenshotting it. Real proof needs to show the actual command plus live
   terminal output. Fixed: `scripts/build_proposal_docx.py` now expects real
   screenshots in `docs/proposal_proof/screenshots/{olist,holidays,fx}.png`
   (run the extractors in a real terminal and screenshot the command +
   output) and embeds those images directly: no more reformatted tables.
   Appendix is skipped gracefully until those files exist.

**Lesson for later deliverables (report, slides):** "proof of execution"
always means a screenshot/printout of the actual run, never a re-rendering of
the resulting data after the fact, however accurate. Re-apply this when
building the final report's reliability section (re-run proof, row-count
reconciliation).

**Next:** run the three extractors in a real PowerShell session (venv
activation hit the default script-execution policy; worked around by
calling `.venv\Scripts\python.exe` directly instead of activating) and save
screenshots to `docs/proposal_proof/screenshots/`, then re-run
`scripts/build_proposal_docx.py` to add Appendix A for real.

**Done:** ran all three extractors and screenshotted them for real
(PowerShell prompt + command + live output visible in each). `docs/proposal.docx`
rebuilt with Appendix A now showing the actual screenshots, 4 pages total
(cover + 1 content page + 2 pages of screenshots). Proposal content itself is
confirmed one page. Still outstanding before submission: topic-claim email to
the instructor, and the Olist/Kaggle license line, both still unconfirmed.

## 2026-11-11 (restructured)

Took a second pass on `docs/proposal.docx`:
- Reordered to match the project description's own structure: Team/Topic
  first, then explicitly labeled **Question:** / **Who would ask it:** /
  **Answer form:** (previously these were blended into one paragraph).
- Sources table was unclear and factually wrong about keys: "Kaggle CSV ->
  DuckDB operational store, SQL extraction by order date" told the reader
  nothing, and every row said "No" for key needed. Fixed: Olist genuinely
  does need a key (a free Kaggle account + personal API token to use the
  Kaggle API); only Nager.Date and Frankfurter are truly keyless (confirmed
  via direct `curl` tests, no auth headers). Rewrote "how we access it" as a
  full plain-English sentence per source.
- "Approach" was engineering shorthand (arrows, slash-separated jargon), not
  readable to an instructor. Rewritten as two real paragraphs in plain English.
- Hit the same near-full-page blank-page bug as the first cover-page version:
  `doc.add_page_break()` on a fresh paragraph can itself overflow to a new
  page when the preceding content ends very close to the page bottom. Fixed
  the same way: attach the break to the last real paragraph's own run
  (`paragraph.add_run().add_break(WD_BREAK.PAGE)`) instead of a separate
  `add_page_break()` call. Worth remembering if this happens again anywhere
  else in the generated docs for this project.
- Final layout: cover (1) + one content page (2) + 2 pages of screenshots
  (3-4). Tuned font to 10pt and margins to 0.9in sides / 0.6in top-bottom to
  fit everything on the single content page without crowding.

## 2026-11-14, Source links and Kaggle key wording fixed

Two more corrections, both legitimate:
- The Source column's URLs were raw templated API endpoints
  (`date.nager.at/api/v3/PublicHolidays`, `api.frankfurter.dev/v1`); these
  404 or dump bare JSON when actually clicked, since they need real path
  parameters to resolve. Fixed to the human-readable landing pages the
  course PDF itself gives: `date.nager.at/Api` and `frankfurter.dev`.
  Lesson: a "source URL" in a document meant for a human reader must be a
  URL that human can actually open, not the technical endpoint the code
  calls; those are different things and both have their place (endpoint in
  the "how we access it" description, landing page as the clickable link).
- The Kaggle "key needed" claim ("a free Kaggle account AND a personal API
  token") overstated what's actually required: proved by manually clicking
  Download in the browser (logged into a free account) that no token is
  needed just to access the data. A token is only needed if *code* does the
  download instead of a human clicking, which matters for the Extraction
  rubric criterion but is a different claim. Fixed to be accurate about
  which part needs what.
- Hit the one-page overflow again after lengthening some cells; fixed for
  good this time by reducing margins to 0.45in top/bottom and table font to
  8pt, rather than continuing to trim wording cell-by-cell. Final: 4 pages
  (cover + 1 content page + 2 screenshot pages).

Sent the proposal to the instructor the same day, ahead of the 23:59 deadline.

## 2026-11-28: Picking back up, repo not yet pushed

Two weeks since the proposal went out. Status check: nothing committed since
the Nov 14 fixes (3 commits total, all local, no GitHub remote yet).
Milestone 2 (the actual pipeline beyond extraction) hasn't started. Final
submission (tagged repo + report + slides) is due 2026-12-08 09:00, 10 days
out from here.

Created the private GitHub repo (`dsc620-late-deliveries`) and wired it up as
`origin`. Dropped `docs/proposal_draft.md` (superseded by `proposal.docx`) and
added `.vscode/`/`.idea/` to `.gitignore` before the first push, for a cleaner
repo. Instructor will be added as a collaborator once we have a username.

**Next:** push `master`, then start Milestone 2 for real: `stg_orders` /
`stg_order_items` -> `silver_orders` -> a minimal `fact_order_item` + `dim_date`
-> one Dash chart. Given the timeline, worth reassessing whether the History
extension stays in scope or drops to "bonus attempt" (CLAUDE.md §6 already
flags this as the droppable one).

## 2026-11-28 (later): Formalized the two-person handoff protocol

Added `docs/tasks.md`: a claim-before-you-start checklist seeded from
`CLAUDE.md` §7's build order, broken into Milestones 2-7 plus a carried-over
"still open" section (license line, `is_late` handling, History scope
reassessment). Tightened `CLAUDE.md` §8 into an explicit numbered protocol
(pull -> read worklog/decisions/tasks -> claim a task -> log decisions as
they happen -> worklog entry + commit + push before stopping), and added a
one-paragraph "picking this up cold" note at the top of the file so anyone
(or anything) opening the repo for the first time knows the reading order.
README now points to the same four files under a short "Working together"
section, and has the real team names filled in instead of placeholders.

**Next:** claim a task in `docs/tasks.md` first, then actually start Milestone 2.

## 2026-11-28 (later): Split the remaining work into two tracks

Planned out how the two of us split Milestones 2-7 with 10 days left. Two
tracks converging once at the fact table rather than splitting by milestone
number. See `docs/decisions.md` D14 for the full reasoning. Short version:

- **Track A (Christ):** core order pipeline, orders/items staging+silver,
  base `dim_date`, minimal `fact_order_item`, first Dash chart, then
  incremental watermark + `run_log` + GitHub Actions scheduling.
- **Track B (Adam):** the other three dimensions (+ region, + unknown-member
  rows), both APIs (holidays, FX, carry-forward, as-of USD conversion), then
  the History/SCD2 extension, then the remaining two Dash charts.
- **Integration point (~Dec 1-2, joint):** wire `fact_order_item`'s
  remaining FKs together. This is the one place both of us touch the same
  file, so do it together instead of in parallel.

Rewrote `docs/tasks.md` with the actual timeline (target dates through
Dec 8) and claimed each task under the right name per track. Also fixed a
misattribution while in `docs/decisions.md`: D12 credited the
staging/silver/gold layering to "a partner's professional dbt practice".
That was actually my own work experience, not Christ's. Corrected to avoid
either of us getting tripped up explaining it in Q&A.

**Next:** both of us pull, read `docs/tasks.md`, and start on our own track.

## 2026-11-28 (later still): Branching workflow + first real dbt models

Switched the default branch to `main` (was `master`), and set up branch
protection so merges to `main` need review. Christ gets a hard block since
GitHub never allows self-approval on your own PR. Started Track B on
`track-b/dimensions` rather than committing straight to `main` going forward.

Built the first real dbt models in the project: `stg_olist__products`,
`stg_olist__sellers`, `stg_olist__customers`, plus `_sources.yml` (declaring
`raw_operational` once, with every table either track will need, to avoid
both of us needing to edit the same source block later) and a schema.yml
with unique/not_null tests on each natural key. This was also the first time
`dbt run` actually executed in this project. It worked (profiles.yml's path
resolution concern from Milestone 0 is resolved), but it surfaced a real bug:
models landed in DuckDB's default `main` schema instead of `staging`,
contradicting our own D7/D12 schema-per-layer decision. Fixed with the
standard dbt `generate_schema_name` override (use the custom schema name
exactly, no target-schema prefix) plus `+schema:` config per layer in
`dbt_project.yml`. Re-ran: models now land in `staging.*` correctly.

Row counts matched the extraction proof exactly (32,951 products, 3,095
sellers, 99,441 customers): no loss or duplication. All 8 dbt tests pass.

Noted but deliberately deferred: `customers` has both `customer_id`
(Olist's per-order pseudo-key) and `customer_unique_id` (the real repeat
customer, already decided as `dim_customer`'s natural key per CLAUDE.md §5).
Staging stays at the raw table's native grain (`customer_id`); collapsing to
`customer_unique_id` is `silver_customers`' job, not staging's.

Also gitignored `dbt/.user.yml` (dbt's own auto-generated local tracking
file, created on first run, not project config).

**Next:** `silver_products` (+ category translation), `silver_sellers` /
`silver_customers` (+ region seed join, + the customer_unique_id collapse).

## 2026-11-28 (later still): Half of Track B done, three dimensions built

Half of Track B's remaining tasks (4 of the 8 checklist lines that were
still open): `silver_products`, `silver_sellers`, `silver_customers`, and
`dim_product`/`dim_customer`/`dim_seller` (static, with unknown-member rows).
Stopped here deliberately rather than pushing into `stg_holidays`/`stg_fx`:
those need a real design decision first (see "Open questions" below), not
just more SQL.

Also built `stg_olist__product_category_translation`, a staging model that
was missing (the seed/translation join needs it to go through `ref()`, not
a direct `source()` reference from silver).

Two real data-quality findings from profiling, both handled deliberately
rather than silently:
- `customer_id` vs `customer_unique_id`: 2,997 customers ordered more than
  once, 122 of those with genuinely conflicting state/city. Picked one row
  per `customer_unique_id` deterministically (lowest `customer_id`) rather
  than joining to orders for recency, which would've pulled a fact-grain
  dependency into a dimension model. See `docs/decisions.md` D15.
- Product category: 13 products have a Portuguese category name with no
  match in the translation table, 610 have no category at all. Used a
  fallback chain (English translation, then the raw Portuguese name, then
  an explicit "unknown category" label) instead of dropping or nulling
  those 623 products, since "late rate by category" is one of the three
  dashboard charts and silently losing rows there would be worse than
  naming the gap. See D16.

Also fixed the same schema-landing bug from last session, this time for
seeds: `dbt seed` landed `br_state_region_map` in `main` because
`dbt_project.yml`'s schema config only covered `models:`. Added a `seeds:`
block (`+schema: staging`), re-ran with `--full-refresh`, dropped the stale
`main.br_state_region_map`. See D17.

Full `dbt build` (seed + all models + all tests) passes: 1 seed, 10 models,
23 tests, all green. Row counts verified: `dim_product` 32,952 (32,951 real
+ 1 unknown), `dim_customer` 96,097 (96,096 + 1), `dim_seller` 3,096
(3,095 + 1). Region breakdown on `dim_customer` looks sane (Southeast
65,886, South 13,688, Northeast 9,136, Central-West 5,592, North 1,794,
unknown 1).

**Open questions:** `stg_holidays`/`stg_fx` need a design decision before
building them: the holidays/FX JSON files currently only exist as files
under `data/raw/`, never loaded into DuckDB tables, so there is no source()
table for dbt to read yet. Two options worth discussing before picking one:
(a) extend the Python extractors to also load into a DuckDB table (mirrors
how Olist works), or (b) have the staging model read the JSON directly via
DuckDB's `read_json_auto()`, skipping source() for these two (the FX JSON
in particular is a nested object, not a flat array, so this needs an
UNNEST and is not a trivial one-liner). Raising this rather than picking
silently since it is a real architecture choice, not just more SQL.

**Next:** decide the holidays/FX loading approach, then `stg_holidays`,
`stg_fx`, `silver_fx_rates`, `dim_date.is_brazil_holiday`, the USD as-of
join.

## 2026-11-28 (later still): Holidays/FX loading approach picked; README fixed

Decided D18: load holidays/FX into DuckDB via Python (same pattern as
`olist_db.py`), not by having a staging model read the JSON files directly
with `read_json_auto()`. Not built yet, logged so the choice is not lost.

Separately: realized `README.md`'s "How to run" was still the original stub
pointing at `run_pipeline.py`, which does nothing yet, so there was no
written answer anywhere for "how does my partner get the data onto his own
machine" since `data/` is gitignored. Fixed: README now has the real,
current steps (run the three extractors directly, then `dbt build`), with
a note that this collapses to one command once `run_pipeline.py` is wired
up. Also fixed the Architecture section, which still described the old
flat staging/marts layout from before the silver/gold split (D12);
it had never been updated after that decision.

## 2026-11-28 (evening), update by Christ: first slice of Track A is in

Set up this machine from scratch: created the venv, installed the
requirements, put the Kaggle token in `.env`, and ran all three extractors.
Olist loaded with the same counts as the Milestone 0 proof (99,441 orders,
112,650 order items), and `dbt build` passed. Work is on the branch
`track-a/core-orders`, with one small commit per step.

Built, in order: `stg_olist__orders`, `stg_olist__order_items`,
`silver_orders`, a base `dim_date`, a minimal `fact_order_item`, and the first
dashboard chart (late rate by purchase month). The full `dbt build` is 51 steps
(the seed, 8 models and their tests) and all pass. The fact has 112,650 rows, the same as the order items, and a
second run gives the same table. Of the delivered items, 6.6% are late, with
peaks in 2017-11 and 2018-03 (about 18%).

Things found in the data, see `docs/decisions.md` D19: 8 orders say delivered
but have no delivery date, 6 canceled orders have one, and 775 orders have no
items at all, so they are not in the fact (expected at item grain). The first
and last months of the data have very few items, so the chart skips months with
fewer than 100 delivered items.

Fixed one thing on this laptop: Python could not verify HTTPS certificates
(the network re-signs traffic with a company certificate), so the Kaggle and
API calls failed. I made the venv use the Windows certificate store through
`truststore` and a `sitecustomize.py` inside `.venv`. That lives only in the
gitignored venv, so Adam will not need it, but anyone behind the same network
will hit the same error.

For Adam: `dbt seed` puts `br_state_region_map` in the `main` schema, not in
its own schema like the models. Probably worth fixing in `dbt_project.yml`
when you do `silver_sellers` and `silver_customers`. Also, add
`is_brazil_holiday` straight into `dim_date.sql`, it is the only date
dimension.

**Next:** the simulated watermark with an overlap window, `run_log`, the
GitHub Actions cron, and the pytest tests for extraction and staging. Not
pushed yet, waiting for Christ to say go.

**Open questions:** none new. The Olist license line is still unverified.

## 2026-11-28 (night), update by Christ: second slice of Track A is in

Everything left in Track A is done: the incremental feed with a watermark and
overlap window, the `run_log` table, the daily GitHub Actions workflow and
the pytest tests. Same branch, `track-a/core-orders`, one small commit per
step. Design reasoning is in `docs/decisions.md` D20.

What changed in how the project works:
- There is now a `raw` schema between the operational database and dbt.
  `src/extract/olist_incremental.py` pulls orders and items by purchase date
  into `raw.orders` and `raw.order_items` (upsert on `order_id`). The cutoff
  moves 30 days per run and the last 7 days are pulled again as the overlap.
  The watermark lives in `pipeline.watermark` in the same DuckDB file.
- `stg_olist__orders` and `stg_olist__order_items` read from `raw` now.
  Products, sellers and customers still read `raw_operational`, so Adam's
  models did not change. One side effect: dbt needs `raw.orders` to exist, so
  build models with `python run_pipeline.py`, not `dbt run` alone, at least
  once first.
- `run_pipeline.py` is real: it extracts, checks that extracted equals loaded
  plus quarantined, runs `dbt seed`, `dbt run` and `dbt test`, writes a log and
  a `pipeline.run_log` row, and returns 1 if anything fails (the failed run
  still gets its row). Options: `--no-advance`, `--full`, `--cutoff-date`.
- `.github/workflows/pipeline.yml` runs it daily at 05:17 UTC and caches
  `data/warehouse.duckdb` between runs so the watermark survives.

Proof it works, on the full data: `python scripts/prove_idempotency.py` runs
the pipeline with `--full`, then again with `--no-advance`, and compares seven
tables from raw to the fact. All seven have the same row counts and the same
content hash after the second run (99,441 orders, 112,650 items). The output
is saved in `docs/proof/idempotency_run.txt`. dbt: 51 steps pass (42 tests).
pytest: 17 pass, and I checked they can fail by breaking the upsert for a
moment (4 went red).

Not done, and you should know:
- The workflow has not run on GitHub yet. Scheduled workflows only run from
  the default branch, and it needs a `KAGGLE_API_TOKEN` repository secret
  (Settings, Secrets and variables, Actions). After the merge, start it once by
  hand from the Actions tab to see it work, and check that the cache restores
  on the second run.
- `rows_quarantined` is always 0. Nothing is moved to a quarantine table yet,
  that is part of the joint tests task. `silver_orders.date_issue` is ready to
  drive it.
- The two API extractors are not in `run_pipeline.py`. Their date ranges depend
  on what `stg_holidays` and `stg_fx` need, so that is for the integration step.
- The simulation loads orders as whole rows, so an order bought before the
  cutoff but delivered after it already shows its delivery date. Noted in D20.
- Real data has almost no orders in Nov and Dec 2016, so a few runs in a row
  early on pull nearly nothing. That is the data, not a bug.

For Adam, still open from before: the `br_state_region_map` seed lands in the
`main` schema and `is_brazil_holiday` goes into `dim_date.sql`. For the
integration step (Dec 1 to 2): add your tables to `TABLES` in
`scripts/prove_idempotency.py` so the proof covers them too.

**Next:** open the PR from `track-a/core-orders` for Adam to review, then the
joint integration of the remaining keys into `fact_order_item`.

## 2026-11-28 (late night), update by Christ: pulled master into the Track A branch

Before opening the PR I fetched and found Adam had merged his PR #2 into
`master` (silver layer, `dim_product`, `dim_customer`, `dim_seller`, the em dash
cleanup). I merged `master` into `track-a/core-orders` instead of rebasing,
because the branch was already pushed and a rebase would have meant a force
push. Nine files conflicted, all resolved by hand, details in the merge commit
(`Merge master into track-a/core-orders`).

Two corrections to my entries above:
- Decision numbers: we had both written a D15 and a D16. Adam's keep D15 to
  D18. Mine are now D19 (date flags in `silver_orders`, sparse months on the
  chart) and D20 (the incremental feed). The two entries above that say D15 and
  D16 were updated, and so were the references in the code and docs. A few of
  my earlier commit messages on this branch still say D15 and D16 and mean
  D19 and D20, since pushed commits are not rewritten.
- The seed note in my second entry (landing in the `main` schema) is out of
  date: Adam already fixed it in D17. Nothing left to do there.

State of the merged branch: 17 pytest tests pass, and `python run_pipeline.py`
runs 15 dbt models and 57 tests with no failures, including Adam's three
dimensions and the silver models. The README now has one run command, and keeps
Adam's note on the gitignored `data/` folder and the manual Olist download.

For the integration step: D18 says the holiday and FX extractors will load into
`raw_operational.holidays` and `raw_operational.fx_rates`. When that exists,
`run_pipeline.py` should call those two loaders in its extract step, and
Adam's new tables should be added to `TABLES` in
`scripts/prove_idempotency.py`.

**Next:** open the PR from `track-a/core-orders` into `master`, then the joint
integration of the remaining keys into `fact_order_item`.

## 2026-11-29, update by Adam: rest of Track B, plus the integration step

Track A's PR merged into master. Pulled master, branched
`track-b/apis-and-history` off it, and finished everything left on Track B,
plus the integration step that was supposed to be joint (see the note in
`tasks.md`, nothing in `fact_order_item` was in flux on Christ's side at the
same time, so there was nothing to actually coordinate on this round).

What's new:
- `stg_holidays`/`stg_fx`, `silver_holidays` (one row per date, collapsing
  same-day regional holidays), `silver_fx_rates` (carry-forward fill, D8).
  Added a `load_into_duckdb()` step to both API extractors, finishing the D18
  placeholder. Also realized the FX extractor's real pull needs to actually
  cover the order date range: queried `raw_operational.orders` directly
  (2016-09-04 to 2018-11-12) and re-pulled Frankfurter for that span instead
  of the 2023 window used for the proposal's proof. See D22.
- `dim_date.is_brazil_holiday`, and `price_usd`/`freight_usd` in
  `fact_order_item` (BRL amount times the as-of USD rate).
- The History extension: `silver_seller_rolling_on_time_rate`,
  `int_seller_on_time_tier`, and `dbt/snapshots/dim_seller_history.sql`
  (check strategy on `on_time_tier`). Rewrote `dim_seller` to read from the
  snapshot with a real surrogate key and a point-in-time join from
  `fact_order_item`. Hit a real design problem here: dbt's check strategy
  timestamps a new version with wall-clock time, which is nowhere near the
  2016-2018 order dates, so without a fix almost every order would miss the
  join and fall back to the unknown seller. Fixed by backdating each
  seller's first version to 1900-01-01 (D21); later genuine tier changes
  keep their real timestamp.
- Wired `fact_order_item`'s remaining FKs: `product_id`, `customer_unique_id`
  (joined through `stg_olist__customers` for the `customer_id` ->
  `customer_unique_id` mapping), `seller_key` with the point-in-time join.
  Row count held at 112,650 before and after every join, checked directly.
- `run_pipeline.py`: added `ensure_holidays_and_fx` (pulls both APIs once,
  skips if already loaded, since their range is fixed per D18/D22), and
  changed the dbt sequence to `seed -> run (non-strict) -> snapshot -> run ->
  test`, since `dim_seller`/`fact_order_item` ref the snapshot's output,
  which does not exist until the first `dbt snapshot` call. Tested this
  bootstrap path for real: dropped `dim_seller_history`/`dim_seller`/
  `fact_order_item` and re-ran from that state, confirmed it self-heals
  (first run fails only those two models as expected, second run after the
  snapshot builds them cleanly) and lands on the same row counts either way.
- 2nd and 3rd Dash charts: late rate by product category (radio toggle:
  sort by rate or by volume) and late rate by region x holiday purchase
  date (radio toggle: seller region or customer region), both as real dbt
  callbacks, not static figures. Checked in the browser, including clicking
  both toggles.
- Extended `scripts/prove_idempotency.py`'s `TABLES` to cover every new
  silver/gold table and re-ran it: every table identical across two runs.
- `dbt build` now passes 110 (1 seed, 1 snapshot, 6 gold tables, 15
  staging/silver views, 87 tests). All 17 pytest tests still pass.

Left open, logged in `tasks.md`: real quarantine logic (still reports 0),
`docs/architecture.png`/`docs/schema.png`, the instructor as a collaborator,
the `KAGGLE_API_TOKEN` repo secret plus a manual Actions run, and tagging
`v1.0`. The README now points at `docs/screenshots/dashboard.png`, which
still needs to actually be captured and added, a real screenshot of
`python dashboard/app.py` running, not a generated one.

**Next:** open a PR for `track-b/apis-and-history` into `master`, same review
flow as the last two. Once that is in, the two of us are down to tests/polish
and report/slides, nothing structural left to build.

## 2026-12-03, update by Adam: real quarantine logic, both diagrams

Both merged. Added `KAGGLE_API_TOKEN` as a repo secret and triggered the
Daily pipeline workflow by hand, confirming a clean cold start on GitHub
(status=success, cutoff 2016-10-03, 28/28/0). Then picked up the two
remaining build items: quarantine, and the two diagrams.

**Quarantine (D23).** `quality.quarantine_orders` catches the three
`date_issue` values from `silver_orders` that are a genuine conflict, not
just a gap (`delivered_before_purchase`, `estimated_before_purchase`,
`delivery_date_on_undelivered_status`; 6 real rows today, the other two 0,
matching D19's profiling). `quality.quarantine_order_items` catches a
negative price or freight_value (0 rows today). `fact_order_item` now
excludes both, dropping from 112,650 to 112,643 rows, with a test
(`assert_fact_order_item_excludes_quarantined_rows`) confirming none leak
through. The 8 `delivered_status_without_date` orders stay in the fact
(harmless, `is_delivered` already evaluates false for them) but get a real
warn-severity test instead, which correctly fires on all 8 without failing
the build. `run_pipeline.py` now reports the real count in
`pipeline.run_log.rows_quarantined` instead of a hardcoded 0; see D23 for
why that number is deliberately separate from the raw-extraction
`reconcile()` check rather than folded into the same arithmetic.

Hit one real bug along the way: `count_quarantined()`'s first version
opened a read-only DuckDB connection right after dbt's own connection was
still open in-process, which DuckDB refuses (different config, same file).
Fixed by dropping `read_only=True`, same as every other write path in this
file.

Also hit and fixed a second, unrelated bug while re-running the idempotency
proof with the quarantine tables added: `silver_holidays`' `array_agg(distinct
holiday_name)` had no `order by`, so the same logical set of names could
serialize differently between two runs over identical input and hash
differently, failing the proof on content even though row counts matched.
Added `order by holiday_name` inside the aggregate. Re-ran the full proof
after: every table, Track A's and Track B's and the two new quarantine
tables, identical across two runs. `dbt build`: 121 pass, 1 warn, 0 errors.

**Diagrams.** This machine has no graphviz, matplotlib or kaleido, so wrote
`scripts/generate_diagrams.py` using only Pillow (added to requirements.txt,
diagrams-only, same pattern as `python-docx`) to render both
`docs/architecture.png` (sources -> raw_operational -> raw -> staging ->
silver -> quality / gold -> dashboard, with the GitHub Actions/pipeline
schema box called out separately) and `docs/schema.png` (the star schema:
fact_order_item in the middle, the four dimensions around it, the SCD2
point-in-time join and the quarantine exclusion both called out as notes).
Checked both images directly before finishing; the first draft had the
schema diagram's subtitle text overlapping the top row of dimension boxes,
fixed by moving the two rows down and shortening the subtitle to two lines.

Left open: the dashboard screenshot (still needs a real one from Adam),
instructor as a collaborator, tag `v1.0`, a few pytest tests for the
dimension/API code, and the report/slides/rehearsal.

**Next:** report and slides. Nothing structural left to build on either
track.

## 2026-12-06, update by Adam: Kaggle license verified

Checked the actual Olist dataset page: CC BY-NC-SA 4.0
(attribution-noncommercial-sharealike). A student project is non-commercial
use, so this is fine; nothing to change about how the data is used. Replaced
`CLAUDE.md`'s source table placeholder ("Kaggle dataset license") with the
real name.

Still open: instructor as a collaborator (blocked on getting his GitHub
username), the `v1.0` tag (holding until the report/slides are also done,
per our own earlier call not to tag a non-final state), and the
report/slides/rehearsal themselves.

## 2026-12-07, update by Christ: caught up with Adam's work, checked the report

Fast-forwarded `track-a/core-orders` onto `origin/docs/draft-final-report`, which
already contains all of master (PRs #3 to #7) plus Adam's license check and the
draft report. No conflicts. Ran `pytest` (17 pass) and `python run_pipeline.py`
(96 dbt tests pass, 1 expected warn, 7 order items quarantined, run_log success).

Checked sections 5 and 7 of the report, which Adam drafted for my track, against
the code and the warehouse: extraction, cutoff, overlap, watermark, workflow and
idempotency claims all match. The Results numbers (110,189 delivered items, 6.59
percent late, 2018-03 at 18.0 percent, the category and region figures) also
match the warehouse exactly.

Two corrections made in `scripts/build_report_docx.py` (report regenerated) and
`docs/tasks.md`:
- "122 automated checks, 121 pass" was the whole `dbt build` node count (seed,
  snapshot, models and tests). There are 97 dbt tests: 96 pass, 1 warn.
  `decisions.md` and earlier worklog entries keep the old wording as history.
- The holiday finding cited Central-West (47 holiday items) and Northeast (42) as
  if they were reliable. Now only Southeast and South are read as real, the other
  two are called too small, and the text says no significance test was run.

Still open: review the voice of sections 5 and 7, the AI disclosure (placeholder,
to be written by both of us), the joint sections, the slides, rehearsal, the
instructor as collaborator, merging the report branch and tagging `v1.0`.

**Next:** slides, then the PR for the report branch.

## 2026-12-07 (later), update by Christ: report finished except slides

Report work, all in `scripts/build_report_docx.py` (report regenerated):
- Sections 5 and 7: wording smoothed, the draft notes removed, facts rechecked.
- Review of the joint sections against the warehouse found and fixed: the FX
  rates table spans 2016-09-01 to 2023-04-28 (2,431 days, 647 quoted, 1,784
  carried forward) because the proposal's 2023 test pull is still loaded, so the
  report no longer says it covers only the order history; `dim_date` is 800
  dates plus the unknown member, not 801 dates; the "D6/3.6" reference now
  points at CLAUDE.md 3.6; an unsupported claim about review scores was
  dropped from section 1.
- Found that every seller has exactly one `dim_seller` version in the current
  warehouse, since it was caught up in one run, so no tier change has been
  recorded. Section 8 no longer claims the history answers the "already Poor at
  the time" question, and section 9 says so plainly. Also added that no chart
  ranks individual sellers.
- AI disclosure written from what both of us described (plan together, two
  tracks, directing and refining the assistant), with two examples taken from the
  decision log: D20 (incremental feed, Christ) and D21 (seller history, Adam).
  Adam should read it and change anything that does not match his experience.

Note: D22 in `decisions.md` says 647 "calendar days" in `silver_fx_rates`. It is
647 quoted rates, expanded to 2,431 days. Left as written since it is a dated
record.

Open: slides and rehearsal (planned for the end, together), and the `v1.0` tag
(held until the slides are done).

## 2026-12-07 (night), update by Christ: LaTeX report and appendix

Rebuilt the report in LaTeX because the assignment asks for a PDF of 8 to 12 pages
in a fixed section order (ours had Data model and Results in the wrong places).

What is in the repo now:
- `docs/report/` holds `report.tex`, `appendix.tex`, a shared `preamble.tex`, ten
  section files and `generated/`. `python scripts/build_report.py` regenerates the
  numbers, compiles both documents, fails over 12 pages and copies the PDFs to
  `docs/report.pdf` (11 pages) and `docs/report_appendix.pdf` (6 pages).
- `scripts/report_data.py` queries the warehouse, the dbt manifest, `decisions.md`,
  the idempotency proof and git, and writes every figure, table and chart series
  the report uses, with assertions: the row flow must reconcile (112,650 - 7 =
  112,643) and the ten-step join chain must reproduce the fact table exactly.
- Diagrams are TikZ (architecture, incremental run, run flow, star schema, row
  flow, dbt lineage drawn from the manifest); charts are pgfplots.
- New analyses added to Results, all from the warehouse: order-level holiday test
  (6.22% vs 6.79%, p=0.241), Mantel-Haenszel over 15 monthly strata (odds ratio
  0.75, p<0.001, so holiday purchases are if anything less likely to be late),
  categories by volume as well as by rate, seller concentration (top 5% of sellers
  hold 59% of late items on 49% of volume), customer-region and same-region
  versus cross-region lateness.
- Re-ran `scripts/prove_idempotency.py`: IDEMPOTENT, all 19 tables identical;
  `docs/proof/idempotency_run.txt` updated.

Things found while building, worth knowing:
- Every seller has exactly one `dim_seller` version, so the SCD2 history has not
  recorded a tier change yet; the tier also sees later orders (hindsight) and 88%
  of Poor sellers have under 10 delivered orders. The report says so in sections 6
  and 9 instead of claiming more.
- Table fragments `\input` into a tabular must leave the last row open (the caller
  adds `\`), otherwise LaTeX draws a phantom shaded row. `write()` in
  `report_data.py` does this.
- `requirements.txt` is unpinned, the assignment wants versions. Not changed here.
- `decisions.md` D1 to D6, D8 and D9 still carry only the month as date.
- The GitHub Actions cold-start figures in the report (cutoff 2016-10-03, 28/28/0)
  come from Adam's worklog and cannot be re-run locally.

Open: slides and rehearsal (planned together), pinning `requirements.txt`, deciding
what to do with the old Word report, the `v1.0` tag.

## 2026-12-08, update by Christ: review pass on the report and a dashboard bug

Tagged `v1.0` on the pinned-requirements and report commits, then reviewed the
rendered PDF page by page.

- **Dashboard bug fixed.** `category_figure` in `dashboard/app.py` sorted descending and
  then took `.tail(15)` for "Highest late rate", so it showed the 15 LOWEST rates
  (max about 5%, with 0% categories on top). The volume mode was right. Fixed to
  sort ascending and take the tail in both modes; added `tests/test_dashboard.py`
  (2 tests, 19 pytest in all); retook `docs/screenshots/dashboard_2.png` from the
  real chart code. The report's tables and vector charts always came from the
  warehouse and were right; only the dashboard and its screenshot were wrong.
- **Report layout.** Split the regions table in two so each fits its page (it left a
  quarter page blank), top-aligned the seller and tier tables side by side, kept the
  section 10 heading with its table, added the dashboard fix to the AI disclosure
  and the unit-test paragraph. Still 11 pages, appendix 6.
- The `v1.0` tag was first set before these fixes, then moved to the fixed commit
  (`34f0da7`) on 2026-12-08. Adam needs `git pull --tags --force` to update his copy.

## 2026-12-08 (later), update by Adam: full verification pass, ready to present

Pulled everything (`git pull --tags --force`): the pinned requirements, the
LaTeX report and appendix, the dashboard fix, the `v1.0` tag move. Installed
`requirements.txt` fresh into the existing venv and re-ran everything from
scratch rather than trusting the worklog:

- `pytest -q`: 19 passed.
- `dbt build`: 97 tests, 96 pass, 1 real warn (`warn_delivered_status_without_
  date`, 8 rows, expected), 0 errors. 122 total nodes (1 seed, 1 snapshot, 8
  gold tables, 15 staging/silver views, 97 tests).
- `python run_pipeline.py --no-advance`: status success, 7 order items
  quarantined, run_log written. The one-command demo path works end to end
  on the pinned dependency versions, not just on whatever was installed
  before.
- Dashboard: started it, confirmed the category chart fix for real (Highest
  late rate now correctly leads with furniture_mattress_and_upholstery at
  13.5 percent, matching the report's Table 11, not the old bug's near-0
  percent categories), and both callbacks (category sort, region toggle)
  still work.
- `docs/report.pdf`: 11 pages (limit 12), `docs/report_appendix.pdf`: 6
  pages. Read both end to end. The AI disclosure section is specific and
  honest about how the assistant was used, including the three real things
  it caught on the last day (the wrong test count, the overstated holiday
  finding, the dashboard bug), which is exactly what that section should do.

Ticked off the `v1.0` tag line in `tasks.md`, which was still unchecked even
though the tag itself was already real and correct.

Only two things are not done, and both are necessarily live, not code:
slides, and the rehearsal. Everything else in `tasks.md` is checked and
re-verified against a pinned-requirements install, not just assumed from an
earlier pass.

**Next:** slides, then rehearse. The repo itself is ready to demo live right
now: `python run_pipeline.py` for the full extract-transform-test cycle,
`python dashboard/app.py` for the result.

## 2026-12-08 (later), update by Adam: real seller history, report updated

Rebuilt the warehouse day by day instead of `--full` (see D24): 734 of
3,095 sellers now carry genuine `dim_seller` history (4,437 rows, up from
3,096), up to 10 versions for one seller. Confirmed nothing else changed
(everything but `dim_seller`/`dim_seller_history` matches the old `--full`
build row for row) and re-ran the full idempotency proof and dbt/pytest
suite against this build: still clean.

This machine had no LaTeX distribution, so installed MiKTeX via winget to
rebuild the report at all. One real snag: `latexmk` sometimes reported
"all targets up to date" and skipped recompiling even after
`scripts/report_data.py` changed the generated numbers, for reasons not
fully tracked down (possibly its dependency cache not picking up
file-content changes within the same second). Forcing it with `latexmk -g`
reliably recompiles; worth remembering if this happens again.

Updated section 6 ("what this data shows") and the Limitations table's
seller-history row in `docs/report/sections/`, since they stated the old
one-version-per-seller limitation as fact; that is prose, not a generated
number, so regenerating alone would not have fixed it. Also updated the
tier table's caption in Results to say it now reads the tier as of each
order, not just the final one. Regenerated both PDFs (still 11 and 6
pages) and `docs/proof/idempotency_run.txt`. The original `--full`-built
warehouse is kept locally as `data/warehouse.duckdb.submitted-backup`,
not committed, in case of a revert.

Next: dashboard visual/interactive pass, then move `v1.0` once, as the
very last step, after the dashboard work and slides are both in.

## 2026-12-08 (later still), update by Adam: dashboard visual and interactive pass

See D25. Added `dashboard/assets/style.css` (Dash auto-loads anything in
`assets/`): a gradient header, card containers with shadows, a Google Font
(Inter), and a KPI row (delivered items, overall late rate, sellers
tracked, sellers with real tier history). Also added a fourth panel,
"Seller reliability over time": a dropdown of every seller with recorded
history (734, sorted by version count) and a chart of their rolling
on-time rate and tier, version by version, x-axis = delivered orders so
far rather than a date, since `dbt_valid_from` is wall-clock time, not a
simulated business date (same reasoning as D21).

Checked it in the browser: the page had a real rendering gap at first
(screenshots at any nonzero scroll position came back blank, confirmed
via computed styles that the DOM/CSS were actually fine, so it was the
preview tool's screenshot-after-scroll path, not the app); worked around
it by resizing the viewport tall enough to fit the whole page in one
shot instead of scrolling. Clicked through both existing toggles (category
sort, region) and the new seller dropdown; all three callbacks update
correctly. Added 2 pytest tests for the new chart functions (21 total).

Also found two stray `python dashboard/app.py` processes still holding
port 8050 from earlier in the session (one via the venv, one via the
system Python), which blocked starting a fresh preview; killed both to
free the port. One was most likely a leftover from testing earlier in
this session, not a background task either of us is still using.

Could not retake `docs/screenshots/dashboard_*.png` against the new look:
the in-app preview browser can view pages but not export files, and
Claude in Chrome was not connected in this session to use as a fallback.
Those screenshots, and the ones embedded in the report, still show the
old plain-white design. Needs a manual recapture (run
`python dashboard/app.py`, screenshot each panel, save over the existing
files) before they are back in sync with the live app.

Still open: slides, rehearsal, the dashboard screenshots above, and then
moving `v1.0` once, last, after all of that.

## 2026-12-08 (later still), update by Adam: README/diagram fixes and the slides

Retook `docs/screenshots/dashboard_*.png` myself against the new dashboard
design (the previous entry's blocker), adding a fourth screenshot for the
new History panel. Report's Figure 5 and the appendix updated to show all
four panels, not three.

Noticed `README.md`'s repository layout still described `src/transform/`
and `src/quality/` as if they held real code; they are empty on purpose
(`.gitkeep` only), since the whole Transform and Test phases ended up
inside the dbt project instead (`dbt/models/staging` + `silver`, and
`dbt/models/quality` plus dbt's own test severities). Fixed the layout
block and added a short paragraph explaining why, so a reader doesn't
mistake the empty folders for missing work.

Also noticed `docs/architecture.png` and `docs/schema.png` were a
separate, hand-drawn matplotlib diagram (`scripts/generate_diagrams.py`)
that had quietly drifted from the report's own TikZ figures: missing the
`quality` schema, and showing the old 3,096-row `dim_seller` instead of
4,437. Replaced it with `scripts/extract_report_figures.py`, which crops
the two figures straight out of the compiled `docs/report.pdf`, and wired
it into `scripts/build_report.py` so the two can't disagree again. While
in there, found and fixed the real bug behind an earlier false "latexmk
says nothing changed" diagnosis: the page-count regex matched `\S+`
against the compiled PDF's absolute path, which breaks on this machine's
project folder (two spaces in it: "Fall 2026", "Data Engineering"). See
the commit for the rest; no separate decisions.md entry since this is a
bug fix, not a design choice.

Built `docs/slides.pptx`, the 15-minute presentation deck (see D26): 14
slides covering the question, sources, architecture, data model,
extraction, transformation/quality, the History extension (its own real
seller-version chart), running/idempotency, both results slides, a pause
slide for the live dashboard demo, limitations, and a closing
contributions/AI-disclosure slide, each with a speaker note timed to
roughly 15 minutes total. Toolchain needed installing from scratch on
this machine: Node.js (`winget`) for `pptxgenjs`, MiKTeX (`winget`) to
later rebuild the report/appendix, PowerPoint's own COM automation
(`SaveAs(..., 32)`) to render QA images once LibreOffice proved too slow
to install. Ran the skill's required visual QA pass (every slide
rendered to a PNG, inspected by eye): found and fixed two real layout
bugs before committing. Slide 5 (data model diagram): the arrows from
each dimension box to the fact table were drawn through the boxes' own
label text instead of stopping at the nearest edge, both at the start
(dimension box) and the end (fact box); fixed by ending each line at the
box edge closest to it instead of past the box center. The closing slide
(contributions): its title used the shared dark-layout title placeholder,
whose default vertical position is built for the title slide, not a
slide this dense with content starting much higher up; it rendered on
top of the "Christ Trad"/"Adam Dandan" headers below it. Fixed by giving
that one slide its own plain text box for the title instead of the
placeholder. Re-rendered and re-checked both fixed slides before
committing; the rest were already clean.

Regenerated the report right after the slides commit so its commit-count
figures (computed live from `git log`, never hardcoded) include today's
work: 76 commits total. One harmless side effect, a tie-break reorder of
two sellers with identical late-item counts in the top-10 table.

Got the actual GitHub Actions error (a screenshot of the failed run):
`tests/test_dashboard.py` fails to collect with
`duckdb.IOException: database does not exist`. Root cause: the workflow
ran its "Unit tests" step before "Restore the warehouse from the last
run" and "Run the pipeline", so `data/warehouse.duckdb` did not exist
yet at that point in the job. This was already backwards relative to the
README's own documented order (`run_pipeline.py` before `pytest`); it had
not surfaced before because no earlier test file imported
`dashboard.app`, and that import now matters because `app.layout =
build_layout` at `dashboard/app.py:566` makes Dash call `build_layout()`
immediately to validate it (it's not deferred just because a callable
was assigned), and `build_layout()` queries the warehouse right away for
the KPI row and all four panels. Fixed by moving the "Unit tests" step
in `.github/workflows/pipeline.yml` to after the warehouse is restored
and the pipeline has run, matching the README's order. Confirmed
locally: `pytest -q` passes (21/21) with a warehouse present. Not
re-pushed to trigger a real GitHub run yet.

Still open: pushing this fix and confirming a real green run on GitHub;
rehearsal; then moving `v1.0` once, last, after everything above is on
`master`.

## 2026-12-08, update by Christ: the slides

Built the presentation as Beamer slides, 16:9, reusing the report's colours, TikZ style and
generated numbers, so slides and report cannot drift apart.

- `docs/slides.pdf`: 14 main slides (answer first, then sources, architecture, the live run,
  star schema, one data problem, quality, the live dashboard, the answer, holidays, extensions,
  limits) plus 15 backup slides for the questions (index, demo fallback, dbt layers, tests, SCD2,
  cold start, FX, run log, quarantine, categories, regions, decisions, who did what, reproduce,
  idempotency table). Build: `python scripts/build_slides.py` (fails if the main talk is not 14
  slides).
- `docs/slides/script.md`: word-for-word script for both speakers with a clock and a demo cheat
  sheet (about 13 minutes of spoken text; the live run fills the rest). `docs/slides/qa.md`: 24
  likely questions with short answers and the page to show, plus cross-training reading.
- Measured the live demo command: `python run_pipeline.py --no-advance` takes about 50 seconds
  warm and 80 cold, and prints about 370 lines of dbt output, so the slide and script use
  `| grep INFO` to show only the 13 log lines (full output stays in `logs/`).
- Added the customer-region chart series to `scripts/report_data.py` (4-decimal coordinates, so
  the chart shows 12.5 like the table, not a double-rounded 12.6).
- Open: Adam reads and corrects his half of `script.md` and `qa.md`; rehearse aloud with a timer;
  move or leave the `v1.0` tag (slides are listed in the tagged submission).

## 2026-12-08 (later still), update by Adam: merged Christ's work, adopted his slides

Pulled Christ's two commits off `master` (he pushed directly): a customer-region
chart series added to `scripts/report_data.py`, and the Beamer slide deck
(`docs/slides/`, built by `scripts/build_slides.py`). Merged into this branch;
the only real conflicts were `docs/tasks.md` and `docs/worklog.md` (both
append-only, resolved by keeping both sides' entries), plus the generated
`numbers.tex` and the two report PDFs, which don't need manual merging since
they're fully regenerated.

Compared the two slide decks (mine from earlier today, D26, vs. Christ's) and
adopted his, see D27: it reuses the report's own TikZ style and generated
numbers so it cannot drift from the report, and it comes with a full
word-for-word speaker script (`docs/slides/script.md`) and a 15-slide backup
bank for likely questions (`docs/slides/qa.md`), on top of the same 14 main
slides mine had. Removed `docs/slides.pptx`.

His deck predated today's real-SCD2-history rebuild (D24) and dashboard
overhaul (D25), so it had gone stale in exactly the two places mine had before
I fixed it: the History slide and backup slide B4 still said "every seller has
one version," and the dashboard slide still showed three panels with the old
screenshots. Fixed both, in `slides.tex`, `script.md` and `qa.md`. Also found
the History slide's tier late-rate figures (4.9/13.6/39.4%) were typed in by
hand, not generated, and had drifted from the real numbers (6.1/7.7/14.5%,
confirmed against `docs/report/generated/tiers.tex`); added
`TierGoodRate`/`TierAverageRate`/`TierPoorRate` macros to
`scripts/report_data.py` instead of just retyping new literals, so this can't
silently go stale again.

Toolchain gap: `beamer.cls` and `translator.sty` were not installed (MiKTeX
only had what the report's own article-class build needed); installed both
with `miktex packages install`, then rebuilt. Also applied the same
path-with-spaces `pages_in()` regex fix from `build_report.py` to
`build_slides.py`, same bug, not yet hit only because nobody had compiled the
slides on this machine before.

Visual QA on every slide touched: caught one real layout bug, the dashboard
slide's fourth card title ("4 | Seller history, bonus") overflowed past its
card and off the slide edge at the narrower four-column width; shortened to
"4 | History (bonus)", rebuilt, re-checked clean.

Rebuilt the report too (`scripts/report_data.py` changed, and the merge
brought in content both sides needed to agree on): still 11 pages, appendix
7. `pytest -q`: 21 passed.

Still open: pushing all of this; rehearsal with the corrected script; the
GitHub Actions green-run confirmation; then moving `v1.0` once, last, after
everything is on `master`.

## 2026-12-16, update by Adam: fixed a flaky daily-pipeline test, post-submission

The daily GitHub Actions run failed twice this week (2026-12-11, 2026-12-16),
both times on the same test:
`test_a_failed_run_writes_a_failed_row_and_returns_a_non_zero_code`. Installed
and authenticated the GitHub CLI (`winget install GitHub.cli`, `gh auth login
--web`) to actually read the failing job's log instead of guessing, which paid
off: the failure had nothing to do with the pipeline or the cutoff logic the
test is named for. That test builds a fresh temp warehouse per run and calls
`run_pipeline.main()`, which pulls holidays/FX from the real Nager.Date/
Frankfurter APIs on any cold warehouse before it ever reaches the
cutoff-validation check being tested. Both failures were a Frankfurter
`ReadTimeout` (10s timeout, no retry) that failed the run for an unrelated
reason, breaking the test's `'before the saved cutoff' in message` assertion.

The real production run was never actually affected: its cached warehouse
already has `fx_rates` loaded from its first ever run, so
`ensure_holidays_and_fx` skips the network call there. This was purely a test
isolating itself as the CI "Unit tests" step, not a real pipeline failure.

Fixed by seeding empty `raw_operational.holidays`/`fx_rates` tables in the
test's warehouse before calling `run_pipeline.main()`, so it skips both API
pulls, same as any run after the very first one would. `pytest -q`: 21 passed,
and noticeably faster with the network call gone.

Note: this is after the 2026-12-08 09:00 deadline and the 12-08 to 12-11
presentation window, so this commit is pure maintenance, not graded work.

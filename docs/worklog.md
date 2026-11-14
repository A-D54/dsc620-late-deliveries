# Worklog

> End-of-session handoff notes. Append, never rewrite. Read this first each session.

## 2026-11-11

**Where we are:** Repo scaffolded — folder layout from `CLAUDE.md`, existing design
docs moved into place (`CLAUDE.md`, `docs/DESIGN.md`, `docs/decisions.md`,
`docs/proposal_draft.md`), stub files written (`run_pipeline.py`, `dashboard/app.py`,
`README.md`). Warehouse engine decided: DuckDB only, one file, three schemas
(`raw_operational`, `staging`, `marts`) — see `docs/decisions.md` D7. Full dbt
project structure added (`dbt_project.yml`, `profiles.yml` in-repo, `seeds/`,
`snapshots/`, `macros/`, dbt's own `tests/`) — see D10. Added a `region` attribute
to `dim_customer`/`dim_seller` via a hand-authored state→region seed, since the
question asks about regions and state/city alone didn't answer that — see D11.
Also restructured `dbt/models/` from a flat `staging`/`marts` into four layers —
`staging` (1:1 rename+dedup), `silver` (conform: standardize/null/flag/join
descriptive attrs), `gold/dimensions`, `gold/facts` — based on a real-world dbt
pattern the partner uses at work. See `docs/decisions.md` D12. No real
extraction/transform/load code written yet; not yet committed to git.

**What's next:** Milestone 0 — prove all three sources by pulling ≥50 real records
from each with code (Olist via DuckDB SQL, Nager.Date, Frankfurter), for the proposal
due 2026-11-14 23:59. Then finalize and submit the one-page proposal.

**Open questions:**
- Confirm the topic-claim email (T8) was actually sent to the instructor.
- `is_late` handling for undelivered orders (NULL vs excluded from the denominator) —
  still open, see `docs/DESIGN.md` §12 and `docs/decisions.md` D9.
- Olist dataset license line — verify before submission.

## 2026-11-11 (later) — Milestone 0 complete

**Where we are:** All three sources proven with real code, real output —
`src/extract/{manifest,holidays_api,fx_api,olist_db}.py`. Results:
- Nager.Date: 141 Brazil holiday records, 2015-2024.
- Frankfurter: 84 daily BRL->USD rates, 2023-01-01 to 2023-05-01.
- Olist: all 9 tables loaded into DuckDB (`raw_operational` schema) — 99,441
  orders, 112,650 order items, 32,951 products, 3,095 sellers, 99,441 customers.

Proof printouts saved to `docs/proposal_proof/*.txt` and referenced from
`docs/proposal_draft.md`. Raw responses saved untouched under `data/raw/` with a
manifest entry per pull (`data/raw/manifest.json`); confirmed `.gitignore` keeps
all of `data/` (171MB incl. CSVs and the DuckDB file) out of git.

Kaggle auth turned out to be a single `KAGGLE_API_TOKEN` (not the legacy
username+key) — see `docs/decisions.md` D13. For this run the dataset zip was
downloaded manually (token wasn't ready yet); the loader itself (CSV -> DuckDB) is
fully code-driven, and future runs will use the token via the Kaggle API.

**What's next:**
- Finish the proposal: team names/IDs, confirm the topic-claim email was sent,
  verify the Olist license line, export to a one-page PDF. Due 2026-11-14 23:59.
- Then Milestone 2 (CLAUDE.md §7): one source end-to-end — `stg_orders`/
  `stg_order_items` -> `silver_orders` -> minimal `fact_order_item` + `dim_date` ->
  one Dash chart.

**Open questions:** same as above, plus: should `KAGGLE_API_TOKEN` be exercised
for real (vs. relying on the manual zip) before final submission, to avoid a
"how did you actually get this data" question in Q&A? (Leaning yes — cheap to do
once the partner also needs the data, and it's the literal grading criterion
"code-driven" for extraction.)

**Fixed:** the Olist proof query was `LIMIT 50` with no `ORDER BY` - confirmed by
checking the date range of the result (2017-01-23 to 2018-08-09, scattered across
almost the full 2016-09-04..2018-10-17 table range) that this returned an
arbitrary 50, not the oldest. Changed to `ORDER BY order_purchase_timestamp LIMIT
50` - now genuinely the 50 oldest orders. Matters beyond the proof: the real
incremental watermark extraction (D6) depends on pulling rows in date order, not
file order, so this is the habit to keep from here on.

## 2026-11-11 (later still) — Proposal built as a Word doc

**Where we are:** `docs/proposal.docx` built via `scripts/build_proposal_docx.py`
(python-docx) — cover page (LAU logo, title, course, instructor, group members)
+ one-page body + Appendix A with real proof tables for all three sources (Olist
50 oldest orders, 141 holidays, 84 FX rates). Verified visually by converting to
PDF via Word COM automation (PowerShell) and rendering pages with PyMuPDF, since
this machine has no Node/pandoc/LibreOffice (the docx skill's default toolchain)
- Word itself + python-docx covers it instead. `docs/proposal.pdf` is a byproduct
of that same conversion, kept alongside in case a PDF is wanted.

**What's next / reminders for the user:**
- Still unconfirmed: topic-claim email to the instructor actually sent, and the
  Olist/Kaggle license line verified. Both are checklist items in
  `docs/proposal_draft.md`, not yet checked off.
- To change the proposal's content, edit `scripts/build_proposal_docx.py` and
  re-run it - don't hand-edit the generated `docs/proposal.docx`, a re-run would
  overwrite it.
- Due 2026-11-14 23:59.

## 2026-11-11 (corrected) — Two mistakes fixed on the proposal

The first proposal.docx draft was wrong in two ways, caught by the user:
1. **8 pages, not one.** The rubric says "one page." Rebuilt tight: cover page
   (separate, standard practice) + exactly one content page (team, topic,
   question/users, sources table, proof line, approach) - confirmed by
   rendering to PDF and counting pages (now 2 total: cover + 1).
2. **The Appendix A data tables proved nothing.** They were built by re-querying
   already-extracted data and reformatting it into clean Word tables -
   indistinguishable from hand-curating the same data into Excel and
   screenshotting it. Real proof needs to show the actual command plus live
   terminal output. Fixed: `scripts/build_proposal_docx.py` now expects real
   screenshots in `docs/proposal_proof/screenshots/{olist,holidays,fx}.png`
   (the user runs the extractors themselves, in their own terminal, and
   screenshots the command + output) and embeds those images directly - no
   more reformatted tables. Appendix is skipped gracefully until those files
   exist.

**Lesson for future deliverables (report, slides):** "proof of execution"
always means a screenshot/printout of the actual run, never a re-rendering of
the resulting data after the fact, however accurate. Re-apply this when
building the final report's reliability section (re-run proof, row-count
reconciliation).

**What's next:** waiting on the user to run the three extractors in their own
PowerShell session (venv activation hit the default script-execution policy -
worked around by calling `.venv\Scripts\python.exe` directly instead of
activating) and save screenshots to `docs/proposal_proof/screenshots/`, then
re-run `scripts/build_proposal_docx.py` to add Appendix A for real.

**Done:** user ran all three extractors and screenshotted them for real
(PowerShell prompt + command + live output visible in each). `docs/proposal.docx`
rebuilt with Appendix A now showing the actual screenshots - 4 pages total
(cover + 1 content page + 2 pages of screenshots). Proposal content itself is
confirmed one page. Still outstanding before submission: topic-claim email to
the instructor, and the Olist/Kaggle license line - both still unconfirmed.

## 2026-11-11 (restructured per user feedback)

User asked for a second pass on `docs/proposal.docx`:
- Reordered to match the project description's own structure: Team/Topic first,
  then explicitly labeled **Question:** / **Who would ask it:** / **Answer
  form:** (previously these were blended into one paragraph).
- Sources table was unclear and factually wrong about keys - "Kaggle CSV ->
  DuckDB operational store, SQL extraction by order date" told the reader
  nothing, and every row said "No" for key needed. Fixed: Olist genuinely does
  need a key (a free Kaggle account + personal API token to use the Kaggle
  API) - only Nager.Date and Frankfurter are truly keyless (confirmed earlier
  via direct `curl` tests, no auth headers). Rewrote "how we access it" as a
  full plain-English sentence per source.
- "Approach" was engineering shorthand (arrows, slash-separated jargon) - not
  readable to an instructor. Rewritten as two real paragraphs in plain English.
- Hit the same near-full-page blank-page bug as the first cover-page version:
  `doc.add_page_break()` on a fresh paragraph can itself overflow to a new page
  when the preceding content ends very close to the page bottom. Fixed the
  same way: attach the break to the last real paragraph's own run
  (`paragraph.add_run().add_break(WD_BREAK.PAGE)`) instead of a separate
  `add_page_break()` call. Worth remembering if this happens again anywhere
  else in the generated docs for this project.
- Final layout: cover (1) + one content page (2) + 2 pages of screenshots
  (3-4). Tuned font to 10pt and margins to 0.9in sides / 0.6in top-bottom to
  fit everything on the single content page without crowding.

## 2026-11-14 — Source links and Kaggle key wording fixed

Two more corrections from the user, both legitimate:
- The Source column's URLs were raw templated API endpoints
  (`date.nager.at/api/v3/PublicHolidays`, `api.frankfurter.dev/v1`) - these
  404 or dump bare JSON when a human actually clicks them, since they need
  real path parameters to resolve. Fixed to the human-readable landing pages
  the course PDF itself gives: `date.nager.at/Api` and `frankfurter.dev`.
  Lesson: a "source URL" in a document meant for a human reader must be a
  URL that human can actually open, not the technical endpoint the code
  calls - those are different things and both have their place (endpoint in
  the "how we access it" description, landing page as the clickable link).
- The Kaggle "key needed" claim ("a free Kaggle account AND a personal API
  token") overstated what's actually required - the user proved by manually
  clicking Download in the browser (logged into a free account) that no
  token is needed just to access the data. A token is only needed if *code*
  does the download instead of a human clicking - which matters for the
  Extraction rubric criterion but is a different claim. Fixed to be accurate
  about which part needs what.
- Hit the one-page overflow again after lengthening some cells; fixed for
  good this time by reducing margins to 0.45in top/bottom and table font to
  8pt, rather than continuing to trim wording cell-by-cell. Final: 4 pages
  (cover + 1 content page + 2 screenshot pages).

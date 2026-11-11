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

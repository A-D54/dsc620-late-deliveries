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

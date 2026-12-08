# Presentation script (15 minutes + 5 minutes of questions)

Slides: `docs/slides.pdf` (14 main slides, then backup slides in pages 15 to 29). Rebuild with
`python scripts/build_slides.py`. Every number below comes from the report data
(`docs/report/generated/numbers.tex`), so say them as written.

**Who speaks.** Christ: slides 1 to 6, the first half of 13 and the end of 14. Adam: slides 7 to 12,
the second half of 13 and the start of 14. The footer of each slide shows a chip with the speaker.
The one who is not speaking stays still and watches the clock.

**Clock.** About 130 words a minute. Target 14:15, hard stop 15:00.

| Slide | Speaker | Time | Clock at the end |
|---|---|---|---|
| 1 Title | Christ | 0:30 | 0:30 |
| 2 The answer | Christ | 1:00 | 1:30 |
| 3 Sources | Christ | 0:45 | 2:15 |
| 4 Architecture | Christ | 1:15 | 3:30 |
| 5 Incremental feed | Christ | 0:45 | 4:15 |
| 6 LIVE run | Christ | 2:15 | 6:30 |
| 7 Star schema | Adam | 0:45 | 7:15 |
| 8 The data problem | Adam | 1:30 | 8:45 |
| 9 Quality | Adam | 0:45 | 9:30 |
| 10 LIVE dashboard | Adam | 1:15 | 10:45 |
| 11 The answer in detail | Adam | 1:00 | 11:45 |
| 12 Holidays | Adam | 1:00 | 12:45 |
| 13 Two extensions | both | 0:45 | 13:30 |
| 14 Limits, AI, thanks | both | 0:45 | 14:15 |

If you are over 15:00 at slide 10, cut slide 5 to one sentence and slide 13 to the scheduling half.

---

## Before you start (cheat sheet, 30 minutes ahead)

1. `git pull`, then activate the virtual environment. Confirm `data/warehouse.duckdb` exists on the
   presenting laptop (`data/` is not in git).
2. Run the demo command once now: `python run_pipeline.py --no-advance`. It takes 50 to 80 seconds
   and must end with `finished: success`. This also warms the disk cache, so the live run is the
   faster one.
3. Terminal 1: type the demo command and do not press Enter yet:
   `python run_pipeline.py --no-advance 2>&1 | grep INFO`
   This shows only the log lines on the slide. The full dbt output (about 370 lines) is in
   `logs/run_<time>.log`. If the lines all appear at the end instead of one by one, use
   `| grep --line-buffered INFO`. Make the font large (Ctrl and plus until the text is readable from
   the back).
4. Terminal 2: `python dashboard/app.py`, then open `http://127.0.0.1:8050` in a browser tab and
   check that chart 2 starts on "Highest late rate" and shows furniture mattress at the top.
5. Open `docs/slides.pdf` in presentation mode. Know the backup pages: index 15, B1 demo fallback 16,
   B14 idempotency table 29. Keep a copy of the PDF on a phone or a USB stick.
6. The same-cutoff run needs no network: the log says "already loaded, skipping". A missing warehouse
   would need the Kaggle token and a download, so do not attempt that live.
7. Window order for the talk: slides, terminal 1, slides, browser, slides. Alt+Tab once, not hunting.

---

## Slide 1 (Christ, 0:30)

**Say.** Good morning. We are Adam Dandan and Christ Trad. Our project answers one question about an
online store: which product categories, sellers and regions cause the most late deliveries, and do
public holidays make it worse? We will give you the answer first, then show why you can trust it,
and then run the pipeline live.

**Do.** Smile, advance. Do not read the subtitle.

## Slide 2 (Christ, 1:00)

**Say.** Here is the answer. Of 110,189 delivered order items, 6.59 percent arrived after the date
promised at checkout. The pattern follows the destination. Customers in the Northeast see 12.5
percent late items, 2.2 times the rate in the South, and wait 19.8 days on average against 12.4
overall. Public holidays do not make it worse. Orders bought on a holiday were late 6.22 percent of
the time against 6.79 otherwise, and after removing the month effect the odds ratio is 0.75, so
lower, not higher.

The person asking is an operations lead who has to decide which sellers to coach, when to buy extra
carrier capacity, and which regions need a more honest promised date. Late means delivered after
that promised date. The 2,454 undelivered items stay unknown. We never count them as on time.

**Do.** Point at each card in turn.

## Slide 3 (Christ, 0:45)

**Say.** Three sources of two types. First, the store's operational database from Olist: nine related
tables, 99,441 orders and 112,650 items, loaded into DuckDB and read back with SQL. Second and third,
two public APIs that need no key: Nager.Date for Brazilian public holidays, 141 rows over ten years,
and Frankfurter for ECB exchange rates, 647 quoted days. The real exchange rate moved 27 percent
during the period, so converting at one flat rate would have been wrong. Before we adopted each
source we pulled at least 50 records with code. No secret is in the repository: the Kaggle token
stays in a local environment file.

## Slide 4 (Christ, 1:15)

**Say.** Everything lives in one DuckDB file, so there is nothing to keep in sync between the two of
us. We follow the medallion pattern. Bronze is raw and never edited: the files as received, the full
operational dump, and an incremental slice. Silver conforms the data: staging has one model per
source table, and silver standardizes values and flags invalid rows. Gold classifies: four
dimensions, one fact table and a snapshot, and this is where business rules such as is late live.

The red path is the quarantine. A row that breaks a rule is kept with a reason and kept out of the
fact, never silently dropped. Underneath, a single command, run pipeline, and a daily GitHub Actions
job.

**Do.** Trace the picture left to right with your finger, then the red arrow.

## Slide 5 (Christ, 0:45)

**Say.** Olist is a static dump, so we simulate a daily feed. Each run moves a cutoff 30 days
forward and pulls only the orders up to it. The watermark is the latest purchase already loaded. We
also pull the last seven days again, the overlap, so an order that was edited after its first load
is corrected instead of missed. The load is an upsert on order id, so a re-pull replaces rows and
never duplicates them. And every run checks that extracted equals loaded.

**Cut if late.** "A moving cutoff, a watermark and a seven day overlap, loaded as an upsert so a
re-pull can never duplicate."

## Slide 6, LIVE (Christ, 2:15)

**Say, before pressing Enter (0:15).** One command runs the whole pipeline. I am running it with
no advance, which means the same cutoff again, so this is a re-run of a warehouse that is already
complete.

**Do.** Switch to terminal 1 and press Enter. Stay on the terminal and point at lines as they appear.
Measured on 2026-12-08: a warm run takes about 50 seconds, a cold one (first run of the day) about 80.
Key your words to the lines, not to the clock.

**Say while it runs, in this order.**

- Within the first 3 seconds (extract and reconcile lines): "It skips the downloads because the
  sources are already loaded. Then the extract: it pulls the overlap again, two orders, and replaces
  them. Then the reconcile: extracted two, loaded two, quarantined zero, and it says OK."
- Then a pause of about 15 seconds while dbt starts. Fill it with: "Now dbt takes over. The first step
  is the region seed, a small hand-written table that maps Brazilian states to the five macro
  regions. This is the slow part, because dbt starts up and compiles the project."
- When the first `dbt run` line appears (about 30 seconds): "Twenty-three models built. Next the
  snapshot, which records the seller tier history, and then the models once more, because the
  snapshot can only read a model that already exists."
- When the test line appears (about 50 seconds): "And the tests: 96 pass, one warning. The warning is
  the eight orders marked delivered without a delivery date, which we log but do not hide."
- Last lines: "Seven order items are excluded from the fact, those are the quarantined ones. A row is written
  to the run log, and the run finishes with success."

**Say after it finishes (0:35).** The property that matters for a warehouse is that running it twice
changes nothing. We prove it with a script that runs the pipeline in both modes and compares 19
tables by row count and a content hash. It takes a few minutes, so here is its saved result: all 19
tables identical, verdict idempotent. You can re-run this pipeline at any time.

**If the run is slow.** Say: "While this finishes, the one thing to remember is that a failed step
still writes a failed row to the run log and exits with a non-zero code, so a broken run is never
silent."

**If the run fails or hangs.** Say: "The live run did not complete on this machine, so here is the
output of the successful run we captured on December 7." Go to backup page 16 (B1). Do not apologise
and do not debug in front of the room.

**Hand-off.** "Adam will now take you through the model and the answer."

## Slide 7 (Adam, 0:45)

**Say.** The model is a star schema with one explicit grain: one row per order item, 112,643 rows. An
order has several items from different sellers, so lateness has to be attributed to the seller and
the product of each item. There are four dimensions. Date, which carries the holiday flag from
Nager.Date. Product. Customer. And seller, which is a Type 2 dimension I will come back to. Every
dimension has an unknown member, so a missing key shows up as a visible row instead of a null. And
we did not join payments at this grain, because payments are per order and would multiply the fact
rows.

## Slide 8 (Adam, 1:30)

**Say.** One problem we found in the data. The customer id in Olist is not a person. It is a key
created per order. So 99,441 rows hide 96,096 real customers, and 2,997 of them bought more than
once under different ids. If we had keyed the customer dimension on customer id, every repeat
purchase would look like a new customer.

We key on customer unique id instead. 122 people have a conflicting state or city across their
orders, and we resolve that with a fixed tie-break, the lowest customer id, so the result is the same
every run.

The risk is the same kind of mistake everywhere in this model: a join on a key that is not unique
silently multiplies the fact. So we check the row count after every join. The table shows it. 112,650
items go in, the only drop is seven items that belong to quarantined orders, and every other join
leaves the count unchanged.

**Do.** Point at the two bars, then at the single minus seven in the table.

## Slide 9 (Adam, 0:45)

**Say.** Quality. 97 dbt tests run on every run. Most are not-null and unique keys, and seven are
relationships tests that tie the fact to every dimension. Each test has a severity. Stop aborts the
run: 96 of them. Quarantine moves failing rows to a table with a reason: six orders, seven items,
have a delivery date although their status says they are not delivered. And one warning is logged:
eight orders are marked delivered without a date. The counts reconcile on every run: 112,650 minus 7
equals 112,643. They are checked, not asserted.

## Slide 10, LIVE dashboard (Adam, 1:15)

**Say and do.** The dashboard reads only the gold schema. *(Switch to the browser.)* Chart one is the
late rate by purchase month. Chart two is by category, with a callback. *(Click "Most delivered
items", then back to "Highest late rate".)* The highest rates sit on small categories, and the big
categories are near the median. Chart three is region against holiday, with a second callback.
*(Click "Customer region".)* Undelivered items are excluded, and months with fewer than 100 items
stay off the chart, so nothing plots at zero or a hundred percent. Panel four is a bonus: pick a
seller with real tier history and watch their on-time rate move version by version. *(Pick a seller
from the dropdown.)*

**If the browser tab is dead.** Go back to the slide: the four screenshots are the same panels. Say
so in one sentence and continue.

## Slide 11 (Adam, 1:00)

**Say.** Now the answer in detail. By region, the destination dominates. Customers in the Northeast
see 12.5 percent late items against 5.7 in the South, with intervals that do not overlap, and they
wait 19.8 days. The dashed line is the overall 6.59.

By category, nothing large stands out. Bed bath table holds 10.6 percent of all late items, but its
own rate is 7.0 percent, close to the median of 6.2. It is big, not bad. The highest rates sit on
tiny categories, such as furniture mattress and upholstery, 13.5 percent on 37 items.

By seller, lateness is broad. 1,696 of 2,970 sellers had no late item at all. The top five percent,
148 sellers, hold 59 percent of late items but also 49 percent of the volume.

## Slide 12 (Adam, 1:00)

**Say.** Do holidays make it worse? We counted orders, not items, because the items of one order are
not independent. Unadjusted, orders bought on a holiday were late 6.22 percent of the time against
6.79, and that difference is not significant. But lateness varies from 0.6 to 18 percent by month,
and holidays are spread unevenly across months, so we adjusted for the month. A Mantel-Haenszel
analysis over 15 monthly strata gives an odds ratio of 0.75. Within the same month, holiday orders
are less likely to be late.

We say association, not cause. One candidate explanation is that promised dates already carry slack
around known holidays, and we cannot test that with this data.

**Do.** Point at the orange squares: holiday dates against the monthly line.

## Slide 13, two extensions (Christ then Adam, 0:45)

**Christ.** Scheduling. GitHub Actions runs the pipeline every day and runs the tests first. The
warehouse is cached so the watermark survives between runs, and every run writes a row to the run log.
A cold start on Actions loaded 28 orders with nothing quarantined.

**Adam.** History. The seller dimension is Type 2 on a derived on-time tier. A dbt snapshot records
when a seller moves between good, average and poor, and the fact joins to the tier in effect on the
order date. We rebuilt the warehouse day by day, not in one catch-up, so the history is real: about a
quarter of sellers carry more than one tier version, up to ten for the most-changed seller. An honest
limit: poor is late by construction, because the tier comes from the late rate.

## Slide 14 (Adam then Christ, 0:45)

**Adam.** Limits. The feed is simulated from a closed dump. The seller view is thin: 88 percent of
poor sellers have fewer than ten deliveries. And our statistics are descriptive.

**Christ.** We used Claude Code throughout. We planned first, directed it on our own track, and ran
and checked everything. In the final review it found that the dashboard category chart showed the
lowest rates instead of the highest; we fixed it and added a test. Everything is reproducible from
the repository, tagged v1.0. Thank you. We are happy to take your questions.

**Do.** Leave slide 14 up. During questions, jump with the page numbers in `qa.md`.

---

## Rules for the questions

- Whoever is asked answers first, even if it is the other person's track. The other adds only if
  something is missing, and does not take over.
- "The assistant wrote it" is not an answer (course text). Say what the code does and why.
- If you do not know, say what you would check and where (the file or the decision number).
- Use the backup index (page 15) to jump. It maps each type of question to slides.

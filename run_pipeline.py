"""One command: extract -> transform -> test, with a log and a run_log row.

What a run does:
1. Makes sure the operational database and both APIs are loaded (downloads
   Olist from Kaggle, pulls holidays/FX, only if any is missing).
2. Extracts the next window of orders and items into the raw schema, using the
   saved watermark, the overlap window and a cutoff that moves forward each run.
3. Checks that rows extracted = rows loaded at the raw layer (always true: raw
   never quarantines anything, by design, see CLAUDE.md 2).
4. Runs dbt seed, dbt run, dbt snapshot (the seller History extension), dbt run
   again, then dbt test.
5. Counts the order items quality has quarantined out of fact_order_item (D23)
   and writes one row to pipeline.run_log, also when the run failed. This
   count is a separate, downstream thing from step 3's reconciliation: raw
   accepts every row by construction, quarantine happens later, between
   silver and gold.

It exits with a non-zero code when anything fails, including a dbt test.

Run with: python run_pipeline.py
          python run_pipeline.py --no-advance   (same cutoff again, changes nothing)
          python run_pipeline.py --full         (load everything up to the last order)
"""

import argparse
import logging
import os
import sys
import uuid
from datetime import date, datetime, timezone
from pathlib import Path

import duckdb

REPO_ROOT = Path(__file__).resolve().parent
LOG_DIR = REPO_ROOT / "logs"
DB_PATH = REPO_ROOT / "data" / "warehouse.duckdb"
DBT_ARGS = ["--project-dir", "dbt", "--profiles-dir", "dbt"]


class PipelineError(Exception):
    """A step failed in a way that should stop the run."""


def setup_logging() -> logging.Logger:
    LOG_DIR.mkdir(exist_ok=True)
    log_file = LOG_DIR / f"run_{datetime.now():%Y%m%d_%H%M%S}.log"
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[logging.FileHandler(log_file), logging.StreamHandler(sys.stdout)],
        force=True,
    )
    logger = logging.getLogger("run_pipeline")
    logger.info("log file: %s", log_file)
    return logger


def operational_db_ready() -> bool:
    if not DB_PATH.exists():
        return False
    con = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        found = con.execute(
            "select count(*) from information_schema.tables "
            "where table_schema = 'raw_operational' and table_name = 'orders'"
        ).fetchone()[0]
    finally:
        con.close()
    return found == 1


def ensure_operational_db(logger: logging.Logger) -> None:
    if operational_db_ready():
        logger.info("operational database already loaded, skipping the Kaggle download")
        return
    from src.extract import olist_db

    logger.info("operational database missing, downloading Olist and loading it")
    olist_db.download_if_needed()
    olist_db.load_into_duckdb()


def table_ready(table: str) -> bool:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        found = con.execute(
            "select count(*) from information_schema.tables "
            "where table_schema = 'raw_operational' and table_name = ?",
            [table],
        ).fetchone()[0]
    finally:
        con.close()
    return found == 1


def ensure_holidays_and_fx(logger: logging.Logger) -> None:
    """Both APIs give a fixed historical range (D18), so one pull is enough;
    re-run only if raw_operational.holidays/fx_rates are missing."""
    from src.extract import fx_api, holidays_api

    if table_ready("holidays"):
        logger.info("holidays already loaded, skipping the Nager.Date pull")
    else:
        logger.info("holidays missing, pulling from Nager.Date and loading it")
        years = list(range(2015, 2025))
        holidays_api.extract(years)
        holidays_api.load_into_duckdb()

    if table_ready("fx_rates"):
        logger.info("fx rates already loaded, skipping the Frankfurter pull")
    else:
        logger.info("fx rates missing, pulling from Frankfurter and loading them")
        fx_api.extract("2016-09-01", "2018-11-12")
        fx_api.load_into_duckdb()


def extract(logger: logging.Logger, args: argparse.Namespace):
    from src.extract.manifest import append_entry
    from src.extract.olist_incremental import extract_incremental

    cutoff = date.max if args.full else args.cutoff_date
    con = duckdb.connect(str(DB_PATH))
    try:
        result = extract_incremental(
            con,
            advance_days=args.advance_days,
            overlap_days=args.overlap_days,
            cutoff_date=cutoff,
            advance=not args.no_advance,
        )
    finally:
        con.close()

    logger.info(
        "extract: cutoff %s, window from %s, watermark %s -> %s",
        result.cutoff_date,
        result.window_start or "the beginning",
        result.watermark_before,
        result.watermark_after,
    )
    logger.info(
        "extract: %d orders pulled (%d new, %d re-pulled from the overlap), %d items",
        result.orders_extracted,
        result.orders_new,
        result.orders_extracted - result.orders_new,
        result.items_extracted,
    )
    append_entry(
        source="olist_incremental",
        url="SELECT * FROM raw_operational.orders/order_items "
        f"WHERE order_purchase_timestamp < end of {result.cutoff_date}",
        record_count=result.rows_extracted,
        notes=f"watermark {result.watermark_before} -> {result.watermark_after}",
    )
    return result


def reconcile(logger: logging.Logger, result, quarantined: int = 0) -> None:
    from src.load.run_log import reconciles

    ok = reconciles(result.rows_extracted, result.rows_loaded, quarantined)
    logger.info(
        "reconcile: extracted %d, loaded %d, quarantined %d -> %s",
        result.rows_extracted,
        result.rows_loaded,
        quarantined,
        "OK" if ok else "MISMATCH",
    )
    if not ok:
        raise PipelineError("rows extracted do not equal rows loaded plus quarantined")


def run_dbt(logger: logging.Logger, command: str, strict: bool = True) -> str:
    from dbt.cli.main import dbtRunner

    outcome = dbtRunner().invoke([command, *DBT_ARGS])
    results = getattr(outcome.result, "results", None) or []
    counts: dict[str, int] = {}
    for item in results:
        status = str(getattr(item.status, "value", item.status))
        counts[status] = counts.get(status, 0) + 1
    summary = ", ".join(f"{n} {s}" for s, n in sorted(counts.items())) or "no results"
    logger.info("dbt %s: %s", command, summary)
    if not outcome.success:
        if outcome.exception:
            logger.error("dbt %s raised: %s", command, outcome.exception)
        if not strict:
            # Expected on a brand new warehouse: dim_seller/fact_order_item
            # ref() dim_seller_history, which the snapshot step right after
            # this call is what actually creates. A second dbt run, once
            # the snapshot exists, builds those two cleanly.
            logger.warning(
                "dbt %s had failures, continuing (expected before the first snapshot)",
                command,
            )
            return summary
        raise PipelineError(f"dbt {command} failed ({summary})")
    return summary


def count_quarantined(logger: logging.Logger) -> int:
    """Items excluded from fact_order_item by quality.quarantine_orders or
    quality.quarantine_order_items (CLAUDE.md 3.8, D23). Item count, not
    order count, so it is directly comparable to rows_extracted/rows_loaded.
    Returns 0 if the quarantine tables do not exist yet (a run that failed
    before dbt ever built them). Not read_only: dbt's own duckdb connection
    is still open in this process at this point, and DuckDB refuses a second
    connection to the same file with a different read_only setting."""
    con = duckdb.connect(str(DB_PATH))
    try:
        count = con.execute(
            "select count(*) from staging.stg_olist__order_items i "
            "where i.order_id in (select order_id from quality.quarantine_orders) "
            "or (i.order_id, i.order_item_id) in ("
            "    select order_id, order_item_id from quality.quarantine_order_items"
            ")"
        ).fetchone()[0]
    except duckdb.CatalogException:
        logger.info("quarantine tables do not exist yet, reporting 0 quarantined")
        count = 0
    finally:
        con.close()
    return count


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the late-deliveries pipeline.")
    parser.add_argument(
        "--advance-days",
        type=int,
        default=30,
        help="days the simulated cutoff moves each run",
    )
    parser.add_argument(
        "--overlap-days",
        type=int,
        default=7,
        help="days re-pulled before the watermark",
    )
    parser.add_argument(
        "--cutoff-date",
        type=date.fromisoformat,
        help="set the cutoff to this date (YYYY-MM-DD)",
    )
    parser.add_argument(
        "--no-advance",
        action="store_true",
        help="keep the saved cutoff instead of moving it",
    )
    parser.add_argument(
        "--full", action="store_true", help="move the cutoff to the last order date"
    )
    args = parser.parse_args(argv)

    os.chdir(REPO_ROOT)
    logger = setup_logging()
    started_at = datetime.now(timezone.utc).replace(tzinfo=None)
    run_id = f"{started_at:%Y%m%d_%H%M%S}_{uuid.uuid4().hex[:6]}"
    logger.info("pipeline run %s started", run_id)

    result = None
    quarantined = 0
    status = "success"
    message = ""
    try:
        ensure_operational_db(logger)
        ensure_holidays_and_fx(logger)
        result = extract(logger, args)
        reconcile(logger, result)
        seed = run_dbt(logger, "seed")
        # dim_seller's history comes from a dbt snapshot (the History
        # extension, D5/D21), and a snapshot can only read a model that
        # already exists as a table. So: build everything once, snapshot
        # the now-fresh int_seller_on_time_tier, then build again so
        # dim_seller and fact_order_item pick up the snapshot's output.
        run_dbt(logger, "run", strict=False)
        snapshot = run_dbt(logger, "snapshot")
        run = run_dbt(logger, "run")
        tests = run_dbt(logger, "test")
        quarantined = count_quarantined(logger)
        logger.info("quarantine: %d order items currently excluded from fact_order_item", quarantined)
        message = f"dbt seed: {seed}; run: {run}; snapshot: {snapshot}; test: {tests}"
    except PipelineError as error:
        status, message = "failed", str(error)
        logger.error("run failed: %s", message)
    except Exception as error:
        status, message = "failed", f"{type(error).__name__}: {error}"
        logger.exception("run failed")

    try:
        from src.load.run_log import RunRecord, write_run_log

        record = RunRecord(
            run_id=run_id,
            started_at=started_at,
            finished_at=datetime.now(timezone.utc).replace(tzinfo=None),
            status=status,
            cutoff_date=result.cutoff_date if result else None,
            watermark_before=result.watermark_before if result else None,
            watermark_after=result.watermark_after if result else None,
            rows_extracted=result.rows_extracted if result else 0,
            rows_loaded=result.rows_loaded if result else 0,
            rows_quarantined=quarantined,
            message=message,
        )
        con = duckdb.connect(str(DB_PATH))
        try:
            write_run_log(con, record)
        finally:
            con.close()
        logger.info("run_log: wrote %s (%s)", run_id, status)
    except Exception:
        logger.exception("could not write the run_log row")
        status = "failed"

    logger.info("pipeline run %s finished: %s", run_id, status)
    return 0 if status == "success" else 1


if __name__ == "__main__":
    sys.exit(main())

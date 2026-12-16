from datetime import date, datetime

import duckdb

import run_pipeline
from src.extract.olist_incremental import extract_incremental
from src.load.run_log import RunRecord, reconciles, write_run_log
from tests.conftest import build_operational


def test_reconciliation_accepts_matching_counts():
    assert reconciles(100, 97, 3)
    assert reconciles(0, 0, 0)


def test_reconciliation_rejects_a_missing_row():
    assert not reconciles(100, 97, 2)
    assert not reconciles(100, 101, 0)


def test_run_log_stores_one_row_per_run(con):
    started = datetime(2026, 11, 28, 10, 0)
    finished = datetime(2026, 11, 28, 10, 1)
    write_run_log(
        con,
        RunRecord(
            run_id="run_1",
            started_at=started,
            finished_at=finished,
            status="success",
            cutoff_date=date(2017, 1, 30),
            rows_extracted=7,
            rows_loaded=7,
            message="ok",
        ),
    )
    write_run_log(con, RunRecord("run_2", started, finished, "failed", message="boom"))
    rows = con.execute(
        "select run_id, status, rows_extracted, rows_loaded, rows_quarantined "
        "from pipeline.run_log order by run_id"
    ).fetchall()
    assert rows == [("run_1", "success", 7, 7, 0), ("run_2", "failed", 0, 0, 0)]


def test_a_failed_run_writes_a_failed_row_and_returns_a_non_zero_code(
    tmp_path, monkeypatch
):
    db_file = tmp_path / "warehouse.duckdb"
    file_con = duckdb.connect(str(db_file))
    build_operational(file_con)
    # Mark holidays/fx as already loaded, same as any run after the first ever
    # one, so run_pipeline.main() doesn't hit the real Nager.Date/Frankfurter
    # APIs here: this test is about the cutoff-validation failure path, not
    # about those APIs, and a live network call made it flaky in CI (a
    # transient Frankfurter timeout failed the run for an unrelated reason
    # and broke this test's message assertion, 2026-12-11 and 2026-12-16).
    file_con.execute("create table raw_operational.holidays (x int)")
    file_con.execute("create table raw_operational.fx_rates (x int)")
    extract_incremental(file_con, cutoff_date=date(2017, 1, 31))
    file_con.close()

    monkeypatch.setattr(run_pipeline, "DB_PATH", db_file)
    monkeypatch.setattr(run_pipeline, "LOG_DIR", tmp_path / "logs")
    monkeypatch.chdir(tmp_path)

    exit_code = run_pipeline.main(["--cutoff-date", "2017-01-01"])

    assert exit_code == 1
    check = duckdb.connect(str(db_file), read_only=True)
    status, message = check.execute(
        "select status, message from pipeline.run_log"
    ).fetchone()
    check.close()
    assert status == "failed"
    assert "before the saved cutoff" in message

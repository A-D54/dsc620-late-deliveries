"""The run_log table: one row per pipeline run, whether it worked or not."""

from dataclasses import dataclass
from datetime import date, datetime

import duckdb


@dataclass
class RunRecord:
    run_id: str
    started_at: datetime
    finished_at: datetime
    status: str
    cutoff_date: date | None = None
    watermark_before: datetime | None = None
    watermark_after: datetime | None = None
    rows_extracted: int = 0
    rows_loaded: int = 0
    rows_quarantined: int = 0
    message: str = ""


def ensure_run_log(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("create schema if not exists pipeline")
    con.execute(
        "create table if not exists pipeline.run_log ("
        "run_id varchar primary key, started_at timestamp, finished_at timestamp, "
        "status varchar, cutoff_date date, watermark_before timestamp, "
        "watermark_after timestamp, rows_extracted bigint, rows_loaded bigint, "
        "rows_quarantined bigint, message varchar)"
    )


def write_run_log(con: duckdb.DuckDBPyConnection, record: RunRecord) -> None:
    ensure_run_log(con)
    con.execute(
        "insert into pipeline.run_log values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [
            record.run_id,
            record.started_at,
            record.finished_at,
            record.status,
            record.cutoff_date,
            record.watermark_before,
            record.watermark_after,
            record.rows_extracted,
            record.rows_loaded,
            record.rows_quarantined,
            record.message,
        ],
    )


def reconciles(extracted: int, loaded: int, quarantined: int) -> bool:
    """Every extracted row must end up loaded or quarantined, nothing else."""
    return extracted == loaded + quarantined

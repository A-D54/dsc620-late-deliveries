"""Incremental extraction of orders and order items (decision D16).

Reads the store's operational database (raw_operational) with SQL and upserts
the pulled rows into the raw schema. Each run pulls orders whose purchase
timestamp is in [watermark - overlap_days, end of cutoff date]. The cutoff moves
forward every run, which simulates new orders arriving on a static dump.
The watermark is the latest purchase timestamp loaded so far, saved in
pipeline.watermark.

The load is an upsert on order_id inside one transaction, so running again at
the same cutoff replaces identical rows and leaves the tables unchanged.
"""

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

import duckdb

SOURCE_NAME = "olist_orders"
EARLIEST = datetime(1900, 1, 1)


@dataclass
class ExtractResult:
    cutoff_date: date
    window_start: datetime | None
    watermark_before: datetime | None
    watermark_after: datetime | None
    orders_extracted: int
    orders_new: int
    items_extracted: int
    orders_loaded: int
    items_loaded: int

    @property
    def rows_extracted(self) -> int:
        return self.orders_extracted + self.items_extracted

    @property
    def rows_loaded(self) -> int:
        return self.orders_loaded + self.items_loaded


def next_cutoff(
    prev_cutoff: date | None, min_date: date, max_date: date, advance_days: int
) -> date:
    """Move the cutoff forward by advance_days, never past the last order date."""
    start = prev_cutoff if prev_cutoff is not None else min_date - timedelta(days=1)
    return min(start + timedelta(days=advance_days), max_date)


def window_start(watermark: datetime | None, overlap_days: int) -> datetime | None:
    """Where the pull begins: the watermark minus the overlap, or None on a first run."""
    if watermark is None:
        return None
    return watermark - timedelta(days=overlap_days)


def ensure_state(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("create schema if not exists raw")
    con.execute("create schema if not exists pipeline")
    con.execute(
        "create table if not exists raw.orders as "
        "select *, cast(null as timestamp) as _loaded_at "
        "from raw_operational.orders where false"
    )
    con.execute(
        "create table if not exists raw.order_items as "
        "select *, cast(null as timestamp) as _loaded_at "
        "from raw_operational.order_items where false"
    )
    con.execute(
        "create table if not exists pipeline.watermark ("
        "source varchar primary key, watermark_ts timestamp, "
        "cutoff_date date, updated_at timestamp)"
    )


def get_state(
    con: duckdb.DuckDBPyConnection,
) -> tuple[datetime | None, date | None]:
    row = con.execute(
        "select watermark_ts, cutoff_date from pipeline.watermark where source = ?",
        [SOURCE_NAME],
    ).fetchone()
    return (row[0], row[1]) if row else (None, None)


def extract_incremental(
    con: duckdb.DuckDBPyConnection,
    advance_days: int = 30,
    overlap_days: int = 7,
    cutoff_date: date | None = None,
    advance: bool = True,
) -> ExtractResult:
    """Pull the next window of orders and items into raw. Returns the counts."""
    ensure_state(con)
    watermark_before, prev_cutoff = get_state(con)

    min_date, max_date = con.execute(
        "select min(cast(order_purchase_timestamp as date)), "
        "max(cast(order_purchase_timestamp as date)) from raw_operational.orders"
    ).fetchone()

    if cutoff_date is not None:
        if prev_cutoff is not None and cutoff_date < prev_cutoff:
            raise ValueError(
                f"cutoff {cutoff_date} is before the saved cutoff {prev_cutoff}"
            )
        cutoff = min(cutoff_date, max_date)
    elif advance or prev_cutoff is None:
        cutoff = next_cutoff(prev_cutoff, min_date, max_date, advance_days)
    else:
        cutoff = prev_cutoff

    start = window_start(watermark_before, overlap_days)
    lower = start or EARLIEST
    upper = datetime.combine(cutoff + timedelta(days=1), datetime.min.time())
    loaded_at = datetime.now(timezone.utc).replace(tzinfo=None)

    con.execute("begin transaction")
    try:
        con.execute(
            "create or replace temp table _window as "
            "select * from raw_operational.orders "
            "where order_purchase_timestamp >= ? and order_purchase_timestamp < ?",
            [lower, upper],
        )
        orders_extracted = con.execute("select count(*) from _window").fetchone()[0]
        orders_new = con.execute(
            "select count(*) from _window where ? is null "
            "or order_purchase_timestamp > ?",
            [watermark_before, watermark_before],
        ).fetchone()[0]
        items_extracted = con.execute(
            "select count(*) from raw_operational.order_items "
            "where order_id in (select order_id from _window)"
        ).fetchone()[0]

        con.execute(
            "delete from raw.orders where order_id in (select order_id from _window)"
        )
        con.execute(
            "delete from raw.order_items "
            "where order_id in (select order_id from _window)"
        )
        con.execute(
            "insert into raw.orders select *, cast(? as timestamp) from _window",
            [loaded_at],
        )
        con.execute(
            "insert into raw.order_items "
            "select oi.*, cast(? as timestamp) from raw_operational.order_items oi "
            "where oi.order_id in (select order_id from _window)",
            [loaded_at],
        )

        orders_loaded = con.execute(
            "select count(*) from raw.orders where _loaded_at = ?", [loaded_at]
        ).fetchone()[0]
        items_loaded = con.execute(
            "select count(*) from raw.order_items where _loaded_at = ?", [loaded_at]
        ).fetchone()[0]
        watermark_after = con.execute(
            "select max(order_purchase_timestamp) from raw.orders"
        ).fetchone()[0]

        con.execute(
            "insert into pipeline.watermark values (?, ?, ?, ?) "
            "on conflict (source) do update set "
            "watermark_ts = excluded.watermark_ts, "
            "cutoff_date = excluded.cutoff_date, "
            "updated_at = excluded.updated_at",
            [SOURCE_NAME, watermark_after, cutoff, loaded_at],
        )
        con.execute("drop table if exists _window")
        con.execute("commit")
    except Exception:
        con.execute("rollback")
        raise

    return ExtractResult(
        cutoff_date=cutoff,
        window_start=start,
        watermark_before=watermark_before,
        watermark_after=watermark_after,
        orders_extracted=orders_extracted,
        orders_new=orders_new,
        items_extracted=items_extracted,
        orders_loaded=orders_loaded,
        items_loaded=items_loaded,
    )

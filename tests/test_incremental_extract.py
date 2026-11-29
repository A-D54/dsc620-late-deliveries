from datetime import date, datetime

import pytest

from src.extract.olist_incremental import (
    extract_incremental,
    get_state,
    next_cutoff,
    window_start,
)


def snapshot(con):
    """Content of raw, ignoring the load timestamp, so two runs can be compared."""
    orders = con.execute(
        "select order_id, order_status, order_purchase_timestamp "
        "from raw.orders order by order_id"
    ).fetchall()
    items = con.execute(
        "select order_id, order_item_id, price from raw.order_items "
        "order by order_id, order_item_id"
    ).fetchall()
    return orders, items


def test_first_cutoff_covers_the_first_advance_days():
    cutoff = next_cutoff(None, date(2017, 1, 1), date(2017, 3, 30), 30)
    assert cutoff == date(2017, 1, 30)


def test_cutoff_moves_forward_by_advance_days():
    cutoff = next_cutoff(date(2017, 1, 30), date(2017, 1, 1), date(2017, 3, 30), 30)
    assert cutoff == date(2017, 3, 1)


def test_cutoff_never_passes_the_last_order_date():
    near_end = next_cutoff(date(2017, 3, 25), date(2017, 1, 1), date(2017, 3, 30), 30)
    at_end = next_cutoff(date(2017, 3, 30), date(2017, 1, 1), date(2017, 3, 30), 30)
    assert near_end == date(2017, 3, 30)
    assert at_end == date(2017, 3, 30)


def test_window_starts_at_the_watermark_minus_the_overlap():
    assert window_start(None, 7) is None
    assert window_start(datetime(2017, 1, 20, 9, 15), 7) == datetime(2017, 1, 13, 9, 15)


def test_first_run_loads_only_orders_up_to_the_cutoff(con):
    result = extract_incremental(con, advance_days=30)
    assert result.cutoff_date == date(2017, 1, 30)
    ids = [
        r[0]
        for r in con.execute("select order_id from raw.orders order by 1").fetchall()
    ]
    assert ids == ["o1", "o2", "o3"]
    assert result.watermark_after == datetime(2017, 1, 20, 9, 15)
    assert get_state(con) == (datetime(2017, 1, 20, 9, 15), date(2017, 1, 30))


def test_extracted_and_loaded_counts_match(con):
    result = extract_incremental(con, advance_days=30)
    assert (result.orders_extracted, result.items_extracted) == (3, 4)
    assert (result.orders_loaded, result.items_loaded) == (3, 4)
    assert result.rows_extracted == result.rows_loaded == 7


def test_running_again_at_the_same_cutoff_changes_nothing(con):
    extract_incremental(con, advance_days=30)
    before = snapshot(con)
    second = extract_incremental(con, advance_days=30, advance=False)
    assert snapshot(con) == before
    assert second.cutoff_date == date(2017, 1, 30)
    assert second.orders_new == 0


def test_overlap_repulls_recent_orders_without_duplicating_them(con):
    extract_incremental(con, advance_days=30, overlap_days=15)
    second = extract_incremental(con, advance_days=30, overlap_days=15, advance=False)
    # o3 is the watermark order, o2 is within 15 days of it, o1 is not
    assert second.orders_extracted == 2
    assert second.orders_new == 0
    assert con.execute("select count(*) from raw.orders").fetchone()[0] == 3
    assert (
        con.execute("select count(distinct order_id) from raw.orders").fetchone()[0]
        == 3
    )


def test_a_changed_source_row_inside_the_overlap_is_updated(con):
    extract_incremental(con, advance_days=30, overlap_days=7)
    con.execute(
        "update raw_operational.orders set order_status = 'canceled' where order_id = 'o3'"
    )
    extract_incremental(con, advance_days=30, overlap_days=7, advance=False)
    status = con.execute(
        "select order_status from raw.orders where order_id = 'o3'"
    ).fetchone()[0]
    assert status == "canceled"
    assert (
        con.execute("select count(*) from raw.orders where order_id = 'o3'").fetchone()[
            0
        ]
        == 1
    )


def test_later_runs_add_new_orders_and_keep_the_old_ones(con):
    extract_incremental(con, advance_days=30)
    second = extract_incremental(con, advance_days=30)
    assert second.cutoff_date == date(2017, 3, 1)
    assert second.orders_new == 3
    ids = [
        r[0]
        for r in con.execute("select order_id from raw.orders order by 1").fetchall()
    ]
    assert ids == ["o1", "o2", "o3", "o4", "o5", "o6"]


def test_full_load_matches_the_source(con):
    result = extract_incremental(con, cutoff_date=date.max)
    assert result.cutoff_date == date(2017, 3, 30)
    source_orders = con.execute(
        "select count(*) from raw_operational.orders"
    ).fetchone()[0]
    source_items = con.execute(
        "select count(*) from raw_operational.order_items"
    ).fetchone()[0]
    assert con.execute("select count(*) from raw.orders").fetchone()[0] == source_orders
    assert (
        con.execute("select count(*) from raw.order_items").fetchone()[0]
        == source_items
    )


def test_the_cutoff_cannot_move_backwards(con):
    extract_incremental(con, advance_days=30)
    with pytest.raises(ValueError):
        extract_incremental(con, cutoff_date=date(2017, 1, 10))


def test_an_empty_window_still_advances_the_cutoff(con):
    extract_incremental(con, cutoff_date=date(2017, 3, 30))
    result = extract_incremental(con, advance_days=30)
    assert result.cutoff_date == date(2017, 3, 30)
    assert result.orders_new == 0

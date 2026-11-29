from datetime import datetime

import duckdb
import pytest

ORDERS = [
    # order_id, purchase timestamp, status
    ("o1", datetime(2017, 1, 1, 10, 0), "delivered"),
    ("o2", datetime(2017, 1, 5, 12, 30), "delivered"),
    ("o3", datetime(2017, 1, 20, 9, 15), "delivered"),
    ("o4", datetime(2017, 1, 31, 23, 59), "shipped"),
    ("o5", datetime(2017, 2, 3, 8, 0), "delivered"),
    ("o6", datetime(2017, 2, 14, 17, 45), "canceled"),
    ("o7", datetime(2017, 3, 2, 11, 0), "delivered"),
    ("o8", datetime(2017, 3, 30, 15, 0), "delivered"),
]
# two items on o1, one on every other order except o6 (canceled, no items)
ITEMS = [("o1", 1), ("o1", 2)] + [(o[0], 1) for o in ORDERS[1:] if o[0] != "o6"]


def build_operational(c) -> None:
    c.execute("create schema raw_operational")
    c.execute(
        "create table raw_operational.orders ("
        "order_id varchar, customer_id varchar, order_status varchar, "
        "order_purchase_timestamp timestamp, order_approved_at timestamp, "
        "order_delivered_carrier_date timestamp, "
        "order_delivered_customer_date timestamp, "
        "order_estimated_delivery_date timestamp)"
    )
    c.execute(
        "create table raw_operational.order_items ("
        "order_id varchar, order_item_id bigint, product_id varchar, "
        "seller_id varchar, shipping_limit_date timestamp, "
        "price double, freight_value double)"
    )
    for order_id, purchased, status in ORDERS:
        c.execute(
            "insert into raw_operational.orders "
            "values (?, ?, ?, ?, null, null, null, null)",
            [order_id, f"c_{order_id}", status, purchased],
        )
    for order_id, item_id in ITEMS:
        c.execute(
            "insert into raw_operational.order_items "
            "values (?, ?, 'p1', 's1', null, 10.0, 2.0)",
            [order_id, item_id],
        )


@pytest.fixture
def con():
    """An in-memory warehouse with a tiny raw_operational schema."""
    c = duckdb.connect(":memory:")
    build_operational(c)
    yield c
    c.close()

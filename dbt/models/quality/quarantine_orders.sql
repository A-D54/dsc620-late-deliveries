-- Quality: orders quarantined out of the trusted pipeline (CLAUDE.md 3.8).
-- silver_orders keeps every row (Silver never drops data, D19), but three of
-- its date_issue values describe a genuine conflict in the source data, not
-- just a gap: delivered before it was purchased, an estimated date before
-- the purchase date, or a delivery date on an order whose status says it was
-- never delivered. Those cannot be trusted downstream, so fact_order_item
-- excludes any order_id listed here (see its own `where` clause).
--
-- delivered_status_without_date (status says delivered, no date) is NOT
-- quarantined: silver_orders' is_delivered already evaluates false for it,
-- so it does no harm in the fact as-is. It gets a warn-severity test
-- instead (dbt/tests/warn_delivered_status_without_date.sql), not removal.
--
-- Currently 6 real orders match delivery_date_on_undelivered_status; the
-- other two reasons match 0 (confirmed in D19's profiling), but the rule
-- stays defined so a future re-extraction that does hit one is caught.

select
    order_id,
    customer_id,
    order_status,
    order_purchase_timestamp,
    order_estimated_delivery_date,
    order_delivered_customer_date,
    date_issue as reason
from {{ ref('silver_orders') }}
where date_issue in (
    'delivered_before_purchase',
    'estimated_before_purchase',
    'delivery_date_on_undelivered_status'
)

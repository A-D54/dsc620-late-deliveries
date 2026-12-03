-- Warn severity (CLAUDE.md 3.8): order_status says delivered but there is no
-- delivered_customer_date. silver_orders' is_delivered already evaluates
-- false for these, so they do no harm downstream (fact_order_item treats
-- them as not delivered, same as any other undelivered order), so this is a
-- warn, not a quarantine or a stop: log it, do not fail the run.
-- Currently matches 8 real orders (D19).

{{ config(severity = 'warn') }}

select order_id, order_status, order_delivered_customer_date
from {{ ref('silver_orders') }}
where date_issue = 'delivered_status_without_date'

-- Silver: conforms orders. Standardizes status, says whether an order really
-- reached the customer, and flags date problems. It keeps every row, the
-- quarantine decision comes later. No business thresholds live here, so
-- is_late stays in the gold fact.

with orders as (
    select * from {{ ref('stg_olist__orders') }}
),

conformed as (
    select
        order_id,
        customer_id,
        lower(trim(order_status)) as order_status,
        order_purchase_timestamp,
        order_approved_at,
        order_delivered_carrier_date,
        order_delivered_customer_date,
        order_estimated_delivery_date
    from orders
)

select
    *,
    (
        order_status = 'delivered'
        and order_delivered_customer_date is not null
    ) as is_delivered,
    case
        when order_delivered_customer_date < order_purchase_timestamp
            then 'delivered_before_purchase'
        when order_estimated_delivery_date < cast(order_purchase_timestamp as date)
            then 'estimated_before_purchase'
        when order_status = 'delivered' and order_delivered_customer_date is null
            then 'delivered_status_without_date'
        when order_status <> 'delivered' and order_delivered_customer_date is not null
            then 'delivery_date_on_undelivered_status'
    end as date_issue
from conformed

-- Staging: 1:1 with raw_operational.orders. Rename and dedup only.
-- Timestamps already load as TIMESTAMP, so no casts are needed. Status
-- cleanup and date sanity flags happen later, in silver_orders.

with source as (
    select * from {{ source('raw_operational', 'orders') }}
),

deduped as (
    select
        *,
        row_number() over (
            partition by order_id
            order by order_purchase_timestamp desc
        ) as _rn
    from source
)

select
    order_id,
    customer_id,
    order_status,
    order_purchase_timestamp,
    order_approved_at,
    order_delivered_carrier_date,
    order_delivered_customer_date,
    order_estimated_delivery_date
from deduped
where _rn = 1

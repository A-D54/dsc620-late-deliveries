-- Staging: 1:1 with raw_operational.order_items. Each row is an event (one
-- item on one order), so there is no business-key dedup here. The key is the
-- pair (order_id, order_item_id), which is tested in the schema file.

select
    order_id,
    order_item_id,
    product_id,
    seller_id,
    shipping_limit_date,
    price,
    freight_value
from {{ source('raw_operational', 'order_items') }}

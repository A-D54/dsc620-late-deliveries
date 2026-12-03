-- Quality: order items quarantined for an impossible price or freight value
-- (CLAUDE.md 3.8). Zero items match this today (profiled directly against
-- staging.stg_olist__order_items), but the rule stays defined so a negative
-- amount from a future re-extraction gets parked here instead of silently
-- flowing into fact_order_item or breaking the non_negative stop-severity
-- test on the fact table.

select
    order_id,
    order_item_id,
    product_id,
    seller_id,
    price,
    freight_value,
    case
        when price < 0 and freight_value < 0 then 'negative_price_and_freight'
        when price < 0 then 'negative_price'
        else 'negative_freight_value'
    end as reason
from {{ ref('stg_olist__order_items') }}
where price < 0 or freight_value < 0

-- Gold: grain is one row per order item (order_id + order_item_id).
-- Orders and items only for now. Seller, product and customer keys, the
-- holiday flag and the USD amounts get wired in at the integration step.
--
-- Business rules (D9): lateness is only known for orders that really reached
-- the customer. For everything else is_late, days_late and delivery_days
-- are NULL, not false and not zero.
--
-- A date that is missing, or falls outside dim_date, points at the unknown
-- member 19000101 instead of being NULL.

with items as (
    select * from {{ ref('stg_olist__order_items') }}
),

orders as (
    select * from {{ ref('silver_orders') }}
),

joined as (
    select
        i.order_id,
        i.order_item_id,
        o.order_status,
        o.is_delivered,
        cast(o.order_purchase_timestamp as date) as purchase_date,
        cast(o.order_estimated_delivery_date as date) as estimated_date,
        case when o.is_delivered
            then cast(o.order_delivered_customer_date as date)
        end as delivered_date,
        i.price,
        i.freight_value
    from items i
    inner join orders o on o.order_id = i.order_id
)

select
    j.order_id,
    j.order_item_id,
    coalesce(dp.date_key, 19000101) as purchase_date_key,
    coalesce(de.date_key, 19000101) as estimated_date_key,
    coalesce(dd.date_key, 19000101) as delivered_date_key,
    j.order_status,
    j.is_delivered,
    j.price,
    j.freight_value,
    date_diff('day', j.purchase_date, j.delivered_date) as delivery_days,
    date_diff('day', j.estimated_date, j.delivered_date) as days_late,
    j.delivered_date > j.estimated_date as is_late
from joined j
left join {{ ref('dim_date') }} dp on dp.full_date = j.purchase_date
left join {{ ref('dim_date') }} de on de.full_date = j.estimated_date
left join {{ ref('dim_date') }} dd on dd.full_date = j.delivered_date

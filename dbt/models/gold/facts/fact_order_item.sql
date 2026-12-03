-- Gold: grain is one row per order item (order_id + order_item_id).
--
-- Business rules (D9): lateness is only known for orders that really reached
-- the customer. For everything else is_late, days_late and delivery_days
-- are NULL, not false and not zero.
--
-- A date that is missing, or falls outside dim_date, points at the unknown
-- member 19000101 instead of being NULL. The same pattern applies to
-- product_id, customer_unique_id and seller_key: '-1' (or its SCD2
-- surrogate) instead of NULL.
--
-- seller_key is a point-in-time join (CLAUDE.md 3.7, D21): dim_seller
-- carries a seller's on_time_tier as of different dates, so the fact joins
-- to whichever version was in effect on the order's purchase date, not
-- just the current one.
--
-- price_usd/freight_usd convert the BRL amounts using the Frankfurter rate
-- as of the purchase date, carried forward over gaps (D8, silver_fx_rates).
--
-- Quarantine (CLAUDE.md 3.8, D23): orders in quarantine_orders (a date that
-- genuinely conflicts with the order's status) and items in
-- quarantine_order_items (a negative price or freight_value) are excluded
-- below, not just nulled out. Their rows still exist in staging/silver, with
-- a reason, for review; they just never reach the trusted fact.

with items as (
    select * from {{ ref('stg_olist__order_items') }}
    where (order_id, order_item_id) not in (
        select order_id, order_item_id from {{ ref('quarantine_order_items') }}
    )
),

orders as (
    select * from {{ ref('silver_orders') }}
    where order_id not in (select order_id from {{ ref('quarantine_orders') }})
),

customers as (
    select customer_id, customer_unique_id from {{ ref('stg_olist__customers') }}
),

joined as (
    select
        i.order_id,
        i.order_item_id,
        i.product_id,
        i.seller_id,
        c.customer_unique_id,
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
    left join customers c on c.customer_id = o.customer_id
),

seller_unknown as (
    select seller_key from {{ ref('dim_seller') }} where seller_id = '-1'
)

select
    j.order_id,
    j.order_item_id,
    coalesce(dp.date_key, 19000101) as purchase_date_key,
    coalesce(de.date_key, 19000101) as estimated_date_key,
    coalesce(dd.date_key, 19000101) as delivered_date_key,
    coalesce(prod.product_id, '-1') as product_id,
    coalesce(cust.customer_unique_id, '-1') as customer_unique_id,
    coalesce(ds.seller_key, su.seller_key) as seller_key,
    coalesce(ds.seller_id, '-1') as seller_id,
    j.order_status,
    j.is_delivered,
    j.price,
    j.freight_value,
    j.price * fx.usd_rate as price_usd,
    j.freight_value * fx.usd_rate as freight_usd,
    date_diff('day', j.purchase_date, j.delivered_date) as delivery_days,
    date_diff('day', j.estimated_date, j.delivered_date) as days_late,
    j.delivered_date > j.estimated_date as is_late
from joined j
cross join seller_unknown su
left join {{ ref('dim_date') }} dp on dp.full_date = j.purchase_date
left join {{ ref('dim_date') }} de on de.full_date = j.estimated_date
left join {{ ref('dim_date') }} dd on dd.full_date = j.delivered_date
left join {{ ref('dim_product') }} prod on prod.product_id = j.product_id
left join {{ ref('dim_customer') }} cust on cust.customer_unique_id = j.customer_unique_id
left join {{ ref('dim_seller') }} ds
    on ds.seller_id = j.seller_id
    and j.purchase_date >= ds.effective_from
    and (ds.effective_to is null or j.purchase_date < ds.effective_to)
left join {{ ref('silver_fx_rates') }} fx on fx.rate_date = j.purchase_date

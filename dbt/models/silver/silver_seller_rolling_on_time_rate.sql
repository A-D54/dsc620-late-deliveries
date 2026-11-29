-- Silver: each seller's cumulative on-time rate, one row per order the
-- seller has ever shipped, ordered by purchase date. Arithmetic only: this
-- model counts and divides, it does not band the result into a tier. Every
-- consumer would compute this number the same way regardless of purpose, so
-- it belongs in silver, not gold (CLAUDE.md 3.7). Banding it into
-- Good/Average/Poor is a real threshold and lives in
-- gold/dimensions/int_seller_on_time_tier.sql instead.
--
-- Only delivered orders count: an order with no known delivery date has no
-- on-time answer yet (D9), so it cannot move a seller's rate either way.

with items as (
    select distinct order_id, seller_id
    from {{ ref('stg_olist__order_items') }}
),

delivered_orders as (
    select
        order_id,
        cast(order_delivered_customer_date as date) <= cast(order_estimated_delivery_date as date) as on_time
    from {{ ref('silver_orders') }}
    where is_delivered
),

purchase_dates as (
    select order_id, cast(order_purchase_timestamp as date) as purchase_date
    from {{ ref('silver_orders') }}
),

seller_orders as (
    select
        items.seller_id,
        items.order_id,
        purchase_dates.purchase_date,
        delivered_orders.on_time
    from items
    inner join purchase_dates on purchase_dates.order_id = items.order_id
    inner join delivered_orders on delivered_orders.order_id = items.order_id
),

ranked as (
    select
        seller_id,
        order_id,
        purchase_date,
        on_time,
        row_number() over (
            partition by seller_id order by purchase_date, order_id
        ) as orders_so_far,
        sum(case when on_time then 1 else 0 end) over (
            partition by seller_id order by purchase_date, order_id
            rows between unbounded preceding and current row
        ) as on_time_so_far
    from seller_orders
)

select
    seller_id,
    order_id,
    purchase_date,
    orders_so_far,
    on_time_so_far,
    cast(on_time_so_far as double) / orders_so_far as rolling_on_time_rate
from ranked

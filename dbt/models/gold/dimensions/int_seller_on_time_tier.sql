-- Gold: bands each seller's current rolling on-time rate into a tier. This
-- is a real business threshold (CLAUDE.md 3.7, D5), so it lives in gold even
-- though its only job is to feed dim_seller's SCD2 history. One row per
-- seller: the most recent rate known as of everything currently loaded into
-- raw.orders. dbt/snapshots/dim_seller_history.sql snapshots this table, so
-- as more orders load on later simulated days and a seller's tier changes,
-- a new version appears in the snapshot's history.

with latest as (
    select
        *,
        row_number() over (
            partition by seller_id order by purchase_date desc, order_id desc
        ) as _rn
    from {{ ref('silver_seller_rolling_on_time_rate') }}
)

select
    seller_id,
    orders_so_far,
    rolling_on_time_rate,
    case
        when rolling_on_time_rate >= 0.90 then 'Good'
        when rolling_on_time_rate >= 0.75 then 'Average'
        else 'Poor'
    end as on_time_tier
from latest
where _rn = 1

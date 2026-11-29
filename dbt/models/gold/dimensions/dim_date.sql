-- Gold: one row per calendar date, plus the 19000101 unknown member that the
-- fact table points at when a date is missing. The spine runs from the first
-- purchase to the last estimated or delivered date in the data.
-- is_brazil_holiday is not here yet, it comes from the holidays API (Track B)
-- and gets added to this file.

with bounds as (
    select
        cast(min(order_purchase_timestamp) as date) as first_date,
        cast(max(greatest(
            order_estimated_delivery_date,
            coalesce(order_delivered_customer_date, order_estimated_delivery_date)
        )) as date) as last_date
    from {{ ref('silver_orders') }}
),

spine as (
    select cast(d as date) as full_date
    from bounds, generate_series(first_date, last_date, interval 1 day) as t(d)
),

with_unknown as (
    select full_date, false as is_unknown from spine
    union all
    select date '1900-01-01' as full_date, true as is_unknown
)

select
    cast(strftime(full_date, '%Y%m%d') as integer) as date_key,
    full_date,
    isodow(full_date) in (6, 7) as is_weekend,
    year(full_date) as year,
    quarter(full_date) as quarter,
    month(full_date) as month,
    strftime(full_date, '%Y-%m') as year_month,
    dayname(full_date) as day_name,
    is_unknown
from with_unknown

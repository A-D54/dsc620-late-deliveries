-- Gold: one row per calendar date, plus the 19000101 unknown member that the
-- fact table points at when a date is missing. The spine runs from the first
-- purchase to the last estimated or delivered date in the data.
-- is_brazil_holiday comes from the Nager.Date API, via silver_holidays.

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
    cast(strftime(w.full_date, '%Y%m%d') as integer) as date_key,
    w.full_date,
    isodow(w.full_date) in (6, 7) as is_weekend,
    year(w.full_date) as year,
    quarter(w.full_date) as quarter,
    month(w.full_date) as month,
    strftime(w.full_date, '%Y-%m') as year_month,
    dayname(w.full_date) as day_name,
    h.holiday_date is not null as is_brazil_holiday,
    w.is_unknown
from with_unknown w
left join {{ ref('silver_holidays') }} h on h.holiday_date = w.full_date

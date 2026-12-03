-- Silver: conform. One row per date Brazil observes a public holiday,
-- regardless of how many holiday names land on the same date (a national
-- holiday and a regional one can share a date). Every consumer agrees on
-- "is this date a holiday", so this is conforming, not a business rule.

select
    holiday_date,
    array_agg(distinct holiday_name order by holiday_name) as holiday_names
from {{ ref('stg_holidays') }}
group by holiday_date

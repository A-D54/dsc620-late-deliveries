-- Silver: conform. Frankfurter has no rate on weekends/bank holidays, so this
-- builds a full date spine over the pulled range and carries the last known
-- rate forward into the gaps (D8). Never interpolates between two real rates.
-- is_carried_forward says whether a given date's rate is a real quote or a
-- carried one, so downstream consumers can see the difference rather than it
-- being silently hidden.

with bounds as (
    select min(rate_date) as lo, max(rate_date) as hi from {{ ref('stg_fx') }}
),

spine as (
    select cast(d as date) as rate_date
    from bounds, generate_series(lo, hi, interval 1 day) as t(d)
),

joined as (
    select
        spine.rate_date,
        fx.usd_rate as usd_rate_quoted
    from spine
    left join {{ ref('stg_fx') }} fx on fx.rate_date = spine.rate_date
)

select
    rate_date,
    usd_rate_quoted,
    last_value(usd_rate_quoted ignore nulls) over (
        order by rate_date
        rows between unbounded preceding and current row
    ) as usd_rate,
    usd_rate_quoted is null as is_carried_forward
from joined

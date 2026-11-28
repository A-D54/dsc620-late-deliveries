-- Gold dimension. Key is the natural key itself (customer_unique_id).
-- Includes the unknown-member sentinel row (CLAUDE.md 3.6).

with silver as (
    select * from {{ ref('silver_customers') }}
),

unknown_member as (
    select
        '-1' as customer_unique_id,
        cast(null as varchar) as customer_zip_code_prefix,
        'unknown' as customer_city,
        cast(null as varchar) as customer_state,
        'unknown' as customer_region
)

select customer_unique_id, customer_zip_code_prefix, customer_city,
       customer_state, customer_region
from silver
union all
select * from unknown_member

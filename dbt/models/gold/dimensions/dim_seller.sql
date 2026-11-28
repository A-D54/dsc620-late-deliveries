-- Gold dimension. STATIC VERSION (build order step "static first", see
-- CLAUDE.md section 7 and tasks.md). Key is the natural key itself
-- (seller_id) for now. This model gets replaced once the History/SCD2
-- extension lands (CLAUDE.md 3.7): the real version will source from the
-- seller_on_time_tier_snapshot instead, with a hash-based surrogate key
-- and effective_from/effective_to, and fact_order_item's join to this
-- table changes from a plain equi-join to a point-in-time join. Includes
-- the unknown-member sentinel row (CLAUDE.md 3.6) either way.

with silver as (
    select * from {{ ref('silver_sellers') }}
),

unknown_member as (
    select
        '-1' as seller_id,
        cast(null as varchar) as seller_zip_code_prefix,
        'unknown' as seller_city,
        cast(null as varchar) as seller_state,
        'unknown' as seller_region
)

select seller_id, seller_zip_code_prefix, seller_city, seller_state, seller_region
from silver
union all
select * from unknown_member

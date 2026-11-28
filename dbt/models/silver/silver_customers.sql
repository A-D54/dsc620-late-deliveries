-- Silver: conform AND collapse grain. stg_olist__customers is one row per
-- customer_id (Olist's per-order pseudo-key); dim_customer's natural key is
-- customer_unique_id (the real repeat customer, see CLAUDE.md §5). This is
-- the model that does that collapse.
--
-- Profiling found 96,096 distinct customer_unique_id values across 99,441
-- customer_id rows (2,997 customers ordered more than once), of which 122
-- have genuinely conflicting state/city across their orders (real-world data
-- noise, e.g. a customer who moved). There is no reliable "most recent"
-- signal at this grain without joining to orders, which would pull a fact
-- grain dependency into a dimension-only model, so we pick one row per
-- customer_unique_id deterministically (lowest customer_id) rather than
-- silently keeping an arbitrary one. See docs/decisions.md.

with customers as (
    select * from {{ ref('stg_olist__customers') }}
),

deduped as (
    select
        *,
        row_number() over (
            partition by customer_unique_id order by customer_id
        ) as _rn
    from customers
),

region_map as (
    select * from {{ ref('br_state_region_map') }}
)

select
    deduped.customer_unique_id,
    deduped.customer_zip_code_prefix,
    deduped.customer_city,
    deduped.customer_state,
    region_map.region as customer_region
from deduped
left join region_map
    on deduped.customer_state = region_map.state_code
where deduped._rn = 1

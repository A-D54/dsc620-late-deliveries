-- Staging: 1:1 with raw_operational.customers, at the RAW table's own grain
-- (one row per customer_id — Olist's per-order pseudo-customer-key, not the
-- real customer). customer_unique_id is the actual repeat customer and is
-- dim_customer's natural key per CLAUDE.md §5, but collapsing to that grain
-- is a silver-layer decision (silver_customers), not staging's job.

with source as (
    select * from {{ source('raw_operational', 'customers') }}
),

deduped as (
    select
        *,
        row_number() over (partition by customer_id order by customer_id) as _rn
    from source
)

select
    customer_id,
    customer_unique_id,
    customer_zip_code_prefix,
    customer_city,
    customer_state
from deduped
where _rn = 1

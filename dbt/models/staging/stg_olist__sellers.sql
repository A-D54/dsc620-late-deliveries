-- Staging: 1:1 with raw_operational.sellers. Rename only — region (derived
-- from seller_state via the br_state_region_map seed) and the SCD2 on_time
-- tier both happen later (silver / gold), not here.

with source as (
    select * from {{ source('raw_operational', 'sellers') }}
),

deduped as (
    select
        *,
        row_number() over (partition by seller_id order by seller_id) as _rn
    from source
)

select
    seller_id,
    seller_zip_code_prefix,
    seller_city,
    seller_state
from deduped
where _rn = 1

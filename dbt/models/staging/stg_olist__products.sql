-- Staging: 1:1 with raw_operational.products. Rename + light cleanup only —
-- no joins, no business meaning (category translation happens in silver).
-- Dedup is a defensive no-op today (the raw load is a single full-refresh
-- snapshot); once Track A's incremental extraction lands, this should order
-- by the real extraction timestamp instead of the natural key itself.

with source as (
    select * from {{ source('raw_operational', 'products') }}
),

deduped as (
    select
        *,
        row_number() over (partition by product_id order by product_id) as _rn
    from source
)

select
    product_id,
    product_category_name,
    product_name_lenght as product_name_length,
    product_description_lenght as product_description_length,
    product_photos_qty,
    product_weight_g,
    product_length_cm,
    product_height_cm,
    product_width_cm
from deduped
where _rn = 1

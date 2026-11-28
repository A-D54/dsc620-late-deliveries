-- Staging: 1:1 with raw_operational.product_category_name_translation.
-- Rename only. A small reference table (71 rows), natural key is the
-- Portuguese category name itself.

with source as (
    select * from {{ source('raw_operational', 'product_category_name_translation') }}
),

deduped as (
    select
        *,
        row_number() over (
            partition by product_category_name order by product_category_name
        ) as _rn
    from source
)

select
    product_category_name,
    product_category_name_english
from deduped
where _rn = 1

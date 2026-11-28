-- Gold dimension. Static (no SCD2 here). Key is the natural key itself
-- (product_id); no separate surrogate key needed outside the SCD2 dim
-- (dim_seller). Includes the unknown-member sentinel row (CLAUDE.md 3.6) so
-- a fact row with no matching product still joins to something meaningful.

with silver as (
    select * from {{ ref('silver_products') }}
),

unknown_member as (
    select
        '-1' as product_id,
        'unknown category' as product_category_name_english,
        cast(null as bigint) as product_name_length,
        cast(null as bigint) as product_description_length,
        cast(null as bigint) as product_photos_qty,
        cast(null as bigint) as product_weight_g,
        cast(null as bigint) as product_length_cm,
        cast(null as bigint) as product_height_cm,
        cast(null as bigint) as product_width_cm
)

select product_id, product_category_name_english, product_name_length,
       product_description_length, product_photos_qty, product_weight_g,
       product_length_cm, product_height_cm, product_width_cm
from silver
union all
select * from unknown_member

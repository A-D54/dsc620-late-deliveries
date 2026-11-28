-- Silver: conform. Joins in the English category name (descriptive only, no
-- business threshold, so this belongs here and not in gold). Three real data
-- cases found by profiling (see docs/decisions.md): most products translate
-- cleanly; 13 have a Portuguese name with no match in the translation table
-- (fall back to the Portuguese name itself, better than losing the value);
-- 610 have no category at all (fall back to an explicit sentinel, not NULL,
-- so "late rate by category" doesn't silently drop them from the grouping).

with products as (
    select * from {{ ref('stg_olist__products') }}
),

translation as (
    select * from {{ ref('stg_olist__product_category_translation') }}
)

select
    products.product_id,
    coalesce(
        translation.product_category_name_english,
        products.product_category_name,
        'unknown category'
    ) as product_category_name_english,
    products.product_name_length,
    products.product_description_length,
    products.product_photos_qty,
    products.product_weight_g,
    products.product_length_cm,
    products.product_height_cm,
    products.product_width_cm
from products
left join translation
    on products.product_category_name = translation.product_category_name

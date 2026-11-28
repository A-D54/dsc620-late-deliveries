-- Silver: conform. Joins in the region (descriptive only) via the
-- hand-authored state-region seed. See docs/decisions.md D11.

with sellers as (
    select * from {{ ref('stg_olist__sellers') }}
),

region_map as (
    select * from {{ ref('br_state_region_map') }}
)

select
    sellers.seller_id,
    sellers.seller_zip_code_prefix,
    sellers.seller_city,
    sellers.seller_state,
    region_map.region as seller_region
from sellers
left join region_map
    on sellers.seller_state = region_map.state_code

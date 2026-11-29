-- Gold dimension. SCD2 on the derived on_time_tier (CLAUDE.md 3.7, D5).
-- seller_key = hash(seller_id, effective_from): fact_order_item joins to
-- this with a point-in-time join (purchase date falls inside
-- [effective_from, effective_to)), not a plain equi-join, since a seller
-- can carry more than one tier over time.
--
-- Backdating (D21): dbt's check strategy stamps dbt_valid_from with the
-- wall-clock time of whichever run first snapshotted a seller, not any
-- date meaningful to the order data. Every seller's EARLIEST known version
-- is backdated to 1900-01-01 so that real orders purchased before this
-- project's first snapshot run still fall inside that version's range,
-- instead of missing the join and falling back to the unknown member.
-- Later versions (a genuine tier change caught by a later snapshot run)
-- keep their real dbt_valid_from, since those are real transitions.
--
-- A seller can also have no history row at all, when none of its orders
-- have reached a known delivered/not-delivered outcome yet. Those sellers
-- still need to appear in the dimension, so they get a single 'Unrated'
-- version spanning all time.

with history as (
    select
        seller_id,
        on_time_tier,
        case
            when row_number() over (partition by seller_id order by dbt_valid_from) = 1
                then timestamp '1900-01-01'
            else dbt_valid_from
        end as effective_from,
        dbt_valid_to as effective_to
    from {{ ref('dim_seller_history') }}
),

unrated as (
    select
        sellers.seller_id,
        'Unrated' as on_time_tier,
        timestamp '1900-01-01' as effective_from,
        cast(null as timestamp) as effective_to
    from {{ ref('silver_sellers') }} sellers
    left join history on history.seller_id = sellers.seller_id
    where history.seller_id is null
),

versions as (
    select * from history
    union all
    select * from unrated
),

with_static as (
    select
        versions.seller_id,
        versions.on_time_tier,
        versions.effective_from,
        versions.effective_to,
        versions.effective_to is null as is_current,
        silver.seller_zip_code_prefix,
        silver.seller_city,
        silver.seller_state,
        silver.seller_region
    from versions
    left join {{ ref('silver_sellers') }} silver on silver.seller_id = versions.seller_id
),

unknown_member as (
    select
        '-1' as seller_id,
        'unknown' as on_time_tier,
        timestamp '1900-01-01' as effective_from,
        cast(null as timestamp) as effective_to,
        true as is_current,
        cast(null as varchar) as seller_zip_code_prefix,
        'unknown' as seller_city,
        cast(null as varchar) as seller_state,
        'unknown' as seller_region
)

select
    md5(seller_id || '|' || cast(effective_from as varchar)) as seller_key,
    seller_id,
    on_time_tier,
    effective_from,
    effective_to,
    is_current,
    seller_zip_code_prefix,
    seller_city,
    seller_state,
    seller_region
from with_static
union all
select
    md5(seller_id || '|' || cast(effective_from as varchar)) as seller_key,
    seller_id,
    on_time_tier,
    effective_from,
    effective_to,
    is_current,
    seller_zip_code_prefix,
    seller_city,
    seller_state,
    seller_region
from unknown_member

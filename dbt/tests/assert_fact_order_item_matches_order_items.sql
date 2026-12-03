-- The fact has the same grain as the order items, so its row count must
-- equal the item count minus whatever quarantine excluded (CLAUDE.md 3.8,
-- D23): an item quarantined directly, or one whose order was. A difference
-- from that expected count means a join dropped or duplicated rows beyond
-- what quarantine accounts for.
with expected as (
    select count(*) as n
    from {{ ref('stg_olist__order_items') }} i
    where (i.order_id, i.order_item_id) not in (
        select order_id, order_item_id from {{ ref('quarantine_order_items') }}
    )
    and i.order_id not in (select order_id from {{ ref('quarantine_orders') }})
)
select
    (select count(*) from {{ ref('fact_order_item') }}) as fact_rows,
    expected.n as expected_rows
from expected
where (select count(*) from {{ ref('fact_order_item') }}) <> expected.n

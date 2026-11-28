-- One row per (order_id, order_item_id) in the fact. Any row returned is a
-- duplicate, usually from a join that fanned out.
select
    order_id,
    order_item_id,
    count(*) as row_count
from {{ ref('fact_order_item') }}
group by order_id, order_item_id
having count(*) > 1

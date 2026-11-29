-- An order item is identified by (order_id, order_item_id). Any row returned
-- here is a duplicate of that pair.
select
    order_id,
    order_item_id,
    count(*) as row_count
from {{ ref('stg_olist__order_items') }}
group by order_id, order_item_id
having count(*) > 1

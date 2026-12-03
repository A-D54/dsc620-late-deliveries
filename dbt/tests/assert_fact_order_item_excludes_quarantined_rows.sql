-- Closes the loop on quarantining (CLAUDE.md 3.8, D23): any row returned
-- here means a quarantined order or item still made it into the fact.
select f.order_id, f.order_item_id
from {{ ref('fact_order_item') }} f
where f.order_id in (select order_id from {{ ref('quarantine_orders') }})
   or (f.order_id, f.order_item_id) in (
        select order_id, order_item_id from {{ ref('quarantine_order_items') }}
   )

-- The fact has the same grain as the order items, so the row counts must be
-- equal. A difference means a join dropped or duplicated rows. Returns a row
-- only when the counts disagree.
select
    (select count(*) from {{ ref('fact_order_item') }}) as fact_rows,
    (select count(*) from {{ ref('stg_olist__order_items') }}) as item_rows
where (select count(*) from {{ ref('fact_order_item') }})
   <> (select count(*) from {{ ref('stg_olist__order_items') }})

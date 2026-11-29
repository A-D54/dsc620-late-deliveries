{#
  The History extension (CLAUDE.md 3.7, D5). Snapshots int_seller_on_time_tier
  with the check strategy on on_time_tier: dbt inserts a new version only
  when a seller's tier actually changes between runs. Each simulated day's
  run_pipeline.py invocation (seed -> run -> snapshot -> run -> test, see
  run_pipeline.py) re-derives int_seller_on_time_tier from whatever orders
  are loaded so far, so a seller moving tiers as more orders arrive shows up
  here as a new dbt_valid_from/dbt_valid_to row. dim_seller.sql reads this
  table and is the only thing that consumes it directly.
#}

{% snapshot dim_seller_history %}

{{
    config(
      target_schema='gold',
      unique_key='seller_id',
      strategy='check',
      check_cols=['on_time_tier'],
    )
}}

select seller_id, on_time_tier, orders_so_far, rolling_on_time_rate
from {{ ref('int_seller_on_time_tier') }}

{% endsnapshot %}

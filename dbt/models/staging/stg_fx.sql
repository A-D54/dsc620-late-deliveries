-- Staging: 1:1 with raw_operational.fx_rates (Frankfurter, BRL->USD). Rename
-- only. Weekends and bank holidays have no row; silver_fx_rates fills those
-- gaps with the last known rate (D8).

select
    rate_date,
    base_currency,
    usd_rate
from {{ source('raw_operational', 'fx_rates') }}

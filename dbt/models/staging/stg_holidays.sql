-- Staging: 1:1 with raw_operational.holidays (Nager.Date, Brazil). Rename
-- only. A date can carry more than one holiday row (e.g. a regional one);
-- collapsing to one row per date happens in silver_holidays.

select
    holiday_date,
    local_name,
    name as holiday_name,
    country_code,
    fixed,
    is_global
from {{ source('raw_operational', 'holidays') }}
